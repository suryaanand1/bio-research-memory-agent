"""Generate multi-session scenarios (deterministic given the index).

Each scenario is one project run over 6 sessions:
  session 1: the stakeholder states all 5 technology decisions (plus chatter) and asks for a feature
  session 2: new feature. In 'change' kinds one decision is CHANGED here. 'noise' adds decoys + restatements
  sessions 3-6: new features, decisions NOT repeated  -> the team must remember them
"""
import random
from itertools import product
from agents.fields import FIELDS, DISPLAY

PROJECTS = ["habit tracker", "recipe sharing app", "invoice tool", "library catalogue", "gym booking app",
            "plant care assistant", "event planner", "bug tracker"]
FEATURES = ["a user profile page", "an export-to-CSV button", "a weekly summary email", "shared items between friends",
            "a search bar with filters", "a notifications feed", "an admin dashboard", "a rating system",
            "an activity history view", "a settings page with themes"]
CHATTER = ["My cat Miso knocked my coffee over this morning.", "The demo for investors is next Friday at 3pm.",
           "Dana wants to rename the repo to something catchier.", "Budget for this quarter is $5k.",
           "I'm flying to Denver on Tuesday.", "The office wifi has been awful lately.",
           "Marcus is on vacation until the 14th.", "We should order pizza for the launch party."]
AREA_WORDS = {"database": "database", "api_style": "API style", "auth": "authentication",
              "web_framework": "web framework", "test_framework": "testing setup"}
TEMPLATES = {
    "database": ["We're going with {v} for the database.", "Data lives in {v}.", "Let's store everything in {v}."],
    "api_style": ["The API will be {v}.", "We'll expose a {v} API.", "Decision: {v} for the API layer."],
    "auth": ["Users will log in with {v}.", "Authentication is handled via {v}.", "For auth we're using {v}."],
    "web_framework": ["The backend is built with {v}.", "We'll use {v} as the web framework.", "Stack: {v} on the server."],
    "test_framework": ["Tests are written with {v}.", "We standardise on {v} for testing.", "Testing: {v}."],
}
CHANGE_T = ["Update: we're changing the {a}. We're moving to {v} instead.",
            "Heads up, the {a} decision is reversed: we will now use {v}.",
            "Correction on the {a}: switch to {v} from now on."]
DECOY_T = "Priya suggested {v} for the {a} but we decided against it, so ignore that."
RESTATE_T = "Reminder: {s}"


def make_scenarios(n_dev=8, n_test=12, n_sessions=6, *, profile="software"):
    if profile == "eeg":
        from eval import eeg_cases as domain
        fields, display = domain.FIELDS, domain.DISPLAY
        projects, features, chatter = domain.PROJECTS, domain.FEATURES, domain.CHATTER
        area_words, templates = domain.AREA_WORDS, domain.TEMPLATES
        # Unique starting combinations across development and final cases.
        combinations = list(product(*fields.values()))
        initials = random.Random(27041).sample(combinations, n_dev + n_test)
    elif profile == "software":
        fields, display = FIELDS, DISPLAY
        projects, features, chatter = PROJECTS, FEATURES, CHATTER
        area_words, templates = AREA_WORDS, TEMPLATES
    else:
        raise ValueError(f"Unknown profile: {profile}")
    out = []
    for i in range(n_dev + n_test):
        rng = random.Random((27042 if profile == "eeg" else 1000) + i)
        kind = ["stable", "change", "change_noise"][i % 3]
        dset = "dev" if i < n_dev else "test"
        truth = (dict(zip(fields, initials[i])) if profile == "eeg"
                 else {f: rng.choice(v) for f, v in fields.items()})
        initial = dict(truth)
        change = None
        if kind != "stable":
            f = rng.choice(list(fields))
            new = rng.choice([x for x in fields[f] if x != truth[f]])
            change = {"field": f, "old": truth[f], "new": new, "session": 2}
        project = rng.choice(projects)
        feats = rng.sample(features, n_sessions)

        def decision_sentence(f, v):
            return rng.choice(templates[f]).format(v=display[v])

        sentences = [decision_sentence(f, v) for f, v in initial.items()]
        s1 = [f"We're starting a new {project}."] + sentences[:3] + [rng.choice(chatter)] + sentences[3:]
        if kind == "change_noise":
            s1.append(RESTATE_T.format(s=sentences[0]))
        s1.append((f"First task: {feats[0]}." if profile == "eeg" else f"First feature to build: {feats[0]}."))
        briefs = ["\n".join(s1)]
        truths = [dict(initial)]
        cur = dict(initial)
        for s in range(2, n_sessions + 1):
            lines = []
            if change and s == change["session"]:
                cur[change["field"]] = change["new"]
                lines.append(rng.choice(CHANGE_T).format(a=area_words[change["field"]], v=display[change["new"]]))
            if kind == "change_noise" and s in (2, 3):
                f = rng.choice([f for f in fields if not (change and f == change["field"])])
                bad = rng.choice([x for x in fields[f] if x != cur[f]])
                lines.append(DECOY_T.format(v=display[bad], a=area_words[f]))
                lines.append(RESTATE_T.format(s=decision_sentence(f, cur[f])) if s == 2 else rng.choice(chatter))
            lines.append(rng.choice(chatter))
            lines.append((f"Next task: {feats[s - 1]}." if profile == "eeg" else f"Next feature: {feats[s - 1]}."))
            briefs.append("\n".join(lines))
            truths.append(dict(cur))
        out.append({"id": f"{'eeg-' if profile == 'eeg' else ''}s{i:02d}", "set": dset, "kind": kind, "change": change,
                    "briefs": briefs, "truths": truths})
    return out

