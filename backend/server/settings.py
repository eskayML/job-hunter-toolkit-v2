import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]


class ConfigurationError(Exception):
    pass


@dataclass(frozen=True)
class ProviderPreset:
    url: str
    model: str
    key_variable: str


PROVIDER_PRESETS = {
    "openai": ProviderPreset("https://api.openai.com/v1", "gpt-4o-mini", "OPENAI_API_KEY"),
    "deepseek": ProviderPreset("https://api.deepseek.com", "deepseek-flash", "DEEPSEEK_API_KEY"),
    "openrouter": ProviderPreset(
        "https://openrouter.ai/api/v1", "openai/gpt-4o-mini", "OPENROUTER_API_KEY"
    ),
}


@dataclass(frozen=True)
class Settings:
    candidate_path: Path = BACKEND_DIR / "private" / "candidate.json"
    generated_dir: Path = BACKEND_DIR / "private" / "generated"
    host: str = "127.0.0.1"
    port: int = 5000
    api_token: str = field(default="", repr=False)
    llm_api_key: str = field(default="", repr=False)
    llm_api_url: str = PROVIDER_PRESETS["openai"].url
    llm_model: str = PROVIDER_PRESETS["openai"].model
    llm_provider: str = ""

    @classmethod
    def from_env(cls):
        load_dotenv(BACKEND_DIR.parent / ".env", interpolate=False)
        provider = os.environ.get("LLM_PROVIDER", "").strip().lower()
        if provider and provider not in PROVIDER_PRESETS and provider != "custom":
            raise ConfigurationError("Set LLM_PROVIDER to openai, deepseek, openrouter, or custom.")

        url = os.environ.get("LLM_API_URL", "").strip()
        model = os.environ.get("LLM_MODEL", "").strip()
        api_key = os.environ.get("LLM_API_KEY", "").strip()
        preset = PROVIDER_PRESETS.get(provider)
        if not provider and not url:
            preset = PROVIDER_PRESETS["openai"]
        if preset:
            url = url or preset.url
            model = model or preset.model
            api_key = api_key or os.environ.get(preset.key_variable, "").strip()
        elif not provider:
            # Existing installations can still supply their URL and key directly.
            model = model or PROVIDER_PRESETS["openai"].model

        return cls(
            host=os.environ.get("JOB_HUNTER_HOST", cls.host),
            port=int(os.environ.get("JOB_HUNTER_PORT", cls.port)),
            api_token=os.environ.get("JOB_HUNTER_API_TOKEN", ""),
            llm_api_key=api_key,
            llm_api_url=url,
            llm_model=model,
            llm_provider=provider,
        )
