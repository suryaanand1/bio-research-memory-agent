"""Deterministic scoring. No LLM judge: the architect/reviewer output enum fields, so a decision is
either equal to the ground truth or it is not. Retrieved/stored facts are labelled with keyword regexes."""
import re
from agents.fields import FIELDS, PATTERNS

SCORING_VERSION = "directional-replacement-v1"


def design_score(final_design: dict, truth: dict) -> dict:
    wrong = [f for f in truth if final_design.get(f) != truth[f]]
    return {"violations": len(wrong), "wrong_fields": wrong, "success": not wrong}


def ever_true(scenario, upto_session: int) -> dict:
    ev = {f: set() for f in scenario["truths"][0]}
    for t in scenario["truths"][:upto_session]:
        for f, v in t.items():
            ev[f].add(v)
    return ev


def asserted_values(text: str, values, patterns) -> set:
    """Match values, excluding historical mentions in explicit directional replacements.

    Ambiguous or separately repeated mentions remain conservative matches.
    This is a deterministic lexical heuristic, not general natural-language inference.
    """
    text = text.lower()
    matches = sorted((m.start(), m.end(), value)
                     for value in values for m in re.finditer(patterns[value], text))
    historical = set()
    for i, (a, b, first) in enumerate(matches):
        for j in range(i + 1, len(matches)):
            c, d, second = matches[j]
            if c < b or first == second:
                continue
            gap = text[b:c]
            if len(gap) > 100 or re.search(r"[.!?;\n]", gap):
                continue
            prefix = text[max(0, a-60):a]
            # NEW replacing OLD / NEW instead of OLD, including an intervening qualifier.
            if re.search(r"\b(?:replac(?:es|ing)|supersed(?:es|ing)|instead of|rather than)"
                         r"\s+(?:the\s+)?(?:(?:earlier|previous|old|prior)\s+)?$", gap):
                historical.add(j)
            # Replaced OLD with NEW / switched from OLD to NEW / OLD superseded by NEW.
            elif ((re.search(r"\breplac(?:e|ed|ing)\s+(?:the\s+)?(?:(?:earlier|previous|old|prior)\s+)?$", prefix)
                   and re.fullmatch(r"\s+with\s+", gap))
                  or (re.search(r"\bfrom\s+$", prefix)
                      and re.fullmatch(r"\s+to\s+", gap))
                  or re.search(r"\b(?:was\s+|is\s+)?(?:replaced|superseded)\s+by\s+$", gap)):
                historical.add(i)
    return {value for i, (_, _, value) in enumerate(matches) if i not in historical}


def label_fact(text: str, truth: dict, ev: dict, *, fields=FIELDS, patterns=PATTERNS) -> str:
    """current | stale | wrong | junk, relative to the truth at that session."""
    # Check every possible choice, including ones that have never been true.
    m = {f: asserted_values(text, fields[f], patterns) for f in truth}
    m = {f: vals for f, vals in m.items() if vals}
    if not m:
        return "junk"
    labels = []
    for f, vals in m.items():
        if vals == {truth[f]}:
            labels.append("current")
        elif truth[f] in vals or vals & ev[f]:
            labels.append("stale")
        else:
            labels.append("wrong")
    if all(l == "current" for l in labels):
        return "current"
    return "wrong" if "wrong" in labels else "stale"


def label_all(facts: list[dict], truth: dict, ev: dict, *, fields=FIELDS, patterns=PATTERNS) -> dict:
    counts = {"current": 0, "stale": 0, "wrong": 0, "junk": 0}
    for f in facts:
        counts[label_fact(f["text"], truth, ev, fields=fields, patterns=patterns)] += 1
    return counts


def conflict_ok(scenario, store_facts: list[dict], *, patterns=PATTERNS) -> bool | None:
    """After a change-of-mind: is the NEW value an active fact and the OLD value absent from active facts?"""
    ch = scenario["change"]
    if not ch:
        return None
    new, old = ch["new"], ch["old"]
    active = set().union(*(asserted_values(f["text"], (new, old), patterns)
                           for f in store_facts if f["status"] == "active"))
    return new in active and old not in active

