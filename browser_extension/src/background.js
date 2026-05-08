const DEFAULT_BACKEND = "http://127.0.0.1:8000";

async function getBackendUrl() {
  const { backendUrl } = await chrome.storage.local.get({ backendUrl: DEFAULT_BACKEND });
  return backendUrl || DEFAULT_BACKEND;
}

function normalizeDomain(url) {
  try {
    const u = new URL(url);
    return (u.hostname || "").toLowerCase();
  } catch {
    return "";
  }
}

let current = {
  tabId: null,
  url: "",
  title: "",
  domain: "",
  lastSwitchMs: Date.now(),
  switchTimes: []
};

function pruneSwitches() {
  const cutoff = Date.now() - 5 * 60 * 1000;
  current.switchTimes = current.switchTimes.filter((t) => t >= cutoff);
}

async function ingestActiveTab(tab) {
  if (!tab || typeof tab.id !== "number") return;
  const url = tab.url || "";
  const title = tab.title || "";
  const domain = normalizeDomain(url);

  const now = Date.now();
  if (current.tabId !== null && tab.id !== current.tabId) {
    current.switchTimes.push(now);
  }
  current.tabId = tab.id;
  current.url = url;
  current.title = title;
  current.domain = domain;
  current.lastSwitchMs = now;
  pruneSwitches();

  const switchCount5m = Math.max(0, current.switchTimes.length);
  const backend = await getBackendUrl();

  const payload = {
    source: "browser",
    url,
    domain,
    tab_title: title,
    idle_seconds: 0,
    switch_count_5m: switchCount5m
  };

  try {
    await fetch(`${backend}/activity/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  } catch {
    // swallow errors; popup shows connectivity
  }
}

chrome.tabs.onActivated.addListener(async (activeInfo) => {
  const tab = await chrome.tabs.get(activeInfo.tabId);
  await ingestActiveTab(tab);
});

chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  if (changeInfo.status === "complete" && tab.active) {
    await ingestActiveTab(tab);
  }
});

chrome.runtime.onInstalled.addListener(async () => {
  const backendUrl = await getBackendUrl();
  await chrome.storage.local.set({ backendUrl });
});

