export const DEFAULT_SERVER_URL = "http://127.0.0.1:5000";

export const profileFields = [
  ["firstName", "First name", "text"],
  ["lastName", "Last name", "text"],
  ["email", "Email", "email"],
  ["phone", "Phone", "tel"],
  ["location", "Location", "text"],
  ["city", "City", "text"],
  ["state", "State or region", "text"],
  ["country", "Country", "text"],
  ["postalCode", "Postal code", "text"],
  ["currentTitle", "Current title", "text"],
  ["currentCompany", "Current employer", "text"],
  ["linkedin", "LinkedIn URL", "url"],
  ["github", "GitHub URL", "url"],
  ["website", "Website or portfolio URL", "url"],
];

export function normalizeAddress(value) {
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new Error("Enter a complete backend URL.");
  }
  const loopback = ["127.0.0.1", "localhost"].includes(url.hostname);
  if (url.protocol !== "https:" && !(url.protocol === "http:" && loopback)) {
    throw new Error("Use HTTPS for remote backends or HTTP on localhost.");
  }
  if (url.username || url.password || url.search || url.hash || url.pathname !== "/") {
    throw new Error("Enter the backend origin without credentials, a path, or a query.");
  }

  return { url: url.origin, permission: url.protocol + "//" + url.hostname + "/*" };
}

export async function getSettings() {
  const { userProfile, recruitmentProfile, resumeBackend } = await chrome.storage.local.get([
    "userProfile", "recruitmentProfile", "resumeBackend",
  ]);
  const source = recruitmentProfile ?? userProfile ?? {};
  const profile = {};
  for (const [key] of profileFields) {
    profile[key] = typeof source[key] === "string" ? source[key] : "";
  }
  return {
    profile,
    backend: resumeBackend ?? { url: DEFAULT_SERVER_URL, token: "" },
  };
}
