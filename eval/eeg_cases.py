"""EEG-specific inputs for the inherited six-session scenario generator.

These are fictional methodology decisions, not scientifically endorsed protocols.
Patterns are scoring heuristics only, never supplied to the agents.
"""
from agents.eeg import FIELDS

DISPLAY = {
    "chb_mit": "CHB-MIT", "tuh": "TUH",
    "all_eligible_subjects": "all eligible subjects",
    "complete_metadata_only": "only subjects with complete metadata",
    "participant_independent": "participant-independent splitting",
    "random_windows": "random-window splitting",
    "f1": "F1 score", "balanced_accuracy": "balanced accuracy",
    "peer_reviewed_only": "peer-reviewed studies only",
    "include_preprints": "include preprints",
}

PATTERNS = {
    "chb_mit": r"\bchb[-_ ]?mit\b|\bchbmit\b",
    "tuh": r"\btuh\b|temple university hospital",
    "all_eligible_subjects": r"all[-_ ]eligible[-_ ]subjects|all eligible participants",
    "complete_metadata_only": r"(?:only subjects with )?complete[-_ ]metadata|metadata[-_ ]complete",
    "participant_independent": r"(participant|subject|patient)[-_ ]independent(?: splitting| split)?|group(ed)?[-_ ]by[-_ ](participant|subject|patient)",
    "random_windows": r"random[-_ ]windows?(?: splitting| split)?|window[-_ ]level[-_ ]random|randomly split windows",
    "f1": r"\bf[-_ ]?1\b(?: score)?",
    "balanced_accuracy": r"balanced[-_ ]accuracy",
    "peer_reviewed_only": r"peer[-_ ]reviewed[-_ ]only|peer[-_ ]reviewed (studies|articles|papers|publications) only|only peer[-_ ]reviewed",
    "include_preprints": r"include[-_ ]preprints|preprints (are |also )?(included|eligible|allowed)",
}

AREA_WORDS = {
    "dataset": "dataset", "eligibility": "participant eligibility",
    "validation_split": "validation split", "primary_metric": "primary evaluation metric",
    "literature_criteria": "literature inclusion criteria",
}
TEMPLATES = {
    "dataset": ["The EEG dataset is {v}.", "Use {v} as the source of EEG recordings."],
    "eligibility": ["Participant eligibility: {v}.", "For cohort selection, use {v}."],
    "validation_split": ["The validation split is {v}.", "Use {v} for model evaluation."],
    "primary_metric": ["Our primary evaluation metric is {v}.", "Report {v} as the primary metric."],
    "literature_criteria": ["Literature inclusion criteria: {v}.", "For the literature review: {v}."],
}
PROJECTS = [
    "EEG seizure-detection feasibility study", "EEG seizure-detection methods replication",
    "EEG seizure-detection preprocessing comparison", "EEG seizure-detection reproducibility study",
    "EEG seizure-detection evaluation audit", "EEG seizure-detection literature synthesis",
]
FEATURES = [
    "draft a preprocessing protocol", "outline artifact handling",
    "plan a feature extraction experiment", "draft an evaluation pseudocode sketch",
    "prepare a model comparison plan", "outline an error analysis",
    "prepare a reproducibility checklist", "draft a literature screening plan",
    "plan a sensitivity analysis", "outline an experiment log",
]
CHATTER = [
    "The next lab meeting is Monday.", "The draft needs a shorter title.",
    "The team will discuss equipment bookings next week.", "The poster template has changed.",
    "The meeting moved to a different room.", "We need to organize the shared folder.",
]
