import json
from ipaddress import ip_address
from urllib.parse import urlsplit

from openai import DefaultHttpxClient, Omit, OpenAI

from .settings import ConfigurationError, PROVIDER_PRESETS


class InvalidModelResponse(ValueError):
    pass


def _is_loopback(host):
    if host == "localhost":
        return True
    try:
        return ip_address(host).is_loopback
    except ValueError:
        return False


def _provider_url(url, provider=""):
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise ConfigurationError("Set LLM_API_URL to a valid provider URL.") from exc
    if (
        not hostname
        or port == 0
        or parsed.username is not None
        or parsed.password is not None
        or any(character in url for character in ("?", "#", "\\"))
        or any(character.isspace() for character in url)
    ):
        raise ConfigurationError("Set LLM_API_URL to a provider URL without credentials, query, or fragment.")
    preset = PROVIDER_PRESETS.get(provider)
    if preset and hostname != urlsplit(preset.url).hostname:
        raise ConfigurationError("Clear LLM_API_URL for the selected provider, or use LLM_PROVIDER=custom.")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and _is_loopback(hostname)):
        raise ConfigurationError("Use an HTTPS provider URL or HTTP on a loopback address.")
    return url


def complete_json(settings, instructions, data):
    if not settings.llm_api_url or not settings.llm_model:
        raise ConfigurationError("Set LLM_API_URL and LLM_MODEL for a custom provider.")
    url = _provider_url(settings.llm_api_url, settings.llm_provider)
    host = urlsplit(url).hostname
    local = _is_loopback(host)
    if not settings.llm_api_key and not local:
        raise ConfigurationError("Set LLM_API_KEY for your resume provider.")
    default_headers = {}
    if host != urlsplit(PROVIDER_PRESETS["openai"].url).hostname:
        default_headers = {"OpenAI-Organization": Omit(), "OpenAI-Project": Omit()}
    if not settings.llm_api_key:
        default_headers["Authorization"] = Omit()

    extra_body = None
    if settings.llm_provider == "deepseek":
        extra_body = {"thinking": {"type": "disabled"}}

    with OpenAI(
        api_key=settings.llm_api_key or "local",
        base_url=url,
        default_headers=default_headers,
        http_client=DefaultHttpxClient(follow_redirects=False, trust_env=not local),
        timeout=60,
        max_retries=1,
    ) as client:
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
            extra_body=extra_body,
        )
    if not response.choices or not response.choices[0].message.content:
        raise InvalidModelResponse("The model returned an empty response.")
    text = response.choices[0].message.content.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.partition("\n")[2].removesuffix("```").strip()
    try:
        result = json.loads(text)
    except ValueError as exc:
        raise InvalidModelResponse("The model returned invalid JSON.") from exc
    if not isinstance(result, dict):
        raise InvalidModelResponse("The model returned an unexpected JSON value.")
    return result
