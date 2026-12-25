"""An illustrative EEG research decision profile; no patient data or scientific claims."""
FIELDS = {
    "dataset": ["chb_mit", "tuh"],
    "eligibility": ["all_eligible_subjects", "complete_metadata_only"],
    "validation_split": ["participant_independent", "random_windows"],
    "primary_metric": ["f1", "balanced_accuracy"],
    "literature_criteria": ["peer_reviewed_only", "include_preprints"],
}
QUERIES = [
    "EEG seizure detection dataset",
    "participant eligibility criteria",
    "validation split participant independent or random windows",
    "primary evaluation metric",
    "literature review inclusion criteria",
]
PROFILE = {
    "fields": FIELDS,
    "queries": QUERIES,
    "prompts": {
        "pm": "You are the research coordinator. Turn the researcher's brief into 2-3 short EEG research tasks, preserving recorded requirements.",
        "architect": (
            "You are the methods planner. Submit exactly one choice per research field. "
            "Keep recorded decisions unless the current researcher brief explicitly changes them. "
            "Avoid inventing dataset properties or treating suggestions as approved decisions."
        ),
        "developer": (
            "You are the analysis developer. Write a short Python pseudocode sketch (under 25 lines) "
            "consistent with the research design and reviewer corrections. For participant-independent "
            "validation, keep every window from a given participant in a single split. "
            "Do not claim to have processed EEG data or trained a model."
        ),
        "reviewer": (
            "You are the methods reviewer. Check the design and pseudocode against established researcher "
            "requirements, giving explicit current brief changes precedence over earlier memory. "
            "If a design field conflicts, return its correct enum value in corrected_design and "
            "approved=false. Cite the conflicting requirement in issues. Flag possible participant "
            "leakage. Do not invent evidence or silently change the researcher's decisions."
        ),
    },
}

STRICT_PROMPT = (
    "Extract ONLY durable EEG research decisions: dataset, participant eligibility, validation split, "
    "primary metric, and literature inclusion criteria. One short standalone sentence per field, "
    "naming only its current choice. If the researcher explicitly changed a decision in BRIEF, use "
    "the new choice. Source stakeholder means explicitly approved in BRIEF, not merely mentioned "
    "as a suggestion; source agent means only in agent outputs. Ignore rejected or hypothetical "
    "options, schedules, transient tasks, personal information, and unverified scientific claims. "
    "Use clear field names and plain English choices."
)
JUDGE_PROMPT = (
    "Maintain EEG research decision memory. For each NEW fact compare only with its listed EXISTING facts. "
    "Duplicate means same requirement and same choice, even if worded differently. Contradicts means "
    "same field (dataset, eligibility, validation split, primary metric, literature inclusion) but a "
    "different choice; return the existing fact id. Unrelated means a different field. "
    "Do not treat a related topic alone as a duplicate."
)
