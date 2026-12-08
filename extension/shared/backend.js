import { normalizeAddress } from "./settings.js";
import { pdfBytes } from "./resume.js";

async function request(settings, endpoint, payload, authenticated = true) {
  const { url, permission } = normalizeAddress(settings.url);
  if (!await chrome.permissions.contains({ origins: [permission] })) {
    throw new Error("Grant access to the backend in Settings.");
  }
  const headers = new Headers();
  if (authenticated) {
    if (!settings.token) throw new Error("Set your backend access token in Settings.");
    headers.set("Authorization", "Bearer " + settings.token);
  }
  if (payload) headers.set("Content-Type", "application/json");
  let response;
  try {
    response = await fetch(url + endpoint, {
      method: payload ? "POST" : "GET",
      headers,
      body: payload ? JSON.stringify(payload) : undefined,
      credentials: "omit",
      redirect: "error",
      cache: "no-store",
      signal: AbortSignal.timeout(120000),
    });
  } catch {
    throw new Error("The backend is unreachable or timed out.");
  }
  if (response.status === 401 || response.status === 403) {
    throw new Error("The backend rejected the access token.");
  }
  if (!response.ok) throw new Error("The backend returned HTTP " + response.status + ".");
  return response;
}

export async function checkBackend(settings) {
  const response = await request(settings, "/api/health", null, false);
  const data = await response.json();
  if (data?.ok !== true && data?.status !== "ok") {
    throw new Error("Unexpected response from the backend health endpoint.");
  }
}

export async function tailorResume(settings, context) {
  const response = await request(settings, "/api/generate-resume", {
    job_description: context.description,
    company: context.company,
  });
  const data = await response.json();
  if (!data?.ok || !/^resume-[0-9a-f]{32}\.pdf$/i.test(data.filename)) {
    throw new Error("The backend did not return a valid résumé reference.");
  }
  const download = await request(settings, "/api/resume/" + encodeURIComponent(data.filename));
  if (Number(download.headers.get("content-length")) > 8 * 1024 * 1024) {
    throw new Error("The generated PDF exceeds 8 MB.");
  }
  return { filename: data.filename, bytes: await pdfBytes(await download.blob()) };
}
