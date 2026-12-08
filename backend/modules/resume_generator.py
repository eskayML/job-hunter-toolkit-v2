import tempfile
from pathlib import Path
from uuid import uuid4

from ..server.candidate import candidate_facts
from ..server.llm import InvalidModelResponse, complete_json
from .reportlab_renderer import build_reportlab_pdf
from .resume_prompts import TAILOR_PROMPT
from .typst_renderer import HAS_TYPST, build_typst_pdf


def _entries(data, key, fields, limit):
    entries = data.get(key, [])
    if not isinstance(entries, list):
        raise InvalidModelResponse(f"{key} must be a list.")
    result = []
    for entry in entries[:limit]:
        if not isinstance(entry, dict):
            raise InvalidModelResponse(f"{key} entries must be objects.")
        item = {field: _text(entry, field, 240) for field in fields}
        if key in {"experience", "projects"}:
            item["bullets"] = _strings(entry, "bullets", 3 if key == "experience" else 2)
        result.append(item)
    return result


def _text(data, key, length):
    value = data.get(key, "")
    if not isinstance(value, str):
        raise InvalidModelResponse(f"{key} must be text.")
    return value.strip()[:length]


def _strings(data, key, limit):
    value = data.get(key, [])
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise InvalidModelResponse(f"{key} must be a list of strings.")
    return [item.strip()[:350] for item in value[:limit] if item.strip()]


def _resume_data(data, candidate):
    summary = _text(data, "summary", 650)
    if not summary:
        raise InvalidModelResponse("The tailored resume is missing its summary.")
    project_urls = {
        project["name"].casefold(): project.get("url", "")
        for project in candidate.get("projects", [])
        if isinstance(project, dict) and isinstance(project.get("name"), str)
    }
    projects = _entries(data, "projects", ("name",), 2)
    for project in projects:
        project["url"] = project_urls.get(project["name"].casefold(), "")
    return {
        "target_role": _text(data, "target_role", 150),
        "summary": summary,
        "skills": _strings(data, "skills", 30),
        "experience": _entries(data, "experience", ("title", "company", "dates"), 4),
        "education": _entries(data, "education", ("degree", "institution", "year", "notes"), 4),
        "projects": projects,
        "certifications": _strings(data, "certifications", 5),
    }


def _render_pdf(data, contact, output):
    if HAS_TYPST:
        try:
            build_typst_pdf(data, contact, str(output))
            return
        except Exception:
            # Typst may be unavailable for a particular font or layout.
            pass
    build_reportlab_pdf(data, contact, str(output))


def generate_tailored_resume(settings, candidate, job_description, company):
    result = complete_json(settings, TAILOR_PROMPT, {
        "candidate": candidate_facts(candidate),
        "job_description": job_description,
        "company": company,
    })
    tailored = _resume_data(result, candidate)
    directory = settings.generated_dir
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"resume-{uuid4().hex}.pdf"
    # Publish the PDF after rendering so requests never see a partial file.
    with tempfile.TemporaryDirectory(dir=directory) as temporary:
        pdf = Path(temporary) / filename
        _render_pdf(tailored, candidate["contact"], pdf)
        pdf.replace(directory / filename)
    return filename
