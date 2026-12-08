import { inspectTab } from "../shared/active-tab.js";

const queueElement = document.getElementById("queue");
const historyElement = document.getElementById("history");
const status = document.getElementById("queue-status");
const defaultSearch = '("software engineer" OR "machine learning" OR backend) ' +
  '(site:jobs.lever.co OR site:job-boards.greenhouse.io OR site:jobs.ashbyhq.com)';

function parseJobUrl(value) {
  try {
    const url = new URL(value);
    if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) return null;
    url.hash = "";
    return url.href;
  } catch {
    return null;
  }
}

async function loadLists() {
  const data = await chrome.storage.local.get(["jobQueue", "applicationHistory"]);
  return {
    queue: Array.isArray(data.jobQueue) ? data.jobQueue : [],
    history: Array.isArray(data.applicationHistory) ? data.applicationHistory : [],
  };
}

function label(job) {
  return [job.title || "Job posting", job.company].filter(Boolean).join(" · ");
}

function button(title, action) {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = title;
  element.addEventListener("click", () => {
    element.disabled = true;
    action().catch((error) => {
      status.textContent = error.message;
      element.disabled = false;
    });
  });
  return element;
}

async function updateQueue(job, applied) {
  const { queue, history } = await loadLists();
  const url = parseJobUrl(job.apply_url);
  const updates = { jobQueue: queue.filter((item) => parseJobUrl(item.apply_url) !== url) };
  if (applied) {
    updates.applicationHistory = [{
      ...job, status: "SUCCESS", completedAt: new Date().toISOString(),
    }, ...history];
  }
  await chrome.storage.local.set(updates);
  await renderLists();
  status.textContent = applied ? "Application recorded." : "Job removed.";
}

async function renderLists() {
  const { queue, history } = await loadLists();
  queueElement.replaceChildren();
  historyElement.replaceChildren();
  for (const job of queue) {
    const url = parseJobUrl(job.apply_url);
    const successful = job.status === "SUCCESS";
    if (!url || successful) continue;
    const li = document.createElement("li");
    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = label(job);
    li.append(link, button("Mark applied", () => updateQueue(job, true)), button("Remove", () => updateQueue(job, false)));
    queueElement.append(li);
  }
  for (const job of history.slice(0, 100)) {
    const li = document.createElement("li");
    li.textContent = label(job) + (job.status === "SUCCESS" ? " · Applied" : " · Review");
    historyElement.append(li);
  }
  queueElement.hidden = !queueElement.children.length;
  document.getElementById("history-panel").hidden = !historyElement.children.length;
}

async function saveCurrentJob() {
  const { result, tab } = await inspectTab("context");
  if (result.paused) throw new Error("Complete the verification challenge before saving this page.");
  const url = parseJobUrl(tab.url);
  if (!url) throw new Error("Open a job listing before saving.");
  const { queue } = await loadLists();
  if (queue.some((job) => parseJobUrl(job.apply_url) === url && job.status !== "SUCCESS")) {
    status.textContent = "This job is already in the review list.";
    return;
  }
  await chrome.storage.local.set({
    jobQueue: [{
      apply_url: url, title: result.title, company: result.company, status: "PENDING",
    }, ...queue],
  });
  await renderLists();
  status.textContent = "Job saved.";
}

export async function initializeJobs() {
  const save = document.getElementById("save-job");
  save.addEventListener("click", async () => {
    save.disabled = true;
    try {
      await saveCurrentJob();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      save.disabled = false;
    }
  });

  document.getElementById("jobs-search").addEventListener("click", () => {
    const url = new URL("https://www.google.com/search");
    const keywords = document.getElementById("job-keywords").value.trim();
    url.searchParams.set("q", keywords
      ? keywords + " (site:jobs.lever.co OR site:job-boards.greenhouse.io OR site:jobs.ashbyhq.com)"
      : defaultSearch);
    chrome.tabs.create({ url: url.href }).catch((error) => {
      status.textContent = error.message;
    });
  });

  await renderLists();
}
