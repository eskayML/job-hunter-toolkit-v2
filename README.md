# Job Hunter Toolkit

Job Hunter Toolkit is a Chrome extension and a Python résumé service. Use the extension to save a job for review, draft a tailored résumé, and fill common fields on a job application. Review the form and submit it on the employer’s site. If a CAPTCHA appears, complete it in the browser before using the extension again.

## Set up the résumé service

From the repository root on Windows, using Python 3.10 or newer:

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
New-Item -ItemType Directory -Force backend/private
Copy-Item backend/candidate.example.json backend/private/candidate.json
```

In `.env`, set `LLM_PROVIDER` and the API key for that provider. Each preset supplies a default URL and model.

| `LLM_PROVIDER` | Provider key variable | Default model |
| --- | --- | --- |
| `openai` | `OPENAI_API_KEY` | `gpt-4o-mini` |
| `deepseek` | `DEEPSEEK_API_KEY` | `deepseek-flash` |
| `openrouter` | `OPENROUTER_API_KEY` | `openai/gpt-4o-mini` |

`LLM_API_KEY` takes precedence over the provider-specific key. If you switch providers, clear any URL, model, or key overrides for the previous provider. For a custom OpenAI-compatible service, set `LLM_PROVIDER=custom`, `LLM_API_URL`, and `LLM_MODEL`. HTTP is supported on loopback for local providers. [OpenAI model documentation](https://developers.openai.com/api/docs/models/gpt-4o-mini) · [DeepSeek API documentation](https://api-docs.deepseek.com/) · [OpenRouter quickstart](https://openrouter.ai/docs/quickstart)

Generate a separate service token and set `JOB_HUNTER_API_TOKEN` to the result.

```powershell
backend/.venv/Scripts/python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

Update `backend/private/candidate.json` with the facts the service can use to tailor your résumé. Start the server with `start_backend.bat` or `backend/.venv/Scripts/python.exe -m backend.app`. The default address is `http://127.0.0.1:5000`. To check startup, open `/api/health` at that address. For optional Typst rendering, install `backend/requirements-typst.txt` in the same environment.

## Load the Chrome extension

1. In Chrome 120 or newer, open `chrome://extensions` and turn on **Developer mode**.
2. Choose **Load unpacked** and select `extension/`.
3. Open **Settings**, enter your backend URL and service token, choose **Save & grant access**, and set up your application profile. The profile is stored locally in Chrome. If you previously loaded the repository root as an unpacked extension, Chrome may assign a different ID when you load `extension/`, so you may need to re-enter the profile.
4. Open a job application and use **Scan form** or **Fill profile**. Sites with custom controls may require manual entry.
5. Under **Generate a tailored PDF**, review or paste the job description before generating. Review the downloaded PDF, then select it under **Résumé** and choose **Attach selected PDF**. Review the application before submitting it yourself.

## Use a remote server

Run `backend.app:app` with a production WSGI server behind an HTTPS reverse proxy. The service is designed for a single candidate profile. Anyone given its token can request new résumés and download generated PDFs if they have the corresponding download URL. Enter the HTTPS origin and service token in the extension. The backend sends the job description and relevant candidate information to your configured LLM provider.

## Repository layout

| Path | Contents |
| --- | --- |
| `extension/` | Manifest, popup, browser-side form filling, and server client |
| `backend/` | Authenticated API, résumé tailoring, and PDF rendering |
| `backend/private/` | Local candidate data and generated files, ignored by Git |
| `.env.example` | Environment variable names and example values |

Keep real résumés, credentials, browser dumps, exports, and logs in ignored locations. Run `git status --short` and `git diff --cached --stat` before committing new files. If an old commit or archive was shared, rotate any credentials it exposed and remove the shared copy where possible.
