/* EasyWorship 7 Media Sidekick — Offline Vanilla JS Client */

(() => {
  "use strict";

  const THEME_STORAGE_KEY = "ew7-sidekick-theme";
  const URL_DETECT_RE = /^https?:\/\/\S+/i;

  const elements = {
    tabButtons: Array.from(document.querySelectorAll(".tab-btn")),
    tabPanels: {
      lyrics: document.getElementById("panel-lyrics"),
      media: document.getElementById("panel-media"),
      setlist: document.getElementById("panel-setlist"),
    },
    badgeDevMode: document.getElementById("badge-dev-mode"),
    badgeEw7Folders: document.getElementById("badge-ew7-folders"),
    badgeYtDlp: document.getElementById("badge-yt-dlp"),
    badgeFfmpeg: document.getElementById("badge-ffmpeg"),
    badgeDeno: document.getElementById("badge-deno"),
    stripVideosDir: document.getElementById("strip-videos-dir"),
    stripAudioDir: document.getElementById("strip-audio-dir"),
    chipSlideLines: document.getElementById("chip-slide-lines"),
    chipAsciiFallback: document.getElementById("chip-ascii-fallback"),
    chipVideoPreset: document.getElementById("chip-video-preset"),
    chipLoudnorm: document.getElementById("chip-loudnorm"),
    btnThemeToggle: document.getElementById("btn-theme-toggle"),
    iconThemeSun: document.getElementById("icon-theme-sun"),
    iconThemeMoon: document.getElementById("icon-theme-moon"),
    themeToggleLabel: document.getElementById("theme-toggle-label"),
    btnRefreshHealth: document.getElementById("btn-refresh-health"),
    btnOpenSettings: document.getElementById("btn-open-settings"),
    btnCloseSettings: document.getElementById("btn-close-settings"),
    btnCancelSettings: document.getElementById("btn-cancel-settings"),
    btnSaveSettings: document.getElementById("btn-save-settings"),
    settingsModal: document.getElementById("settings-modal"),
    settingsForm: document.getElementById("settings-form"),
    settingsFeedback: document.getElementById("settings-feedback"),
    modalRoutingBanner: document.getElementById("modal-routing-banner"),
    modalRoutingTitle: document.getElementById("modal-routing-title"),
    modalActiveVideos: document.getElementById("modal-active-videos"),
    modalActiveAudio: document.getElementById("modal-active-audio"),
    inputEw7Videos: document.getElementById("input-ew7-videos"),
    inputEw7Audio: document.getElementById("input-ew7-audio"),
    inputSlidesOutput: document.getElementById("input-slides-output"),
    inputSlideLines: document.getElementById("input-slide-lines"),
    inputVideoPreset: document.getElementById("input-video-preset"),
    inputLoudnorm: document.getElementById("input-loudnorm"),
    inputAsciiFallback: document.getElementById("input-ascii-fallback"),
    inputLanBind: document.getElementById("input-lan-bind"),
    toast: document.getElementById("toast"),
    // Tab 2: Video & Audio Drop
    mediaSearchForm: document.getElementById("media-search-form"),
    mediaQueryInput: document.getElementById("media-query-input"),
    btnMediaLookup: document.getElementById("btn-media-lookup"),
    mediaInputMode: document.getElementById("media-input-mode"),
    mediaPreset: document.getElementById("media-preset"),
    mediaStart: document.getElementById("media-start"),
    mediaEnd: document.getElementById("media-end"),
    mediaLoudnorm: document.getElementById("media-loudnorm"),
    mediaError: document.getElementById("media-error"),
    mediaProgressCard: document.getElementById("media-progress-card"),
    mediaProgressStatus: document.getElementById("media-progress-status"),
    mediaProgressTitle: document.getElementById("media-progress-title"),
    mediaProgressPercent: document.getElementById("media-progress-percent"),
    mediaProgressSpeed: document.getElementById("media-progress-speed"),
    mediaProgressTrack: document.getElementById("media-progress-track"),
    mediaProgressFill: document.getElementById("media-progress-fill"),
    mediaProgressResult: document.getElementById("media-progress-result"),
    mediaSelectedCard: document.getElementById("media-selected-card"),
    selectedMediaThumb: document.getElementById("selected-media-thumb"),
    selectedMediaThumbFallback: document.getElementById("selected-media-thumb-fallback"),
    selectedMediaDuration: document.getElementById("selected-media-duration"),
    selectedMediaTitle: document.getElementById("selected-media-title"),
    selectedMediaChannel: document.getElementById("selected-media-channel"),
    selectedMediaFilename: document.getElementById("selected-media-filename"),
    btnMediaDrop: document.getElementById("btn-media-drop"),
    btnMediaClear: document.getElementById("btn-media-clear"),
    mediaResultsSection: document.getElementById("media-results-section"),
    mediaResultsCount: document.getElementById("media-results-count"),
    mediaResultsGrid: document.getElementById("media-results-grid"),
  };

  let toastTimer = null;
  let activeEventSource = null;
  let selectedMedia = null;
  let currentResults = [];
  let latestHealth = null;
  let mediaDefaultsInitialized = false;

  function showToast(message, variant = "ok") {
    elements.toast.textContent = message;
    elements.toast.className = `toast ${variant}`;
    if (toastTimer) {
      window.clearTimeout(toastTimer);
    }
    toastTimer = window.setTimeout(() => {
      elements.toast.classList.add("hidden");
    }, 3200);
  }

  function setBadge(el, state, label, title) {
    el.className = `badge badge-${state}`;
    el.innerHTML = `<span class="dot"></span>${label}`;
    if (title) {
      el.title = title;
    }
  }

  // --- Theme Persistence (Light / Dark) ---

  function applyTheme(theme) {
    const resolved = theme === "light" ? "light" : "dark";
    document.documentElement.dataset.theme = resolved;
    const isLight = resolved === "light";
    elements.btnThemeToggle.setAttribute("aria-pressed", isLight ? "true" : "false");
    elements.iconThemeSun.classList.toggle("hidden", !isLight);
    elements.iconThemeMoon.classList.toggle("hidden", isLight);
    elements.themeToggleLabel.textContent = isLight ? "Dark" : "Light";
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, resolved);
    } catch (_err) {
      // Ignore storage restrictions.
    }
  }

  function initTheme() {
    let saved = "dark";
    try {
      const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
      if (stored === "light" || stored === "dark") {
        saved = stored;
      }
    } catch (_err) {
      saved = "dark";
    }
    applyTheme(saved);
  }

  function toggleTheme() {
    const current = document.documentElement.dataset.theme || "dark";
    applyTheme(current === "dark" ? "light" : "dark");
  }

  // --- Tabs ---

  function switchTab(tabKey) {
    elements.tabButtons.forEach((btn) => {
      const active = btn.dataset.tab === tabKey;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });

    Object.entries(elements.tabPanels).forEach(([key, panel]) => {
      const active = key === tabKey;
      panel.classList.toggle("active", active);
      panel.hidden = !active;
    });
  }

  // --- Health & Settings ---

  function applyHealthToUi(health) {
    latestHealth = health;
    elements.badgeDevMode.classList.toggle("hidden", !health.dev_mode);

    const foldersOk = Boolean(health.ew7_videos_ok && health.ew7_audio_ok);
    if (foldersOk) {
      const detail = health.dev_mode
        ? `Dev-Mode fallback writable: ${health.active_videos_dir}`
        : `EasyWorship folders writable: ${health.active_videos_dir}`;
      setBadge(elements.badgeEw7Folders, "ok", "EW7 Ready", detail);
    } else {
      const missingParts = [];
      if (!health.ew7_videos_ok) missingParts.push("Videos");
      if (!health.ew7_audio_ok) missingParts.push("Audio");
      setBadge(
        elements.badgeEw7Folders,
        "err",
        "Folder Error",
        `Output folder not writable: ${missingParts.join(", ")}`
      );
    }

    setBadge(
      elements.badgeYtDlp,
      health.yt_dlp_ok ? "ok" : "err",
      health.yt_dlp_ok ? "yt-dlp" : "yt-dlp Missing",
      health.yt_dlp_ok ? "./bin/yt-dlp.exe detected" : "Place yt-dlp.exe inside /bin"
    );
    setBadge(
      elements.badgeFfmpeg,
      health.ffmpeg_ok ? "ok" : "err",
      health.ffmpeg_ok ? "FFmpeg" : "FFmpeg Missing",
      health.ffmpeg_ok ? "./bin/ffmpeg.exe detected" : "Place ffmpeg.exe inside /bin"
    );
    setBadge(
      elements.badgeDeno,
      health.deno_ok ? "ok" : "err",
      health.deno_ok ? "Deno" : "Deno Missing",
      health.deno_ok ? "./bin/deno.exe detected" : "Place deno.exe (v2.3.0+) inside /bin"
    );

    elements.stripVideosDir.textContent = health.active_videos_dir || "-";
    elements.stripAudioDir.textContent = health.active_audio_dir || "-";
  }

  function applySettingsSummaryChips(settings) {
    elements.chipSlideLines.textContent = `Slide Grouping: ${settings.default_slide_lines} lines`;
    elements.chipAsciiFallback.textContent = `ASCII Fallback (\u025B\u2192e, \u0254\u2192o, \u014B\u2192n): ${
      settings.default_ascii_fallback ? "ON" : "OFF"
    }`;
    const presetLabels = {
      "720p": "720p Live Rescue (MP4)",
      "1080p": "1080p Prep (MP4)",
      mp3: "Audio Only (MP3)",
    };
    elements.chipVideoPreset.textContent = `Default Preset: ${
      presetLabels[settings.default_video_preset] || settings.default_video_preset
    }`;
    elements.chipLoudnorm.textContent = `Level Audio (loudnorm): ${
      settings.default_loudnorm ? "ON" : "OFF"
    }`;

    if (!mediaDefaultsInitialized) {
      elements.mediaPreset.value = settings.default_video_preset || "720p";
      elements.mediaLoudnorm.checked = Boolean(settings.default_loudnorm);
      mediaDefaultsInitialized = true;
    }
  }

  function populateSettingsForm(settings) {
    elements.inputEw7Videos.value = settings.ew7_videos_dir;
    elements.inputEw7Audio.value = settings.ew7_audio_dir;
    elements.inputSlidesOutput.value = settings.slides_output_dir;
    elements.inputSlideLines.value = String(settings.default_slide_lines);
    elements.inputVideoPreset.value = settings.default_video_preset;
    elements.inputLoudnorm.checked = Boolean(settings.default_loudnorm);
    elements.inputAsciiFallback.checked = Boolean(settings.default_ascii_fallback);
    elements.inputLanBind.checked = Boolean(settings.lan_bind);

    elements.modalActiveVideos.textContent = settings.active_videos_dir;
    elements.modalActiveAudio.textContent = settings.active_audio_dir;
    elements.modalRoutingBanner.classList.toggle("is-dev", Boolean(settings.dev_mode));
    elements.modalRoutingBanner.classList.toggle("is-ok", !settings.dev_mode);
    elements.modalRoutingTitle.textContent = settings.dev_mode
      ? "DEV MODE Active \u2014 Configured EW7 folders not found; using local ./data/dev_ew7/ fallback"
      : "EasyWorship Folders Connected \u2014 Direct drop active";

    applySettingsSummaryChips(settings);
  }

  async function refreshHealth() {
    try {
      const response = await fetch("/api/health", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`Health check returned ${response.status}`);
      }
      const data = await response.json();
      applyHealthToUi(data);
    } catch (_err) {
      setBadge(elements.badgeEw7Folders, "err", "Folder Error", "Cannot reach local server");
      showToast("Unable to fetch health status from local server.", "err");
    }
  }

  async function loadSettings() {
    const response = await fetch("/api/settings", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`Settings fetch returned ${response.status}`);
    }
    const data = await response.json();
    populateSettingsForm(data);
    return data;
  }

  function setFormFeedback(message, type) {
    if (!message) {
      elements.settingsFeedback.classList.add("hidden");
      elements.settingsFeedback.textContent = "";
      return;
    }
    elements.settingsFeedback.textContent = message;
    elements.settingsFeedback.className = `form-feedback ${type}`;
  }

  async function openSettingsModal() {
    setFormFeedback("", "");
    elements.settingsModal.classList.remove("hidden");
    try {
      await loadSettings();
      elements.inputEw7Videos.focus();
    } catch (_err) {
      setFormFeedback("Could not load settings from /api/settings.", "error");
    }
  }

  function closeSettingsModal() {
    elements.settingsModal.classList.add("hidden");
    setFormFeedback("", "");
  }

  async function handleSaveSettings(event) {
    event.preventDefault();
    setFormFeedback("", "");
    elements.btnSaveSettings.disabled = true;

    const payload = {
      ew7_videos_dir: elements.inputEw7Videos.value.trim(),
      ew7_audio_dir: elements.inputEw7Audio.value.trim(),
      slides_output_dir: elements.inputSlidesOutput.value.trim(),
      default_slide_lines: Number(elements.inputSlideLines.value),
      default_video_preset: elements.inputVideoPreset.value,
      default_loudnorm: elements.inputLoudnorm.checked,
      default_ascii_fallback: elements.inputAsciiFallback.checked,
      lan_bind: elements.inputLanBind.checked,
    };

    try {
      const response = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const body = await response.json();
      if (!response.ok) {
        const msg = Array.isArray(body.detail)
          ? body.detail.map((item) => item.msg).join("; ")
          : body.detail || "Failed to save settings.";
        setFormFeedback(msg, "error");
        return;
      }

      mediaDefaultsInitialized = false;
      populateSettingsForm(body);
      await refreshHealth();
      setFormFeedback("Settings saved to /data/config.json.", "success");
      showToast("Settings saved.", "ok");
    } catch (_err) {
      setFormFeedback("Network error while saving settings.", "error");
    } finally {
      elements.btnSaveSettings.disabled = false;
    }
  }

  // --- Tab 2: Video & Audio Dropper ---

  function isUrlInput(value) {
    return URL_DETECT_RE.test((value || "").trim());
  }

  function sanitizePreviewName(title) {
    const cleaned = (title || "")
      .replace(/[\\/:*?"<>|\x00-\x1f\x7f]+/g, "")
      .replace(/\s+/g, " ")
      .replace(/^[ .]+|[ .]+$/g, "")
      .slice(0, 120)
      .replace(/[ .]+$/g, "");
    return cleaned || "media_download";
  }

  function setMediaError(message) {
    if (!message) {
      elements.mediaError.classList.add("hidden");
      elements.mediaError.textContent = "";
      return;
    }
    elements.mediaError.textContent = message;
    elements.mediaError.className = "form-feedback error";
  }

  function updateMediaInputMode() {
    const val = elements.mediaQueryInput.value.trim();
    const urlMode = isUrlInput(val);
    elements.mediaInputMode.classList.toggle("is-url", urlMode);
    elements.mediaInputMode.textContent = urlMode
      ? "URL Mode \u2022 Direct media inspect"
      : "Search Mode \u2022 Top 5 YouTube results";
    elements.btnMediaLookup.textContent = urlMode ? "Inspect URL" : "Search YouTube";
  }

  function updateSelectedFilenamePreview() {
    if (!selectedMedia) return;
    const ext = elements.mediaPreset.value === "mp3" ? ".mp3" : ".mp4";
    const base = selectedMedia.sanitized_filename || sanitizePreviewName(selectedMedia.title);
    elements.selectedMediaFilename.textContent = `${base}${ext}`;
  }

  function selectMediaItem(item) {
    selectedMedia = item;
    elements.selectedMediaTitle.textContent = item.title || "Untitled Media";
    elements.selectedMediaChannel.textContent = item.channel
      ? `${item.channel} \u2022 ${item.duration_text || "--:--"}`
      : item.duration_text || "--:--";
    elements.selectedMediaDuration.textContent = item.duration_text || "--:--";
    updateSelectedFilenamePreview();

    if (item.thumbnail) {
      elements.selectedMediaThumb.src = item.thumbnail;
      elements.selectedMediaThumb.classList.remove("hidden");
      elements.selectedMediaThumbFallback.classList.add("hidden");
      elements.selectedMediaThumb.onerror = () => {
        elements.selectedMediaThumb.classList.add("hidden");
        elements.selectedMediaThumbFallback.classList.remove("hidden");
      };
    } else {
      elements.selectedMediaThumb.classList.add("hidden");
      elements.selectedMediaThumbFallback.classList.remove("hidden");
    }

    elements.mediaSelectedCard.classList.remove("hidden");
    renderSearchResults(currentResults);
  }

  function clearSelectedMedia() {
    selectedMedia = null;
    elements.mediaSelectedCard.classList.add("hidden");
    renderSearchResults(currentResults);
  }

  function renderSearchResults(results) {
    currentResults = results || [];
    elements.mediaResultsGrid.innerHTML = "";

    if (!currentResults.length) {
      elements.mediaResultsSection.classList.add("hidden");
      return;
    }

    elements.mediaResultsCount.textContent = `${currentResults.length} result${
      currentResults.length === 1 ? "" : "s"
    }`;

    currentResults.forEach((item) => {
      const card = document.createElement("article");
      card.className = "result-card";
      if (selectedMedia && selectedMedia.url === item.url) {
        card.classList.add("is-selected");
      }

      const thumbWrap = document.createElement("div");
      thumbWrap.className = "media-thumb-wrap";

      const fallback = document.createElement("div");
      fallback.className = "thumb-fallback";
      fallback.textContent = "VIDEO";
      thumbWrap.appendChild(fallback);

      if (item.thumbnail) {
        const img = document.createElement("img");
        img.className = "media-thumb";
        img.alt = item.title;
        img.loading = "lazy";
        img.src = item.thumbnail;
        fallback.classList.add("hidden");
        img.onerror = () => {
          img.classList.add("hidden");
          fallback.classList.remove("hidden");
        };
        thumbWrap.appendChild(img);
      }

      const dur = document.createElement("span");
      dur.className = "duration-tag";
      dur.textContent = item.duration_text || "--:--";
      thumbWrap.appendChild(dur);

      const body = document.createElement("div");
      body.className = "result-body";

      const titleEl = document.createElement("h4");
      titleEl.className = "result-title";
      titleEl.textContent = item.title;
      titleEl.title = item.title;

      const channelEl = document.createElement("p");
      channelEl.className = "result-channel";
      channelEl.textContent = item.channel || "YouTube";

      const actions = document.createElement("div");
      actions.className = "result-actions";

      const btnSelect = document.createElement("button");
      btnSelect.type = "button";
      btnSelect.className = "btn btn-secondary btn-sm";
      btnSelect.textContent = "Select";
      btnSelect.addEventListener("click", () => {
        selectMediaItem(item);
        elements.mediaSelectedCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });

      const btnDrop = document.createElement("button");
      btnDrop.type = "button";
      btnDrop.className = "btn btn-primary btn-sm";
      btnDrop.textContent = "Drop";
      btnDrop.addEventListener("click", () => {
        selectMediaItem(item);
        startMediaDownload(item);
      });

      actions.appendChild(btnSelect);
      actions.appendChild(btnDrop);
      body.appendChild(titleEl);
      body.appendChild(channelEl);
      body.appendChild(actions);

      card.appendChild(thumbWrap);
      card.appendChild(body);
      elements.mediaResultsGrid.appendChild(card);
    });

    elements.mediaResultsSection.classList.remove("hidden");
  }

  async function handleMediaLookup(event) {
    event.preventDefault();
    setMediaError("");
    const raw = elements.mediaQueryInput.value.trim();
    if (!raw) {
      setMediaError("Enter a YouTube search query or paste a media URL.");
      return;
    }

    const urlMode = isUrlInput(raw);
    elements.btnMediaLookup.disabled = true;
    elements.btnMediaLookup.textContent = urlMode ? "Inspecting..." : "Searching...";

    try {
      if (urlMode) {
        const resp = await fetch("/api/media/inspect", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: raw }),
        });
        const body = await resp.json();
        if (!resp.ok) {
          setMediaError(body.detail || "Unable to inspect that URL.");
          return;
        }
        renderSearchResults([]);
        selectMediaItem(body);
      } else {
        const resp = await fetch(`/api/media/search?q=${encodeURIComponent(raw)}`, {
          cache: "no-store",
        });
        const body = await resp.json();
        if (!resp.ok) {
          setMediaError(body.detail || "YouTube search failed.");
          return;
        }
        if (!body.results || !body.results.length) {
          renderSearchResults([]);
          setMediaError("No matching YouTube videos were found. Try another query or paste a direct URL.");
          return;
        }
        renderSearchResults(body.results);
      }
    } catch (_err) {
      setMediaError("Could not reach local media service.");
    } finally {
      elements.btnMediaLookup.disabled = false;
      updateMediaInputMode();
    }
  }

  function closeActiveStream() {
    if (activeEventSource) {
      activeEventSource.close();
      activeEventSource = null;
    }
  }

  function updateProgressUi(evt, preset) {
    const pct = Math.max(0, Math.min(100, Number(evt.percent || 0)));
    elements.mediaProgressStatus.textContent = evt.status || "Working...";
    elements.mediaProgressPercent.textContent = `${Math.round(pct)}%`;
    elements.mediaProgressSpeed.textContent = evt.speed || "";
    elements.mediaProgressFill.style.width = `${pct}%`;
    elements.mediaProgressTrack.setAttribute("aria-valuenow", String(Math.round(pct)));

    const isComplete = evt.status === "Ready in EasyWorship!";
    const isError = evt.status === "Error" || Boolean(evt.error);

    elements.mediaProgressCard.classList.toggle("is-complete", isComplete);
    elements.mediaProgressCard.classList.toggle("is-error", isError);

    if (isComplete) {
      const targetDir = latestHealth
        ? preset === "mp3"
          ? latestHealth.active_audio_dir
          : latestHealth.active_videos_dir
        : preset === "mp3"
        ? "EW7 Audio folder"
        : "EW7 Videos folder";
      elements.mediaProgressResult.textContent = `Saved "${evt.filename}" to ${targetDir}`;
      elements.mediaProgressResult.className = "progress-result ok";
      elements.btnMediaDrop.disabled = false;
      showToast(`Ready in EasyWorship: ${evt.filename}`, "ok");
    } else if (isError) {
      elements.mediaProgressResult.textContent = evt.error || "Download failed.";
      elements.mediaProgressResult.className = "progress-result err";
      elements.btnMediaDrop.disabled = false;
      showToast("Media drop failed.", "err");
    }
  }

  async function startMediaDownload(targetItem) {
    const item = targetItem || selectedMedia;
    if (!item || !item.url) {
      setMediaError("Select a video or inspect a URL first.");
      return;
    }

    setMediaError("");
    closeActiveStream();

    const preset = elements.mediaPreset.value;
    const payload = {
      url: item.url,
      preset,
      start_time: elements.mediaStart.value.trim() || null,
      end_time: elements.mediaEnd.value.trim() || null,
      loudnorm: elements.mediaLoudnorm.checked,
      title_override: item.title || null,
    };

    elements.btnMediaDrop.disabled = true;
    elements.mediaProgressCard.classList.remove("hidden", "is-complete", "is-error");
    elements.mediaProgressResult.classList.add("hidden");
    elements.mediaProgressTitle.textContent = `${item.title} (${preset.toUpperCase()})`;
    updateProgressUi({ status: "Searching", percent: 0, speed: "" }, preset);

    try {
      const resp = await fetch("/api/media/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        const msg = Array.isArray(body.detail)
          ? body.detail.map((entry) => entry.msg).join("; ")
          : body.detail || "Could not start download.";
        elements.mediaProgressCard.classList.add("hidden");
        setMediaError(msg);
        elements.btnMediaDrop.disabled = false;
        return;
      }

      const source = new EventSource(`/api/media/progress/${encodeURIComponent(body.job_id)}`);
      activeEventSource = source;

      source.onmessage = (messageEvent) => {
        try {
          const evt = JSON.parse(messageEvent.data);
          updateProgressUi(evt, preset);
          if (evt.status === "Ready in EasyWorship!" || evt.status === "Error") {
            closeActiveStream();
          }
        } catch (_parseErr) {
          // Ignore malformed event chunk.
        }
      };

      source.onerror = () => {
        if (activeEventSource) {
          closeActiveStream();
          if (
            !elements.mediaProgressCard.classList.contains("is-complete") &&
            !elements.mediaProgressCard.classList.contains("is-error")
          ) {
            updateProgressUi(
              { status: "Error", percent: 0, error: "Lost connection to live progress stream." },
              preset
            );
          }
        }
      };
    } catch (_err) {
      elements.mediaProgressCard.classList.add("hidden");
      setMediaError("Could not reach /api/media/download.");
      elements.btnMediaDrop.disabled = false;
    }
  }

  // --- Event Binding & Init ---

  function bindEvents() {
    elements.tabButtons.forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    elements.btnThemeToggle.addEventListener("click", toggleTheme);

    elements.btnRefreshHealth.addEventListener("click", async () => {
      await refreshHealth();
      showToast("System health refreshed.", "ok");
    });

    elements.btnOpenSettings.addEventListener("click", openSettingsModal);
    elements.btnCloseSettings.addEventListener("click", closeSettingsModal);
    elements.btnCancelSettings.addEventListener("click", closeSettingsModal);
    elements.settingsForm.addEventListener("submit", handleSaveSettings);

    elements.settingsModal.addEventListener("click", (event) => {
      if (event.target === elements.settingsModal) {
        closeSettingsModal();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !elements.settingsModal.classList.contains("hidden")) {
        closeSettingsModal();
      }
    });

    // Tab 2 Media events
    elements.mediaQueryInput.addEventListener("input", updateMediaInputMode);
    elements.mediaPreset.addEventListener("change", updateSelectedFilenamePreview);
    elements.mediaSearchForm.addEventListener("submit", handleMediaLookup);
    elements.btnMediaDrop.addEventListener("click", () => startMediaDownload(selectedMedia));
    elements.btnMediaClear.addEventListener("click", clearSelectedMedia);
  }

  async function init() {
    initTheme();
    bindEvents();
    updateMediaInputMode();
    await refreshHealth();
    try {
      await loadSettings();
    } catch (_err) {
      // Retain safe default chips if initial settings fetch fails transiently.
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
