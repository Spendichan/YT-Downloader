const urlForm = document.querySelector("#url-form");
const urlInput = document.querySelector("#video-url");
const ignorePlaylists = document.querySelector("#ignore-playlists");
const qualitySelect = document.querySelector("#quality-select");
const concurrencySelect = document.querySelector("#concurrency-select");
const analyzeButton = document.querySelector("#analyze-button");
const downloadButton = document.querySelector("#download-button");
const chooseDestinationButton = document.querySelector("#choose-destination");
const formError = document.querySelector("#form-error");
const previewCard = document.querySelector("#preview-card");
const jobList = document.querySelector("#job-list");
const emptyQueue = document.querySelector("#empty-queue");
const toast = document.querySelector("#toast");

let analyzedVideo = null;
let jobs = [];
let pollTimer = null;
let toastTimer = null;

function formatBytes(bytes, approximate = false) {
  if (!Number.isFinite(bytes) || bytes < 0) return "Unavailable";
  if (bytes < 1024) return `${approximate ? "~" : ""}${Math.round(bytes)} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = bytes;
  let unitIndex = -1;
  do {
    value /= 1024;
    unitIndex += 1;
  } while (value >= 1024 && unitIndex < units.length - 1);
  return `${approximate ? "~" : ""}${value.toFixed(value >= 10 ? 1 : 2)} ${units[unitIndex]}`;
}

function formatDuration(seconds) {
  if (!Number.isFinite(seconds)) return "Duration unavailable";
  const total = Math.max(0, Math.floor(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const remaining = total % 60;
  return hours
    ? `${hours}:${String(minutes).padStart(2, "0")}:${String(remaining).padStart(2, "0")}`
    : `${minutes}:${String(remaining).padStart(2, "0")}`;
}

function showError(message) {
  formError.textContent = message;
  formError.hidden = false;
}

function clearError() {
  formError.textContent = "";
  formError.hidden = true;
}

function setBusy(button, busy, busyText, idleText) {
  button.disabled = busy;
  button.querySelector("span").textContent = busy ? busyText : idleText;
}

async function postJson(path, data) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (path === "/api/browse" && response.status === 404) {
    throw new Error("This Yonder server is outdated. Close its console and restart start.bat.");
  }
  let result;
  try {
    result = await response.json();
  } catch {
    throw new Error("The local server returned an invalid response.");
  }
  if (!response.ok) throw new Error(result.error || "Something went wrong.");
  return result;
}

function setPreview(info) {
  const previousQuality = qualitySelect.value;
  analyzedVideo = info;
  previewCard.hidden = false;
  const image = document.querySelector("#preview-image");
  if (info.thumbnail) {
    image.src = info.thumbnail;
    image.hidden = false;
  } else {
    image.removeAttribute("src");
    image.hidden = true;
  }
  document.querySelector("#preview-title").textContent = info.title;
  document.querySelector("#preview-kicker").textContent = info.isPlaylist ? "PLAYLIST READY" : "VIDEO READY";
  document.querySelector("#preview-subtitle").textContent = info.isPlaylist
    ? `${info.playlistCount} ${info.playlistCount === 1 ? "video" : "videos"} in this playlist`
    : formatDuration(info.duration);
  document.querySelector("#preview-duration").textContent = info.isPlaylist
    ? `${info.playlistCount} videos`
    : formatDuration(info.duration);
  const sizeText = info.estimatedBytes == null
    ? "Unavailable"
    : `${formatBytes(info.estimatedBytes, true)}${info.estimateComplete ? "" : " · partial"}`;
  document.querySelector("#preview-size").textContent = sizeText;
  qualitySelect.replaceChildren(...info.qualities.map((quality) => {
    const option = document.createElement("option");
    option.value = quality.value;
    option.textContent = quality.label;
    return option;
  }));
  if (info.qualities.some((quality) => quality.value === previousQuality)) {
    qualitySelect.value = previousQuality;
  }
  qualitySelect.disabled = false;
  downloadButton.disabled = false;
  downloadButton.querySelector("span").textContent = info.isPlaylist && !ignorePlaylists.checked
    ? "Add playlist to queue"
    : "Add to download queue";
}

async function analyze() {
  clearError();
  if (!urlInput.value.trim()) {
    showError("Paste a YouTube video or playlist link first.");
    urlInput.focus();
    return;
  }
  analyzedVideo = null;
  previewCard.hidden = true;
  qualitySelect.disabled = true;
  downloadButton.disabled = true;
  setBusy(analyzeButton, true, "Analyzing…", "Analyze video");
  try {
    const info = await postJson("/api/info", {
      url: urlInput.value.trim(),
      ignorePlaylists: ignorePlaylists.checked,
      quality: qualitySelect.value,
    });
    setPreview(info);
  } catch (error) {
    showError(error.message);
  } finally {
    setBusy(analyzeButton, false, false, "Analyze video");
  }
}

function durationLabel(seconds) {
  if (!Number.isFinite(seconds)) return "";
  const minutes = Math.max(1, Math.ceil(seconds / 60));
  return `~${minutes} min remaining`;
}

function jobIcon(status) {
  if (status === "complete") {
    return '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m5 12 4 4L19 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  }
  if (status === "failed") {
    return '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 8v5m0 3h.01M10.3 4.9 2.8 18a2 2 0 0 0 1.7 3h15a2 2 0 0 0 1.7-3l-7.5-13.1a2 2 0 0 0-3.4 0Z" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  }
  return '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3v11m0 0 4-4m-4 4-4-4M5 16v3h14v-3" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
}

function renderJobs() {
  const activeCount = jobs.filter((job) => job.status === "downloading").length;
  const queueCount = jobs.filter((job) => job.status === "queued").length;
  document.querySelector("#queue-count").textContent = String(jobs.length);
  document.querySelector("#queue-total").textContent = String(jobs.length);
  document.querySelector("#queue-status").textContent = activeCount
    ? `${activeCount} downloading${queueCount ? ` · ${queueCount} queued` : ""}`
    : queueCount
      ? `${queueCount} waiting in queue`
      : jobs.some((job) => job.status === "complete")
        ? "Downloads complete"
        : "Ready when you are";
  emptyQueue.hidden = jobs.length > 0;
  jobList.replaceChildren();
  for (const job of jobs) {
    const card = document.createElement("article");
    card.className = "job-card";
    card.dataset.status = job.status;
    const title = job.currentTitle || job.title || "YouTube download";
    const detail = job.status === "queued"
      ? "Waiting for an open download slot"
      : job.status === "complete"
        ? "Saved to your Downloads folder"
        : job.status === "failed"
          ? "Download failed"
          : job.totalBytes
            ? `${formatBytes(job.downloadedBytes || 0)} of ${formatBytes(job.totalBytes)}`
            : durationLabel(job.eta);
    card.innerHTML = `
      <div class="job-head">
        <span class="job-mark">${jobIcon(job.status)}</span>
        <div class="job-text"><div class="job-title"></div><div class="job-detail"></div></div>
        <span class="job-percent">${job.status === "complete" ? "Done" : job.status === "failed" ? "!" : `${job.progress || 0}%`}</span>
      </div>
      <div class="progress-track"><div class="progress-fill"></div></div>
      ${job.status === "failed" ? '<div class="job-error"></div>' : ""}
    `;
    card.querySelector(".job-title").textContent = title;
    card.querySelector(".job-detail").textContent = detail;
    card.querySelector(".progress-fill").style.width = `${job.status === "complete" ? 100 : job.progress || 0}%`;
    if (job.status === "failed") card.querySelector(".job-error").textContent = job.error || "The download failed.";
    jobList.append(card);
  }
}

async function refreshJobs() {
  try {
    const response = await fetch("/api/jobs", { cache: "no-store" });
    if (!response.ok) throw new Error("Could not load the download queue.");
    const data = await response.json();
    jobs = data.jobs;
    renderJobs();
    if (jobs.some((job) => job.status === "queued" || job.status === "downloading")) {
      pollTimer = window.setTimeout(refreshJobs, 900);
    } else {
      pollTimer = null;
    }
  } catch {
    pollTimer = window.setTimeout(refreshJobs, 2500);
  }
}

function ensurePolling() {
  if (pollTimer === null) refreshJobs();
}

function showToast(message, duration = 2800) {
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), duration);
}

function updateDownloadDirectory(directory) {
  const outputLocation = document.querySelector("#output-location");
  outputLocation.textContent = directory;
  outputLocation.title = directory;
}

urlForm.addEventListener("submit", (event) => {
  event.preventDefault();
  analyze();
});

urlInput.addEventListener("input", () => {
  analyzedVideo = null;
  previewCard.hidden = true;
  downloadButton.disabled = true;
  qualitySelect.disabled = true;
  clearError();
});

document.querySelector("#paste-button").addEventListener("click", async () => {
  try {
    const text = await navigator.clipboard.readText();
    if (!text) {
      showToast("Your clipboard is empty.");
      return;
    }
    urlInput.value = text.trim();
    urlInput.focus();
  } catch {
    urlInput.focus();
    showToast("Clipboard access is unavailable. Paste your link into the field.");
  }
});

ignorePlaylists.addEventListener("change", () => {
  if (analyzedVideo) analyze();
});

qualitySelect.addEventListener("change", () => {
  if (analyzedVideo) analyze();
});

concurrencySelect.addEventListener("change", async () => {
  try {
    await postJson("/api/settings", { concurrency: Number(concurrencySelect.value) });
    showToast(`Now running up to ${concurrencySelect.value} downloads at a time.`);
  } catch (error) {
    showToast(error.message);
  }
});

chooseDestinationButton.addEventListener("click", async () => {
  chooseDestinationButton.disabled = true;
  chooseDestinationButton.querySelector("span").textContent = "Choose a folder…";
  try {
    const result = await postJson("/api/browse", {});
    if (result.cancelled) return;
    updateDownloadDirectory(result.downloadDirectory);
    showToast("Download folder updated.");
  } catch (error) {
    showToast(error.message, 6000);
  } finally {
    chooseDestinationButton.disabled = false;
    chooseDestinationButton.querySelector("span").textContent = "Choose folder";
  }
});

downloadButton.addEventListener("click", async () => {
  if (!analyzedVideo) return;
  clearError();
  downloadButton.disabled = true;
  try {
    await postJson("/api/jobs", {
      url: urlInput.value.trim(),
      ignorePlaylists: ignorePlaylists.checked,
      quality: qualitySelect.value,
    });
    showToast(analyzedVideo.isPlaylist && !ignorePlaylists.checked
      ? "Playlist added to your download queue."
      : "Video added to your download queue.");
    ensurePolling();
    document.querySelector("#queue").scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    showError(error.message);
    downloadButton.disabled = false;
  }
});

const settingsRequest = fetch("/api/settings", { cache: "no-store" })
  .then((response) => response.json())
  .then((settings) => {
    concurrencySelect.value = String(settings.concurrency);
    updateDownloadDirectory(settings.downloadDirectory);
    if (!settings.folderPickerAvailable) {
      chooseDestinationButton.disabled = true;
      chooseDestinationButton.title = "Restart Yonder with start.bat to enable folder selection.";
      chooseDestinationButton.querySelector("span").textContent = "Restart app";
      showToast("Restart Yonder with start.bat to enable folder selection.", 6000);
    }
    if (!settings.ffmpegAvailable) {
      document.querySelector("#quality-hint").textContent = "Higher resolutions require FFmpeg";
    }
  })
  .catch((error) => {
    showToast(`Could not load saved settings: ${error.message}`);
  });
void settingsRequest;
ensurePolling();
