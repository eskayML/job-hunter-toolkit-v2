import { checkBackend } from "../shared/backend.js";
import { DEFAULT_SERVER_URL, getSettings, normalizeAddress, profileFields } from "../shared/settings.js";

const backendForm = document.getElementById("backend-form");
const addressInput = document.getElementById("backend-url");
const tokenInput = document.getElementById("backend-token");
const backendStatus = document.getElementById("backend-status");
const profileForm = document.getElementById("profile-form");
const profileStatus = document.getElementById("profile-status");
const profileInputs = new Map();

backendForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const save = event.submitter;
  save.disabled = true;
  try {
    const { url, permission } = normalizeAddress(addressInput.value.trim());
    const token = tokenInput.value.trim();
    if (token && /[^!-~]/.test(token)) throw new Error("The access token cannot contain spaces or non-ASCII characters.");
    if (!await chrome.permissions.request({ origins: [permission] })) {
      throw new Error("Chrome did not grant access to this backend.");
    }
    const previous = (await getSettings()).backend;
    await chrome.storage.local.set({ resumeBackend: { url, token } });
    const oldPermission = normalizeAddress(previous.url).permission;
    if (oldPermission !== permission) await chrome.permissions.remove({ origins: [oldPermission] });
    addressInput.value = url;
    backendStatus.textContent = "Backend settings saved.";
  } catch (error) {
    backendStatus.textContent = error.message;
  } finally {
    save.disabled = false;
  }
});

document.getElementById("test-backend").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  button.disabled = true;
  backendStatus.textContent = "Checking the saved backend URL…";
  try {
    await checkBackend((await getSettings()).backend);
    backendStatus.textContent = "Backend is reachable.";
  } catch (error) {
    backendStatus.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

profileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const recruitmentProfile = Object.fromEntries(
      Array.from(profileInputs, ([key, input]) => [key, input.value.trim()])
    );
    await chrome.storage.local.set({ recruitmentProfile });
    profileStatus.textContent = "Profile saved.";
  } catch (error) {
    profileStatus.textContent = error.message;
  }
});

async function initialize() {
  const { profile, backend } = await getSettings();
  addressInput.value = backend.url || DEFAULT_SERVER_URL;
  tokenInput.value = backend.token || "";
  const wrapper = document.getElementById("profile-fields");
  for (const [key, name, type] of profileFields) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    input.type = type;
    input.value = profile[key];
    input.maxLength = 300;
    label.append(name, input);
    wrapper.append(label);
    profileInputs.set(key, input);
  }
}

initialize().catch((error) => {
  profileStatus.textContent = error.message;
});
