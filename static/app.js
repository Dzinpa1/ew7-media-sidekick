/* EasyWorship 7 Media Sidekick — Offline Vanilla JS Shell */

(() => {
  "use strict";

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
  };

  let toastTimer = null;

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

  function applyHealthToUi(health) {
    // Yellow DEV MODE badge
    elements.badgeDevMode.classList.toggle("hidden", !health.dev_mode);

    // Green EW7 Ready vs Red Folder Error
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

    // Portable /bin executables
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
      ? "DEV MODE Active — Configured EW7 folders not found; using local ./data/dev_ew7/ fallback"
      : "EasyWorship Folders Connected — Direct drop active";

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
    } catch (err) {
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
    } catch (err) {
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

      populateSettingsForm(body);
      await refreshHealth();
      setFormFeedback("Settings saved to /data/config.json.", "success");
      showToast("Settings saved.", "ok");
    } catch (err) {
      setFormFeedback("Network error while saving settings.", "error");
    } finally {
      elements.btnSaveSettings.disabled = false;
    }
  }

  function bindEvents() {
    elements.tabButtons.forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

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
  }

  async function init() {
    bindEvents();
    await refreshHealth();
    try {
      await loadSettings();
    } catch (_err) {
      // Initial chips retain safe defaults if settings fail transiently.
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
