async function activeTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab?.id === undefined || !/^https?:\/\//i.test(tab.url || "")) {
    throw new Error("Open an application or job listing in the active tab.");
  }
  return tab;
}

export async function inspectTab(action, { profile = {}, attachment } = {}) {
  const tab = await activeTab();
  const [loaded] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    files: ["/content/page.js", "/content/fields.js", "/content/actions.js"],
  });
  const [run] = await chrome.scripting.executeScript({
    target: { tabId: tab.id, documentIds: [loaded.documentId] },
    func: (command, userProfile, pdf, tabUrl) => {
      try {
        if (location.href !== tabUrl) return { error: "The page has changed. Try again on the intended job tab." };
        const toolkit = globalThis.jobHunterForm;
        return command === "context" ? toolkit.context() : toolkit.act(command, userProfile, pdf);
      } catch (error) {
        return { error: error.message };
      }
    },
    args: [action, profile, attachment ?? null, tab.url],
  });
  if (run.result?.error) throw new Error(run.result.error);
  if (!run.result) throw new Error("The application page did not respond.");
  return { result: run.result, tab };
}
