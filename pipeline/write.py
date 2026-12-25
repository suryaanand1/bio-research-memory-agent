"""Write side of memory: turn a finished session into clean stored facts.

naive_write    : extract every fact mentioned, save them all as-is (baseline).
pipeline_write : extract only durable decisions, then for each one
                 1) look up similar ACTIVE facts (embedding search through the MCP server)
                 2) if something similar exists, ask an LLM judge: duplicate / contradicts / unrelated
                 3) duplicate -> skip, unrelated -> save,
                    contradicts -> supersede the old fact, but ONLY if the stakeholder said it.
                    Source authority: an agent-sourced contradiction cannot replace a recorded decision,
                    otherwise one wrong guess by an agent becomes "truth" for every later session.
"""
from dataclasses import dataclass, field

SIM_THRESHOLD = 0.45   # only judge neighbours at least this similar (tuned on the dev set)
NEIGHBOURS = 8         # how many neighbours the judge sees per new fact (tuned on the dev set)

FACTS_TOOL = {
    "name": "submit_facts", "description": "Submit the extracted facts.",
    "input_schema": {"type": "object", "properties": {"facts": {"type": "array", "items": {"type": "string"}}},
                     "required": ["facts"]},
}
SOURCED_FACTS_TOOL = {
    "name": "submit_facts", "description": "Submit the extracted decisions and where each came from.",
    "input_schema": {"type": "object", "properties": {"facts": {"type": "array", "items": {
        "type": "object", "properties": {
            "text": {"type": "string"},
            "source": {"type": "string", "enum": ["stakeholder", "agent"],
                       "description": "stakeholder = stated in the BRIEF section; agent = appears only in "
                                      "tickets, design, code or review"}},
        "required": ["text", "source"]}}}, "required": ["facts"]},
}
JUDGE_TOOL = {
    "name": "submit_judgements", "description": "Say how each NEW fact relates to its EXISTING facts.",
    "input_schema": {"type": "object", "properties": {"judgements": {"type": "array", "items": {
        "type": "object", "properties": {
            "new_index": {"type": "integer"},
            "relation": {"type": "string", "enum": ["duplicate", "contradicts", "unrelated"]},
            "existing_id": {"type": "integer", "description": "id of the existing fact it duplicates/contradicts"}},
        "required": ["new_index", "relation"]}}}, "required": ["judgements"]},
}

LAX_PROMPT = ("List every fact stated in this session record as short standalone sentences "
              "(technology choices, people, dates, budgets, anything).")
STRICT_PROMPT = (
    "Extract ONLY durable project decisions that should still be true in future sessions: the technology the "
    "team uses for the database, API style, authentication, web framework, and testing. "
    "Rules: (1) one short sentence per decision, about exactly ONE technology area, naming only the CURRENT technology; "
    "(2) NEVER mention replaced, previous, rejected or ruled-out options, not even to say they are not used; "
    "(3) if a decision was changed this session, state only the new decision; "
    "(4) skip chatter, personal details, schedules, budgets, hypotheticals and task-specific details.")
JUDGE_PROMPT = (
    "You maintain a project's decision memory. For each NEW fact, compare it with the EXISTING facts listed under it.\n"
    "- duplicate: says the same thing as an existing fact (same technology for the same area)\n"
    "- contradicts: same area but a DIFFERENT choice than an existing fact (give that fact's id)\n"
    "- unrelated: about a different area than every existing fact")


def _extract(llm, transcript: str, strict: bool, strict_prompt: str = STRICT_PROMPT, lax_prompt: str = LAX_PROMPT) -> list[dict]:
    """Returns [{text, source}]. The naive baseline has no notion of source."""
    resp = llm.create("pipeline", system=strict_prompt if strict else lax_prompt,
                      messages=[{"role": "user", "content": transcript}],
                      tools=[SOURCED_FACTS_TOOL if strict else FACTS_TOOL],
                      tool_choice={"type": "tool", "name": "submit_facts"}, max_tokens=1500)
    raw = next((b.input.get("facts", []) for b in resp.content if b.type == "tool_use"), [])
    facts = [{"text": f, "source": None} if isinstance(f, str) else
             {"text": f.get("text", ""), "source": f.get("source", "agent")} for f in raw]
    return [{**f, "text": f["text"].strip()} for f in facts if f["text"].strip()]


