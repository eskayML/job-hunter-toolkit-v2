import re
import sys
from hmac import compare_digest
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from openai import OpenAIError

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.modules.resume_generator import generate_tailored_resume
from backend.modules.typst_renderer import HAS_TYPST
from backend.server.answers import suggest_answer
from backend.server.candidate import load_candidate
from backend.server.llm import InvalidModelResponse
from backend.server.settings import ConfigurationError, Settings
from backend.server.validation import InvalidRequest, option_list, payload, text_field


RESUME_NAME = re.compile(r"resume-[a-f0-9]{32}\.pdf")


def create_app(settings=None):
    settings = settings or Settings.from_env()
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 128 * 1024

    @app.before_request
    def authenticate():
        if request.endpoint is None or request.endpoint == "health":
            return None
        if len(settings.api_token) < 32:
            raise ConfigurationError("Set JOB_HUNTER_API_TOKEN to at least 32 characters.")
        expected = f"Bearer {settings.api_token}".encode("utf-8")
        provided = request.headers.get("Authorization", "").encode("utf-8")
        if not compare_digest(expected, provided):
            return jsonify(error="Authorization required."), 401, {"WWW-Authenticate": "Bearer"}

    @app.after_request
    def private_response(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(InvalidRequest)
    def invalid_request(exc):
        return jsonify(ok=False, error=str(exc)), 400

    @app.errorhandler(ConfigurationError)
    def configuration_error(exc):
        return jsonify(ok=False, error=str(exc)), 503

    @app.errorhandler(InvalidModelResponse)
    @app.errorhandler(OpenAIError)
    def provider_error(exc):
        app.logger.warning("Resume provider request failed (%s)", type(exc).__name__)
        return jsonify(ok=False, error="The AI provider did not return a usable response."), 502

    @app.errorhandler(413)
    def request_too_large(_):
        return jsonify(ok=False, error="The request is too large."), 413

    @app.errorhandler(500)
    def internal_error(_):
        return jsonify(ok=False, error="The backend could not complete the request."), 500

    @app.get("/api/health")
    def health():
        return jsonify(
            status="ok",
            port=settings.port,
            service="job-hunter-toolkit-backend",
            typst_available=HAS_TYPST,
        )

    @app.post("/api/generate-resume")
    def generate():
        data = payload()
        job_description = text_field(data, "job_description", required=True, limit=16000)
        company = text_field(data, "company", limit=240)
        candidate = load_candidate(settings.candidate_path)
        filename = generate_tailored_resume(settings, candidate, job_description, company)
        return jsonify(ok=True, filename=filename, source="tailored")

    @app.get("/api/resume/<filename>")
    def download(filename):
        if not RESUME_NAME.fullmatch(filename):
            return jsonify(error="Resume not found."), 404
        generated_dir = settings.generated_dir.resolve()
        path = (generated_dir / filename).resolve()
        if path.parent != generated_dir or not path.is_file():
            return jsonify(error="Resume not found."), 404
        return send_file(path, mimetype="application/pdf", as_attachment=True, download_name=filename)

    @app.post("/api/ai-answer")
    def answer():
        data = payload()
        question = text_field(data, "question", required=True, limit=3000)
        options = option_list(data)
        job_description = text_field(data, "job_description", limit=4000)
        company = text_field(data, "company", limit=240)
        candidate = load_candidate(settings.candidate_path)
        suggestion = suggest_answer(settings, candidate, question, options, job_description, company)
        return jsonify(ok=True, answer=suggestion, needs_review=True)

    return app


settings = Settings.from_env()
app = create_app(settings)

if __name__ == "__main__":
    app.run(host=settings.host, port=settings.port, debug=False)
