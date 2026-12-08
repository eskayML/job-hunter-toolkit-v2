import json

from .settings import ConfigurationError


def load_candidate(path):
    try:
        candidate = json.loads(path.read_text(encoding="utf-8-sig"))
    except (FileNotFoundError, ValueError, OSError) as exc:
        raise ConfigurationError("Set up backend/private/candidate.json before use.") from exc

    contact = candidate.get("contact") if isinstance(candidate, dict) else None
    name = contact.get("name") if isinstance(contact, dict) else None
    if not isinstance(name, str) or not name.strip():
        raise ConfigurationError("The candidate profile must contain a contact name.")
    return candidate


def candidate_facts(candidate):
    """Select career information for model prompts, leaving out contact details."""
    fields = (
        "summary_notes",
        "target_role",
        "years_of_experience",
        "skills",
        "experience",
        "education",
        "projects",
        "certifications",
        "awards",
    )
    return {key: candidate[key] for key in fields if key in candidate}