@dataclass
class WriteStats:
    extracted: int = 0
    saved: int = 0
    skipped_duplicate: int = 0
    superseded: int = 0
    blocked_agent: int = 0      # agent-sourced contradictions that were refused
    deferred: int = 0           # missing or invalid comparison; no write
    judge_calls: int = 0
    notes: list = field(default_factory=list)


def naive_write(llm, memory, transcript: str, session: int, *, lax_prompt: str = LAX_PROMPT) -> WriteStats:
    st = WriteStats()
    for f in _extract(llm, transcript, strict=False, lax_prompt=lax_prompt):
        st.extracted += 1
        memory.call("save_fact", text=f["text"], session=session)
        st.saved += 1
    return st


def pipeline_write(llm, memory, transcript: str, session: int, *,
                   strict_prompt: str = STRICT_PROMPT, judge_prompt: str = JUDGE_PROMPT) -> WriteStats:
    st = WriteStats()
    facts = _extract(llm, transcript, strict=True, strict_prompt=strict_prompt)
    st.extracted = len(facts)
    pending, blocks = {}, []            # facts with similar neighbours go to ONE batched judge call
    for i, f in enumerate(facts):
        text = f["text"]
        neighbours = [n for n in memory.call("find_similar", text=text, k=NEIGHBOURS) if n["score"] >= SIM_THRESHOLD]
        if not neighbours:
            memory.call("save_fact", text=text, session=session)
            st.saved += 1
        else:
            pending[i] = (f, {n["id"] for n in neighbours})
            blocks.append(f"NEW #{i}: {text}\n" + "\n".join(f"  EXISTING [id {n['id']}]: {n['text']}" for n in neighbours))
    if not pending:
        return st
    st.judge_calls = 1
    resp = llm.create("pipeline", system=judge_prompt, messages=[{"role": "user", "content": "\n\n".join(blocks)}],
                      tools=[JUDGE_TOOL], tool_choice={"type": "tool", "name": "submit_judgements"}, max_tokens=1000)
    got = {}
    ambiguous = set()
    for b in resp.content:
        if b.type != "tool_use" or not isinstance(b.input, dict):
            continue
        judgments = b.input.get("judgements")
        if not isinstance(judgments, list):
            continue
        for j in judgments:
            if not isinstance(j, dict):
                continue
            i = j.get("new_index")
            if type(i) is not int or i not in pending:
                continue
            if i in got:
                ambiguous.add(i)
            got[i] = j

    retired = set()
    for i, (f, valid_ids) in pending.items():
        text = f["text"]
        j = got.get(i, {})
        rel, target = j.get("relation"), j.get("existing_id")
        # A missing verdict is not evidence that a candidate is unrelated.
        if i in ambiguous or rel not in ("duplicate", "contradicts", "unrelated"):
            st.deferred += 1
            st.notes.append(f"Candidate {i}: missing, ambiguous or invalid judgment")
        elif rel in ("duplicate", "contradicts") and (
            type(target) is not int or target not in valid_ids or target in retired
        ):
            st.deferred += 1
            st.notes.append(f"Candidate {i}: invalid or retired comparison target")
        elif rel == "duplicate":
            st.skipped_duplicate += 1
        elif rel == "contradicts" and f["source"] != "stakeholder":
            st.blocked_agent += 1
        elif rel == "contradicts":
            memory.call("supersede_fact", old_id=target, new_text=text, session=session)
            retired.add(target)
            st.superseded += 1
        else:
            memory.call("save_fact", text=text, session=session)
            st.saved += 1
    return st
