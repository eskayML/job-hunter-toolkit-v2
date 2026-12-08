import { inspectTab } from "../shared/active-tab.js";
import { tailorResume } from "../shared/backend.js";
import { downloadPdf, pdfBytes, safeFilename, toBase64 } from "../shared/resume.js";
import { getSettings } from "../shared/settings.js";
import { initializeJobs } from "./review-list.js";

const byId = (id) => document.getElementById(id);
const formStatus = byId("form-status");
const resumeStatus = byId("resume-status");
const remainingFields = byId("remaining");
const actions = ["scan", "fill", "attach", "capture", "tailor"];
const challengeText = "A verification challenge is visible. Complete it manually and review the form before continuing.";

function showFormResult(result, action) {
  remainingFields.replaceChildren();
  remainingFields.hidden = true;
  if (result.paused) {
    formStatus.textContent = challengeText;
    return;
  }
  if (!result.fields) {
    formStatus.textContent = "No compatible application form was found. Open the application form or continue manually.";
    return;
  }
  const platform = result.ats ? ` on ${result.ats}` : "";
  formStatus.textContent = action === "scan" ? `Found ${result.fields} fields${platform}.` :
    action === "attach" ? "PDF selected on the form. Confirm the upload on the page." :
    `Filled ${result.changed} profile fields. Review the form before submitting.`;
  const required = result.remaining.slice(0, 20);
  for (const label of required) {
    const item = document.createElement("li");
    item.textContent = "Required: " + label;
    remainingFields.append(item);
  }
  if (required.length < result.remaining.length) {
    const item = document.createElement("li");
    item.textContent = `And ${result.remaining.length - required.length} more.`;
    remainingFields.append(item);
  }
  remainingFields.hidden = required.length === 0;
}

function onAction(buttonId, status, fn) {
  byId(buttonId).addEventListener("click", async () => {
    for (const id of actions) byId(id).disabled = true;
    status.textContent = "";
    try {
      await fn();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      for (const id of actions) byId(id).disabled = false;
    }
  });
}

byId("settings").addEventListener("click", () => chrome.runtime.openOptionsPage());

onAction("scan", formStatus, async () => {
  const { result } = await inspectTab("scan");
  showFormResult(result, "scan");
});

onAction("fill", formStatus, async () => {
  const { profile } = await getSettings();
  if (!Object.values(profile).some(Boolean)) throw new Error("Save your profile in Settings to fill this form.");
  const { result } = await inspectTab("fill", { profile });
  showFormResult(result, "fill");
});

onAction("capture", resumeStatus, async () => {
  const { result } = await inspectTab("context");
  if (result.paused) throw new Error(challengeText);
  byId("job-company").value = result.company;
  byId("job-description").value = result.description;
  if (!result.description) throw new Error("Paste the job description or open the job listing to copy it.");
  resumeStatus.textContent = "Review the copied job details before generating.";
});

onAction("tailor", resumeStatus, async () => {
  const description = byId("job-description").value.trim();
  const company = byId("job-company").value.trim();
  if (!description) throw new Error("Enter the job description before generating.");
  const { backend } = await getSettings();
  resumeStatus.textContent = "Generating tailored PDF…";
  const pdf = await tailorResume(backend, { description, company });
  downloadPdf(pdf.bytes, pdf.filename);
  resumeStatus.textContent = "PDF downloaded. Review it before attaching.";
});

onAction("attach", resumeStatus, async () => {
  const [file] = byId("upload").files;
  if (!file) throw new Error("Choose a reviewed PDF to attach.");
  const bytes = await pdfBytes(file);
  const attachment = { base64: toBase64(bytes), filename: safeFilename(file.name) };
  const { result } = await inspectTab("attach", { attachment });
  showFormResult(result, "attach");
  resumeStatus.textContent = result.paused ? challengeText : "Verify that the form accepted the selected PDF.";
});

initializeJobs().catch((error) => {
  byId("queue-status").textContent = error.message;
});
