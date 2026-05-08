const DEFAULT_BACKEND = "http://127.0.0.1:8000";

const elUrl = document.getElementById("backendUrl");
const elSave = document.getElementById("save");
const elStatus = document.getElementById("status");

async function load() {
  const { backendUrl } = await chrome.storage.local.get({ backendUrl: DEFAULT_BACKEND });
  elUrl.value = backendUrl || DEFAULT_BACKEND;
}

async function ping(url) {
  try {
    const r = await fetch(`${url}/health`);
    return r.ok;
  } catch {
    return false;
  }
}

elSave.addEventListener("click", async () => {
  const url = (elUrl.value || "").trim() || DEFAULT_BACKEND;
  await chrome.storage.local.set({ backendUrl: url });
  const ok = await ping(url);
  elStatus.textContent = ok ? "Connected to backend." : "Saved. Backend not reachable.";
});

load();

