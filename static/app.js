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
      slides: document.getElementById("panel-slides"),
    },
    badgeDevMode: document.getElementById("badge-dev-mode"),
    badgeEw7Folders: document.getElementById("badge-ew7-folders"),
    badgeYtDlp: document.getElementById("badge-yt-dlp"),
    badgeFfmpeg: document.getElementById("badge-ffmpeg"),
    badgeDeno: document.getElementById("badge-deno"),
    stripVideosDir: document.getElementById("strip-videos-dir"),
    stripAudioDir: document.getElementById("strip-audio-dir"),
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
    lanPairingBox: document.getElementById("lan-pairing-box"),
    lanPairingUrl: document.getElementById("lan-pairing-url"),
    lanPairingLogin: document.getElementById("lan-pairing-login"),
    settingsYtDlpVersion: document.getElementById("settings-ytdlp-version"),
    btnUpdateYtDlp: document.getElementById("btn-update-ytdlp"),
    btnUpdateYtDlpLabel: document.getElementById("btn-update-ytdlp-label"),
    ytDlpUpdateSpinner: document.getElementById("ytdlp-update-spinner"),
    ytDlpUpdateFeedback: document.getElementById("ytdlp-update-feedback"),
    toast: document.getElementById("toast"),
    // Tab 3: WhatsApp Setlist Prep
    setlistRaw: document.getElementById("setlist-raw"),
    btnSetlistParse: document.getElementById("btn-setlist-parse"),
    btnSetlistClear: document.getElementById("btn-setlist-clear"),
    setlistError: document.getElementById("setlist-error"),
    setlistChecklistCard: document.getElementById("setlist-checklist-card"),
    setlistSummary: document.getElementById("setlist-summary"),
    btnSetlistSelectAll: document.getElementById("btn-setlist-select-all"),
    btnSetlistDeselectAll: document.getElementById("btn-setlist-deselect-all"),
    btnSetlistAddRow: document.getElementById("btn-setlist-add-row"),
    setlistChecklistRows: document.getElementById("setlist-checklist-rows"),
    setlistBatchProgress: document.getElementById("setlist-batch-progress"),
    setlistBatchStatus: document.getElementById("setlist-batch-status"),
    setlistBatchCounts: document.getElementById("setlist-batch-counts"),
    setlistProgressFill: document.getElementById("setlist-progress-fill"),
    btnSetlistRun: document.getElementById("btn-setlist-run"),
    // Tab 4: IPHC Slide Generator
    slidesPdfFile: document.getElementById("slides-pdf-file"),
    btnSlidesUploadPdf: document.getElementById("btn-slides-upload-pdf"),
    btnSlidesSample: document.getElementById("btn-slides-sample"),
    btnSlidesClear: document.getElementById("btn-slides-clear"),
    slidesDeckName: document.getElementById("slides-deck-name"),
    slidesTemplateSelect: document.getElementById("slides-template-select"),
    slidesTemplateFile: document.getElementById("slides-template-file"),
    btnSlidesUploadTemplate: document.getElementById("btn-slides-upload-template"),
    slidesRawText: document.getElementById("slides-raw-text"),
    btnSlidesPreview: document.getElementById("btn-slides-preview"),
    btnSlidesGenerate: document.getElementById("btn-slides-generate"),
    slidesFeedback: document.getElementById("slides-feedback"),
    slidesOutputBox: document.getElementById("slides-output-box"),
    slidesPreviewCard: document.getElementById("slides-preview-card"),
    slidesPreviewSummary: document.getElementById("slides-preview-summary"),
    btnSlidesRecheck: document.getElementById("btn-slides-recheck"),
    slidesWarningsBox: document.getElementById("slides-warnings-box"),
    slidesPreviewGrid: document.getElementById("slides-preview-grid"),
    slidesCorrectionsCount: document.getElementById("slides-corrections-count"),
    slideConfigForm: document.getElementById("slide-config-form"),
    slideCfgMaxChars: document.getElementById("slide-cfg-max-chars"),
    slideCfgLight: document.getElementById("slide-cfg-light"),
    slideCfgMuted: document.getElementById("slide-cfg-muted"),
    slideCfgAccent: document.getElementById("slide-cfg-accent"),
    slideCfgTitleMin: document.getElementById("slide-cfg-title-min"),
    slideCfgTitleMax: document.getElementById("slide-cfg-title-max"),
    slideCfgPointMin: document.getElementById("slide-cfg-point-min"),
    slideCfgPointMax: document.getElementById("slide-cfg-point-max"),
    slideCfgVerseMin: document.getElementById("slide-cfg-verse-min"),
    slideCfgVerseMax: document.getElementById("slide-cfg-verse-max"),
    slideCfgConfMin: document.getElementById("slide-cfg-conf-min"),
    slideCfgConfMax: document.getElementById("slide-cfg-conf-max"),
    slideCfgSplitDecks: document.getElementById("slide-cfg-split-decks"),
    btnSaveSlideConfig: document.getElementById("btn-save-slide-config"),
    slideConfigFeedback: document.getElementById("slide-config-feedback"),
    slidesCorrectionsText: document.getElementById("slides-corrections-text"),
    btnSaveCorrections: document.getElementById("btn-save-corrections"),
    slidesCorrectionsFeedback: document.getElementById("slides-corrections-feedback"),
    // Tab 1: Smart Lyrics Rescue
    lyricsSearchForm: document.getElementById("lyrics-search-form"),
    lyricsQueryInput: document.getElementById("lyrics-query-input"),
    btnLyricsSearch: document.getElementById("btn-lyrics-search"),
    btnLyricsVault: document.getElementById("btn-lyrics-vault"),
    lyricsWarning: document.getElementById("lyrics-warning"),
    lyricsError: document.getElementById("lyrics-error"),
    lyricsEmptyBridge: document.getElementById("lyrics-empty-bridge"),
    lyricsEmptyQuery: document.getElementById("lyrics-empty-query"),
    lyricsEmptyHint: document.getElementById("lyrics-empty-hint"),
    btnLyricsEmptyOnline: document.getElementById("btn-lyrics-empty-online"),
    btnLyricVideoBridge: document.getElementById("btn-lyric-video-bridge"),
    lyricsResultsSection: document.getElementById("lyrics-results-section"),
    lyricsResultsHeading: document.getElementById("lyrics-results-heading"),
    lyricsResultsCount: document.getElementById("lyrics-results-count"),
    lyricsResultsList: document.getElementById("lyrics-results-list"),
    lyricsStripHeaders: document.getElementById("lyrics-strip-headers"),
    lyricsSlideLines2: document.getElementById("lyrics-slide-lines-2"),
    lyricsSlideLines4: document.getElementById("lyrics-slide-lines-4"),
    lyricsCleanCaps: document.getElementById("lyrics-clean-caps"),
    lyricsAsciiFallback: document.getElementById("lyrics-ascii-fallback"),
    lyricsTitle: document.getElementById("lyrics-title"),
    lyricsArtist: document.getElementById("lyrics-artist"),
    lyricsLanguage: document.getElementById("lyrics-language"),
    lyricsRaw: document.getElementById("lyrics-raw"),
    btnLyricsClear: document.getElementById("btn-lyrics-clear"),
    lyricsSlideCount: document.getElementById("lyrics-slide-count"),
    lyricsPreviewSlides: document.getElementById("lyrics-preview-slides"),
    btnLyricsCopy: document.getElementById("btn-lyrics-copy"),
    btnLyricsExport: document.getElementById("btn-lyrics-export"),
    btnLyricsSave: document.getElementById("btn-lyrics-save"),
    lyricsActionFeedback: document.getElementById("lyrics-action-feedback"),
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
  let defaultsInitialized = false;

  // Tab 1 Lyrics state
  let currentLyricResults = [];
  let activeLyricSource = "manual";
  let formatVersion = 0;
  let searchVersion = 0;
  let slideVersion = 0;
  let dirty = false;
  const online = document.getElementById("search-online");
  const vaultOnly = document.getElementById("vault-only");
  let lastSearchedLyricQuery = "";
  let formatDebounceTimer = null;

  // Tab 3 Setlist state
  let setlistItems = [];
  let setlistResultMap = {};
  let activeSetlistSource = null;
  let setlistRunning = false;
  let customRowCounter = 1;

  // Tab 4 Slides state
  let currentSlidesData = [];


  const SAMPLE_SLIDES_TEXT = [
    "LIFE IMPACT SERVICE - 20th December 2026",
    "",
    "SERMON OF THE WEEK",
    "Title: WALKING IN DIVINE VICTORY",
    "Scripture Reference: 1 Jn. 5:4, Ps. 91:11-12",
    "Speaker: Rev. Samuel Mensah",
    "",
    "PRAYER POINTS FOR THE WEEK",
    "1. Thank God for His unfailing mercy and protection over IPHC and Ghana. (Ps. 91:11-12)",
    "2. Pray for renewed hunger and boldness to preach the Gospel everywhere. (I Cor. 15:58)",
    "",
    "CONFESSIONS FOR THE WEEK",
    "I walk in divine victory every single day. The Lord goes before me and makes every crooked path straight. No weapon formed against my family shall prosper in Jesus' mighty name. Amen!",
  ].join("\n");

  function showToast(message, variant = "ok") {
    elements.toast.textContent = message;
    elements.toast.className = `toast ${variant}`;
    if (toastTimer) {
      globalThis.clearTimeout(toastTimer);
    }
    toastTimer = globalThis.setTimeout(() => {
      elements.toast.classList.add("hidden");
    }, 3400);
  }

  function setBadge(el, state, label, title) {
    el.className = `badge badge-${state}`;
    const dot = document.createElement("span");
    dot.className = "dot";
    el.replaceChildren(dot, label);
    if (title) {
      el.title = title;
    }
  }

  // --- Theme Persistence (Light / Dark) ---

  function applyTheme(theme) {
    const resolved = theme === "light" ? "light" : "dark";
    document.documentElement.dataset.theme = resolved;
    const isLight = resolved === "light";
    elements.btnThemeToggle.setAttribute("aria-label", isLight ? "Dark mode" : "Light mode");
    elements.btnThemeToggle.title = isLight ? "Switch to dark mode" : "Switch to light mode";
    elements.iconThemeSun.classList.toggle("hidden", isLight);
    elements.iconThemeMoon.classList.toggle("hidden", !isLight);
    elements.themeToggleLabel.textContent = isLight ? "Dark mode" : "Light mode";
    try {
      globalThis.localStorage.setItem(THEME_STORAGE_KEY, resolved);
    } catch (_err) {
      // Ignore storage restrictions.
    }
  }

  function initTheme() {
    let saved = "dark";
    try {
      const stored = globalThis.localStorage.getItem(THEME_STORAGE_KEY);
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
      btn.tabIndex = active ? 0 : -1;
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

    const foldersOk = Boolean(health.ew7_videos_ok && health.ew7_audio_ok);
    const needsSetup = !foldersOk || health.dev_mode;
    setBadge(elements.badgeDevMode, !foldersOk ? "err" : needsSetup ? "dev" : "ok",
      !foldersOk ? "Folder error" : needsSetup ? "Check folders" : "Folders ready",
      needsSetup ? "Open Settings to check where media is saved." : "EasyWorship folders are writable.");
    if (foldersOk) {
      const detail = health.dev_mode
        ? `Local folder: ${health.active_videos_dir}`
        : `EasyWorship folders writable: ${health.active_videos_dir}`;
      setBadge(elements.badgeEw7Folders, health.dev_mode ? "dev" : "ok", health.dev_mode ? "Local fallback" : "Folders ready", detail);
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

    const ytDlpLabel = health.yt_dlp_ok
      ? health.yt_dlp_version
        ? `yt-dlp ${health.yt_dlp_version}`
        : "yt-dlp"
      : "yt-dlp Missing";
    setBadge(
      elements.badgeYtDlp,
      health.yt_dlp_ok ? "ok" : "err",
      ytDlpLabel,
      health.yt_dlp_ok
        ? `./bin/yt-dlp.exe detected${health.yt_dlp_version ? ` (${health.yt_dlp_version})` : ""}`
        : "Place yt-dlp.exe inside /bin"
    );
    if (elements.settingsYtDlpVersion) {
      elements.settingsYtDlpVersion.textContent = health.yt_dlp_ok
        ? health.yt_dlp_version || "Detected"
        : "Missing";
    }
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

    setBadge(document.getElementById("badge-ffprobe"), health.ffprobe_ok ? "ok" : "dev",
      health.ffprobe_ok ? "FFprobe" : "FFprobe missing", "Codec detection for the fast copy path");
    const issues = [];
    if (health.dev_mode) issues.push("Some media will save outside EasyWorship.");
    if (!foldersOk) issues.push("A destination is not writable.");
    if (!health.yt_dlp_ok || !health.deno_ok || !health.ffmpeg_ok) issues.push("Media tools are missing.");
    const notice = document.getElementById("media-readiness");
    notice.hidden = !issues.length;
    notice.textContent = issues.length ? issues.join(" ") + " Open Settings" : "";
    elements.stripVideosDir.textContent = health.active_videos_dir || "-";
    elements.stripAudioDir.textContent = health.active_audio_dir || "-";
  }

  function applySettingsSummaryChips(settings) {
    if (!defaultsInitialized) {
      elements.mediaPreset.value = settings.default_video_preset || "720p";
      elements.mediaLoudnorm.checked = Boolean(settings.default_loudnorm);
      if (Number(settings.default_slide_lines) === 4) {
        elements.lyricsSlideLines4.checked = true;
      } else {
        elements.lyricsSlideLines2.checked = true;
      }
      elements.lyricsAsciiFallback.checked = Boolean(settings.default_ascii_fallback);
      defaultsInitialized = true;
      if (elements.lyricsRaw.value.trim()) {
        formatLyricsLive();
      }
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
      ? "Check folders. Some media will save outside EasyWorship."
      : "EasyWorship media folders found";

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
      return true;
    } catch (_err) {
      setBadge(elements.badgeEw7Folders, "err", "Folder Error", "Cannot reach local server");
      setBadge(elements.badgeDevMode, "err", "Disconnected", "Reopen Sidekick from the system tray.");
      showToast("Could not check the media folders.", "err");
      return false;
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
    if (type !== "warning") elements.settingsForm.scrollTop = elements.settingsForm.scrollHeight;
  }

  async function refreshLanPairingInfo() {
    if (!elements.lanPairingBox) return;
    try {
      const resp = await fetch("/api/settings/lan-info", { cache: "no-store" });
      if (!resp.ok) {
        elements.lanPairingBox.classList.add("hidden");
        return;
      }
      const info = await resp.json();
      if (info.lan_active && info.password) {
        const urls = Array.isArray(info.lan_urls) && info.lan_urls.length
          ? info.lan_urls.join("  •  ")
          : "Use this PC's local IP on port 8000";
        elements.lanPairingUrl.textContent = urls;
        elements.lanPairingLogin.textContent = `${info.username || "booth"} / ${info.password}`;
        elements.lanPairingBox.classList.remove("hidden");
      } else {
        elements.lanPairingBox.classList.add("hidden");
      }
    } catch (_err) {
      elements.lanPairingBox.classList.add("hidden");
    }
  }

  async function openSettingsModal() {
    setFormFeedback("", "");
    setYtDlpUpdateFeedback("", "");
    elements.inputSlideLines.disabled = true;
    elements.settingsForm.inert = true;
    showSettingsPage(0);
    elements.settingsModal.showModal();
    try {
      const settings = await loadSettings();
      const readOnly = !settings.can_manage;
      elements.settingsForm.querySelectorAll("fieldset").forEach(group => {
        group.disabled = readOnly;
      });
      if (readOnly) {
        elements.lanPairingBox.classList.add("hidden");
        setFormFeedback("Change these settings on the booth PC.", "warning");
      } else {
        void refreshLanPairingInfo();
      }
      if (latestHealth && elements.settingsYtDlpVersion) {
        elements.settingsYtDlpVersion.textContent = latestHealth.yt_dlp_ok
          ? latestHealth.yt_dlp_version || "Detected"
          : "Missing";
      }
      elements.inputSlideLines.disabled = false;
      elements.settingsForm.inert = false;
      elements.btnSaveSettings.disabled = readOnly;
    } catch (_err) {
      elements.inputSlideLines.disabled = false;
      elements.settingsForm.inert = false;
      elements.btnSaveSettings.disabled = true;
      setFormFeedback("Could not load settings. Reopen Settings to retry.", "error");
    }
  }

  function closeSettingsModal() {
    elements.settingsModal.close();
    setFormFeedback("", "");
    setYtDlpUpdateFeedback("", "");
  }

  function setYtDlpUpdateFeedback(message, type) {
    if (!message) {
      elements.ytDlpUpdateFeedback.classList.add("hidden");
      elements.ytDlpUpdateFeedback.textContent = "";
      return;
    }
    elements.ytDlpUpdateFeedback.textContent = message;
    elements.ytDlpUpdateFeedback.className = `form-feedback ${type}`;
  }

  async function handleUpdateYtDlp() {
    setYtDlpUpdateFeedback("", "");
    elements.btnUpdateYtDlp.disabled = true;
    elements.ytDlpUpdateSpinner.classList.remove("hidden");
    elements.btnUpdateYtDlpLabel.textContent = "Updating...";

    try {
      const resp = await fetch("/api/settings/update-ytdlp", { method: "POST" });
      const body = await resp.json();
      if (!resp.ok) {
        setYtDlpUpdateFeedback(body.detail || "Unable to update yt-dlp right now.", "error");
        return;
      }

      const variant =
        body.status === "updated" || body.status === "up_to_date"
          ? "success"
          : body.status === "offline"
          ? "warning"
          : "error";
      setYtDlpUpdateFeedback(body.message || "Update completed.", variant);
      await refreshHealth();
      if (body.status === "updated" || body.status === "up_to_date") {
        showToast(body.message, "ok");
      }
    } catch (_err) {
      setYtDlpUpdateFeedback("Could not check for updates.", "error");
    } finally {
      elements.btnUpdateYtDlp.disabled = false;
      elements.ytDlpUpdateSpinner.classList.add("hidden");
      elements.btnUpdateYtDlpLabel.textContent = "Update downloader";
    }
  }

  async function handleSaveSettings(event) {
    event.preventDefault();
    if (elements.btnSaveSettings.disabled) return;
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

      defaultsInitialized = false;
      populateSettingsForm(body);
      await refreshHealth();
      setFormFeedback("Settings saved.", "success");
      showToast("Settings saved.", "ok");
    } catch (_err) {
      setFormFeedback("Network error while saving settings.", "error");
    } finally {
      elements.btnSaveSettings.disabled = false;
    }
  }

  // --- Tab 1: Smart Lyrics Rescue & Offline Vault ---

  function getSelectedSlideLines() {
    return elements.lyricsSlideLines4.checked ? 4 : 2;
  }

  function setLyricsBanner(el, message, type) {
    if (!message) {
      el.classList.add("hidden");
      el.textContent = "";
      return;
    }
    el.textContent = message;
    el.className = `form-feedback ${type}`;
  }

  function getSourceMeta(source) {
    if (source === "vault") return { label: "Local Vault", cls: "source-vault" };
    if (source === "lrclib") return { label: "LRCLIB", cls: "source-lrclib" };
    if (source === "web") return { label: "Web", cls: "source-web" };
    return { label: "Local Vault", cls: "source-vault" };
  }

  async function refreshVaultCount() {
    try {
      const resp = await fetch("/api/lyrics/vault/count", { cache: "no-store" });
      if (!resp.ok) return;
      const countData = await resp.json();
      document.getElementById("vault-total").textContent = countData.count;
    } catch (_err) {
      // Non-fatal on startup.
    }
  }

  function renderLyricResults(items, headingText) {
    currentLyricResults = items || [];
    elements.lyricsResultsList.innerHTML = "";

    if (!currentLyricResults.length) {
      elements.lyricsResultsSection.classList.add("hidden");
      return;
    }

    elements.lyricsResultsHeading.textContent = headingText;
    elements.lyricsResultsCount.textContent = `${currentLyricResults.length} match${
      currentLyricResults.length === 1 ? "" : "es"
    }`;

    currentLyricResults.forEach((item, index) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "lyric-result-item";

      const top = document.createElement("div");
      top.className = "lyric-result-top";

      const titleSpan = document.createElement("span");
      titleSpan.className = "lyric-result-title";
      titleSpan.textContent = item.title;

      const meta = getSourceMeta(item.source);
      const badge = document.createElement("span");
      badge.className = `source-tag ${meta.cls}`;
      badge.textContent = meta.label;

      top.appendChild(titleSpan);
      top.appendChild(badge);
      btn.appendChild(top);

      if (item.artist) {
        const artistSpan = document.createElement("span");
        artistSpan.className = "lyric-result-artist";
        artistSpan.textContent = item.artist;
        btn.appendChild(artistSpan);
      }

      const snippetText =
        item.snippet ||
        (item.raw_lyrics || "")
          .split(/\r?\n/)
          .map((line) => line.trim())
          .find((line) => line.length > 0) ||
        "";
      if (snippetText) {
        const snippetSpan = document.createElement("span");
        snippetSpan.className = "lyric-result-snippet";
        snippetSpan.textContent = snippetText;
        btn.appendChild(snippetSpan);
      }

      btn.addEventListener("click", () => {
        Array.from(elements.lyricsResultsList.children).forEach((child, idx) => {
          child.classList.toggle("is-selected", idx === index);
        });
        loadLyricIntoEditor(item);
      });

      elements.lyricsResultsList.appendChild(btn);
    });

    elements.lyricsResultsSection.classList.remove("hidden");
  }

  function loadLyricIntoEditor(item) {
    if (dirty && !globalThis.confirm("Replace the unsaved song in the editor?")) return;
    dirty = false;
    elements.lyricsTitle.value = item.title || "";
    elements.lyricsArtist.value = item.artist || "";
    elements.lyricsLanguage.value = ["en", "tw", "ga", "ee", "other"].includes(item.language)
      ? item.language
      : "en";
    elements.lyricsRaw.value = item.raw_lyrics || "";
    activeLyricSource = item.source || "manual";
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    formatLyricsLive();
  }

  function renderSlideCards(slides) {
    elements.lyricsPreviewSlides.removeAttribute("aria-busy");
    elements.lyricsPreviewSlides.inert = false;
    elements.lyricsPreviewSlides.replaceChildren();
    elements.lyricsSlideCount.textContent = `${slides.length} slide${slides.length === 1 ? "" : "s"}`;

    document.getElementById("expand-lyrics").disabled = !slides.length;
    if (!slides.length) {
      const template = document.getElementById("empty-stage");
      elements.lyricsPreviewSlides.append(template.content.cloneNode(true));
      return;
    }

    slides.forEach((slideText, idx) => {
      const card = document.createElement("button");
      card.type = "button";
      // One keyboard entry point for long songs. The enlarged view has arrow navigation.
      card.tabIndex = -1;
      card.title = "Expand this slide";
      card.className = "slide-card";

      const num = document.createElement("span");
      num.className = "slide-card-num";
      num.textContent = `Slide ${idx + 1}`;

      const pre = document.createElement("span");
      pre.className = "slide-card-body";
      pre.textContent = slideText;

      card.appendChild(num);
      card.appendChild(pre);
      elements.lyricsPreviewSlides.appendChild(card);
    });
  }

  function markPreviewPending() {
    elements.lyricsPreviewSlides.setAttribute("aria-busy", "true");
    elements.lyricsPreviewSlides.inert = true;
    document.getElementById("expand-lyrics").disabled = true;
  }

  async function formatLyricsLive() {
    clearTimeout(formatDebounceTimer);
    const version = ++formatVersion;
    const raw = elements.lyricsRaw.value;
    if (!raw.trim()) {
      renderSlideCards([]);
      return { formatted_text: "", slides: [], slide_count: 0 };
    }

    markPreviewPending();
    const payload = {
      raw_lyrics: raw,
      strip_headers: elements.lyricsStripHeaders.checked,
      slide_lines: getSelectedSlideLines(),
      clean_caps_punctuation: elements.lyricsCleanCaps.checked,
      ascii_fallback: elements.lyricsAsciiFallback.checked,
    };

    try {
      const resp = await fetch("/api/lyrics/format", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) throw new Error("Preview unavailable");
      const data = await resp.json();
      if (version !== formatVersion) return null;
      renderSlideCards(data.slides || []);
      return data;
    } catch (_err) {
      if (version === formatVersion) {
        renderSlideCards([]);
        elements.lyricsPreviewSlides.querySelector(".slides-empty span").textContent =
          "Preview unavailable. Check Sidekick and try again.";
      }
      return null;
    }
  }

  function scheduleLiveFormat() {
    markPreviewPending();
    formatVersion++;
    if (formatDebounceTimer) {
      globalThis.clearTimeout(formatDebounceTimer);
    }
    formatDebounceTimer = globalThis.setTimeout(() => {
      formatLyricsLive();
    }, 120);
  }

  async function handleLyricsSearch(event) {
    event.preventDefault();
    const query = elements.lyricsQueryInput.value.trim();
    const useWeb = event.currentTarget === online;
    if (!query) {
      elements.lyricsQueryInput.focus();
      setLyricsBanner(elements.lyricsError, "Enter a title, artist or chorus.", "error");
      return;
    }
    const version = ++searchVersion;
    lastSearchedLyricQuery = query;
    setLyricsBanner(elements.lyricsWarning, "", "");
    setLyricsBanner(elements.lyricsError, "", "");
    elements.lyricsEmptyBridge.classList.add("hidden");
    const button = useWeb ? online : elements.btnLyricsSearch;
    const label = [...button.childNodes];
    button.disabled = true;
    button.textContent = "Searching…";
    try {
      const target = useWeb ? "search" : "vault";
      const resp = await fetch(`/api/lyrics/${target}?q=${encodeURIComponent(query)}`);
      const body = await resp.json();
      if (version !== searchVersion) return;
      if (!resp.ok) throw new Error("Search failed");
      if (body.warning) setLyricsBanner(elements.lyricsWarning, body.warning, "warning");
      const results = useWeb ? body.results : body.map(item => ({...item, source:"vault"}));
      renderLyricResults(results, useWeb ? "Search results" : "Vault matches");
      if (!results.length) {
        elements.lyricsEmptyQuery.textContent = query;
        if (elements.btnLyricsEmptyOnline) {
          elements.btnLyricsEmptyOnline.classList.toggle("hidden", useWeb);
        }
        if (elements.lyricsEmptyHint) {
          elements.lyricsEmptyHint.textContent = useWeb
            ? "Paste the words here or find a lyric video on YouTube."
            : "No vault match. Paste the words or try an online search.";
        }
        elements.lyricsEmptyBridge.classList.remove("hidden");
      } else if (results.length === 1 && !dirty && !elements.lyricsRaw.value.trim()) {
        loadLyricIntoEditor(results[0]);
      }
    } catch {
      if (version === searchVersion) setLyricsBanner(elements.lyricsError, "Search unavailable. Check the booth server.", "error");
    } finally {
      button.disabled = false;
      button.replaceChildren(...label);
    }
  }

  async function handleBrowseVault() {
    const version = ++searchVersion;
    setLyricsBanner(elements.lyricsWarning, "", "");
    setLyricsBanner(elements.lyricsError, "", "");
    elements.lyricsEmptyBridge.classList.add("hidden");

    try {
      const resp = await fetch("/api/lyrics/vault", { cache: "no-store" });
      if (!resp.ok) {
        setLyricsBanner(elements.lyricsError, "Could not read offline vault.", "error");
        return;
      }
      const songs = await resp.json();
      if (version !== searchVersion) return;
      void refreshVaultCount();
      if (!songs.length) {
        renderLyricResults([], "Offline Vault");
        setLyricsBanner(
          elements.lyricsWarning,
          "Offline Vault is empty. Paste or fetch any song and click Copy or Save to store it locally.",
          "warning"
        );
        return;
      }
      const tagged = songs.map((s) => ({ ...s, source: "vault" }));
      renderLyricResults(tagged, "Recently saved · up to 200 songs");
    } catch (_err) {
      setLyricsBanner(elements.lyricsError, "Could not open the vault.", "error");
    }
  }

  async function saveCurrentSongToVault({ silent = false } = {}) {
    const rawLyrics = elements.lyricsRaw.value.trim();
    if (!rawLyrics) {
      if (!silent) {
        setLyricsBanner(elements.lyricsActionFeedback, "Paste or enter lyrics before saving.", "error");
      }
      return null;
    }

    const fallbackTitle =
      rawLyrics
        .split(/\r?\n/)
        .map((line) => line.trim())
        .find((line) => line.length > 0 && !line.startsWith("[")) || "Untitled Song";
    const title = elements.lyricsTitle.value.trim() || fallbackTitle.slice(0, 80);
    if (!elements.lyricsTitle.value.trim()) {
      elements.lyricsTitle.value = title;
    }

    const payload = {
      title,
      artist: elements.lyricsArtist.value.trim(),
      language: elements.lyricsLanguage.value || "en",
      raw_lyrics: rawLyrics,
      source: activeLyricSource || "manual",
    };

    try {
      const resp = await fetch("/api/lyrics/vault", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        if (!silent) {
          setLyricsBanner(elements.lyricsActionFeedback, body.detail || "Could not save song.", "error");
        }
        return null;
      }
      if (rawLyrics === elements.lyricsRaw.value.trim() && title === elements.lyricsTitle.value.trim()
          && payload.artist === elements.lyricsArtist.value.trim() && payload.language === elements.lyricsLanguage.value) {
        activeLyricSource = "vault";
        dirty = false;
      }
      await refreshVaultCount();
      if (!silent) {
        setLyricsBanner(elements.lyricsActionFeedback, `Saved "${body.title}" to offline vault.`, "success");
        showToast("Saved to offline vault.", "ok");
      }
      return body;
    } catch (_err) {
      if (!silent) {
        setLyricsBanner(elements.lyricsActionFeedback, "Error saving song to vault.", "error");
      }
      return null;
    }
  }

  async function copyTextToClipboard(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (_err) {
        // Fall through to execCommand fallback (e.g. non-secure LAN HTTP context).
      }
    }

    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.style.position = "fixed";
    helper.style.opacity = "0";
    helper.style.pointerEvents = "none";
    document.body.appendChild(helper);
    helper.select();
    helper.setSelectionRange(0, helper.value.length);

    let copied = false;
    try {
      copied = document.execCommand("copy");
    } catch (_err) {
      copied = false;
    } finally {
      document.body.removeChild(helper);
    }
    return copied;
  }

  async function handleCopyForEasyWorship() {
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    if (!elements.lyricsRaw.value.trim()) {
      setLyricsBanner(elements.lyricsActionFeedback, "Enter or select lyrics before copying.", "error");
      return;
    }

    const formatted = await formatLyricsLive();
    if (!formatted) {
      setLyricsBanner(elements.lyricsActionFeedback, "Lyrics changed or formatting failed. Check the preview and retry.", "error");
      return;
    }
    const version = formatVersion;
    const textToCopy = formatted.formatted_text;
    if (!textToCopy) {
      setLyricsBanner(elements.lyricsActionFeedback, "Nothing to copy after formatting.", "error");
      return;
    }

    const copied = await copyTextToClipboard(textToCopy);
    if (!copied) {
      setLyricsBanner(
        elements.lyricsActionFeedback,
        "Browser blocked clipboard access. Please copy manually or use Export .txt.",
        "error"
      );
      return;
    }

    const saved = version === formatVersion && await saveCurrentSongToVault({ silent: true });
    if (!saved) {
      setLyricsBanner(elements.lyricsActionFeedback, "Copied to clipboard. Vault save incomplete. Check the song and save again.", "warning");
      return;
    }
    setLyricsBanner(
      elements.lyricsActionFeedback,
      "Copied! Paste into EasyWorship with Ctrl+V (auto-saved to offline vault).",
      "success"
    );
    showToast("Copied! Paste into EasyWorship with Ctrl+V", "ok");
  }

  async function handleExportLyricsTxt() {
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    const rawLyrics = elements.lyricsRaw.value.trim();
    if (!rawLyrics) {
      setLyricsBanner(elements.lyricsActionFeedback, "Enter or select lyrics before exporting.", "error");
      return;
    }

    const fallbackTitle =
      rawLyrics
        .split(/\r?\n/)
        .map((line) => line.trim())
        .find((line) => line.length > 0 && !line.startsWith("[")) || "Untitled Song";
    const title = elements.lyricsTitle.value.trim() || fallbackTitle.slice(0, 80);
    if (!elements.lyricsTitle.value.trim()) {
      elements.lyricsTitle.value = title;
    }

    const payload = {
      title,
      artist: elements.lyricsArtist.value.trim(),
      language: elements.lyricsLanguage.value || "en",
      raw_lyrics: rawLyrics,
      source: activeLyricSource || "manual",
      strip_headers: elements.lyricsStripHeaders.checked,
      slide_lines: getSelectedSlideLines(),
      clean_caps_punctuation: elements.lyricsCleanCaps.checked,
      ascii_fallback: elements.lyricsAsciiFallback.checked,
    };

    elements.btnLyricsExport.disabled = true;
    try {
      const resp = await fetch("/api/lyrics/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setLyricsBanner(elements.lyricsActionFeedback, body.detail || "Export failed.", "error");
        return;
      }
      if (rawLyrics === elements.lyricsRaw.value.trim() && title === elements.lyricsTitle.value.trim()
          && payload.artist === elements.lyricsArtist.value.trim() && payload.language === elements.lyricsLanguage.value) {
        activeLyricSource = "vault";
        dirty = false;
      }
      await refreshVaultCount();
      setLyricsBanner(
        elements.lyricsActionFeedback,
        `Exported "${body.filename}" (${body.slide_count} slides) and saved to offline vault.`,
        "success"
      );
      showToast(`Exported ${body.filename}`, "ok");
    } catch (_err) {
      setLyricsBanner(elements.lyricsActionFeedback, "Could not export the lyrics.", "error");
    } finally {
      elements.btnLyricsExport.disabled = false;
    }
  }

  function clearLyricsEditor() {
    if (dirty && !globalThis.confirm("Discard unsaved lyrics and start a new song?")) return;
    dirty = false;
    searchVersion++;
    renderLyricResults([]);
    elements.lyricsEmptyBridge.classList.add("hidden");
    elements.lyricsQueryInput.value = "";
    elements.lyricsTitle.value = "";
    elements.lyricsArtist.value = "";
    elements.lyricsLanguage.value = "en";
    elements.lyricsRaw.value = "";
    activeLyricSource = "manual";
    formatVersion++;
    renderSlideCards([]);
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    setLyricsBanner(elements.lyricsError, "", "");
    setLyricsBanner(elements.lyricsWarning, "", "");
    elements.lyricsTitle.focus();
  }

  function triggerLyricVideoEmergencyBridge() {
    const query = (lastSearchedLyricQuery || elements.lyricsQueryInput.value || "").trim();
    if (!query) return;
    switchTab("media");
    elements.mediaQueryInput.value = `${query} lyric video`;
    updateMediaInputMode();
    lookupMediaQuery();
  }

  // --- Tab 2: Video & Audio Dropper ---

  function isUrlInput(value) {
    return URL_DETECT_RE.test((value || "").trim());
  }

  function sanitizePreviewName(title) {
    const cleaned = Array.from(title || "").filter(ch => ch.charCodeAt(0) >= 32 && ch.charCodeAt(0) !== 127).join("")
      .replace(/[\\/:*?"<>|]+/g, "")
      .replace(/\s+/g, " ")
      .replace(/^[ .]+|[ .]+$/g, "")
      .slice(0, 120)
      .replace(/[ .]+$/g, "");
    return cleaned.replace(/^(con|prn|aux|nul|clock\$|conin\$|conout\$|(?:com|lpt)[1-9¹²³]) *(?=\.|$)/i, "$1_media") || "media_download";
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
      ? "Check the title and duration before downloading."
      : "Leave both times blank to keep the whole track.";
    elements.btnMediaLookup.textContent = urlMode ? "Check link" : "Search YouTube";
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
      btnDrop.textContent = "Download";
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

  async function lookupMediaQuery() {
    setMediaError("");
    const raw = elements.mediaQueryInput.value.trim();
    if (!raw) {
      setMediaError("Enter a YouTube search query or paste a media URL.");
      return;
    }

    clearSelectedMedia();
    renderSearchResults([]);
    const urlMode = isUrlInput(raw);
    elements.mediaQueryInput.readOnly = true;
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
      elements.mediaQueryInput.readOnly = false;
      elements.btnMediaLookup.disabled = false;
      updateMediaInputMode();
    }
  }

  async function handleMediaLookup(event) {
    event.preventDefault();
    await lookupMediaQuery();
  }

  function offerStop(kind, jobId) {
    const button = document.getElementById(`cancel-${kind}`);
    const label = button.textContent;
    button.disabled = false;
    button.classList.remove("hidden");
    button.onclick = async () => {
      button.disabled = true;
      button.textContent = "Stopping…";
      try {
        const resp = await fetch(`/api/${kind}/cancel/${encodeURIComponent(jobId)}`, { method: "POST" });
        if (!resp.ok && resp.status !== 409) throw new Error();
      } catch {
        if (button.dataset.job !== jobId) return;
        button.disabled = false;
        button.textContent = label;
        showToast("Stop request failed. Check the connection and try again.", "err");
      }
    };
    button.dataset.job = jobId;
    button.dataset.label = label;
  }

  function hideStop(kind) {
    const button = document.getElementById(`cancel-${kind}`);
    button.classList.add("hidden");
    button.onclick = null;
    button.textContent = button.dataset.label || button.textContent;
    delete button.dataset.job;
  }

  function closeActiveStream() {
    hideStop("media");
    if (activeEventSource) {
      activeEventSource.close();
      activeEventSource = null;
    }
  }

  function updateProgressUi(evt, preset) {
    const pct = Math.max(0, Math.min(100, Number(evt.percent || 0)));
    elements.mediaProgressStatus.textContent = evt.filename ? "File saved" : evt.status || "Working...";
    elements.mediaProgressPercent.textContent = `${Math.round(pct)}%`;
    elements.mediaProgressSpeed.textContent = evt.speed || "";
    elements.mediaProgressFill.style.width = `${pct}%`;
    elements.mediaProgressTrack.setAttribute("aria-valuenow", String(Math.round(pct)));

    const isComplete = evt.status === "Ready in EasyWorship!";
    const isError = evt.status === "Error" || Boolean(evt.error);

    elements.mediaProgressCard.classList.toggle("is-complete", isComplete);
    elements.mediaProgressCard.classList.toggle("is-error", isError);

    if (isComplete) {
      const targetDir = evt.destination || (latestHealth
        ? preset === "mp3"
          ? latestHealth.active_audio_dir
          : latestHealth.active_videos_dir
        : preset === "mp3"
        ? "EW7 Audio folder"
        : "EW7 Videos folder");
      elements.mediaProgressResult.textContent = `Saved "${evt.filename}" to ${targetDir}`;
      elements.mediaProgressResult.className = "progress-result ok";
      elements.btnMediaDrop.disabled = false;
      showToast(`File saved: ${evt.filename}`, "ok");
    } else if (evt.status === "Cancelled") {
      elements.btnMediaDrop.disabled = false;
      elements.mediaProgressSpeed.textContent = "";
      elements.mediaProgressStatus.textContent = "Download cancelled";
    } else if (isError) {
      elements.mediaProgressResult.textContent = evt.error || "Download failed.";
      elements.mediaProgressResult.className = "progress-result err";
      elements.btnMediaDrop.disabled = false;
      showToast("Media drop failed.", "err");
    }
  }

  async function startMediaDownload(targetItem) {
    if (elements.btnMediaDrop.disabled) {
      showToast("A media download is already in progress.", "err");
      return;
    }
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
      offerStop("media", body.job_id);

      source.onmessage = (messageEvent) => {
        try {
          const evt = JSON.parse(messageEvent.data);
          updateProgressUi(evt, preset);
          if (evt.status === "Ready in EasyWorship!" || evt.status === "Error" || evt.status === "Cancelled") {
            closeActiveStream();
          }
        } catch (_parseErr) {
          // Ignore malformed event chunk.
        }
      };

      source.onerror = () => {
        if (source !== activeEventSource) return;
        if (source.readyState === EventSource.CONNECTING) {
          elements.mediaProgressStatus.textContent = "Reconnecting to download…";
          return;
        }
        if (activeEventSource) {
          closeActiveStream();
          if (
            !elements.mediaProgressCard.classList.contains("is-complete") &&
            !elements.mediaProgressCard.classList.contains("is-error")
          ) {
            updateProgressUi(
              { status: "Error", percent: 0, error: "Progress disconnected. Check the folder before retrying." },
              preset
            );
          }
        }
      };
    } catch (_err) {
      elements.mediaProgressCard.classList.add("hidden");
      setMediaError("Could not reach Sidekick. Check the connection and retry.");
      elements.btnMediaDrop.disabled = false;
    }
  }

  // --- Tab 3: WhatsApp Setlist Prep ---

  function closeSetlistStream() {
    hideStop("setlist");
    if (activeSetlistSource) {
      activeSetlistSource.close();
      activeSetlistSource = null;
    }
  }

  function setSetlistError(message) {
    if (!message) {
      elements.setlistError.classList.add("hidden");
      elements.setlistError.textContent = "";
      return;
    }
    elements.setlistError.textContent = message;
    elements.setlistError.className = "form-feedback error";
  }

  function updateSetlistSummary() {
    const total = setlistItems.length;
    const checked = setlistItems.filter((i) => i.checked).length;
    const songs = setlistItems.filter((i) => i.kind === "song").length;
    const media = setlistItems.filter((i) => i.kind === "media").length;
    elements.setlistSummary.textContent = `${checked} of ${total} selected \u2022 ${songs} song${
      songs === 1 ? "" : "s"
    }, ${media} media link${media === 1 ? "" : "s"}`;
    elements.btnSetlistRun.disabled = setlistRunning || checked === 0;
  }

  function getSetlistStatusBadge(res) {
    if (!res) return null;
    if (res.status === "cancelled") return { cls: "badge-pending", label: "Skipped" };
    if (res.status === "pending") return { cls: "badge-pending", label: "Queued" };
    if (res.status === "running") return { cls: "badge-pending", label: "Running..." };
    if (res.status === "done") return { cls: "badge-ok", label: "Ready" };
    if (res.status === "needs_review") return { cls: "badge-dev", label: "Needs Review" };
    return { cls: "badge-err", label: "Failed" };
  }

  function renderSetlistChecklist() {
    for (const control of [elements.btnSetlistClear, elements.btnSetlistParse, elements.btnSetlistSelectAll,
      elements.btnSetlistDeselectAll, elements.btnSetlistAddRow, vaultOnly, elements.setlistRaw,
      document.getElementById("use-example")]) {
      control.disabled = setlistRunning;
    }
    elements.setlistChecklistRows.innerHTML = "";

    if (!setlistItems.length) {
      elements.setlistChecklistCard.classList.add("hidden");
      return;
    }

    elements.setlistChecklistCard.classList.remove("hidden");

    setlistItems.forEach((item, index) => {
      const res = setlistResultMap[item.id];
      const row = document.createElement("div");
      row.className = "setlist-row";
      if (!item.checked) row.classList.add("is-unchecked");
      if (res && res.status) row.classList.add(`status-${res.status}`);

      const main = document.createElement("div");
      main.className = "setlist-row-main";

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.className = "setlist-check";
      checkbox.checked = Boolean(item.checked);
      checkbox.disabled = setlistRunning;
      checkbox.setAttribute("aria-label", `Select item ${index + 1}`);
      checkbox.addEventListener("change", () => {
        item.checked = checkbox.checked;
        row.classList.toggle("is-unchecked", !item.checked);
        updateSetlistSummary();
      });

      const modeSelect = document.createElement("select");
      modeSelect.setAttribute("aria-label", `Type for item ${index + 1}`);
      modeSelect.className = "input";
      modeSelect.disabled = setlistRunning;
      [
        { value: "song", label: "Song (Lyrics)" },
        { value: "720p", label: "Video 720p (MP4)" },
        { value: "1080p", label: "Video 1080p (MP4)" },
        { value: "mp3", label: "Audio Only (MP3)" },
      ].forEach((opt) => {
        const option = document.createElement("option");
        option.value = opt.value;
        option.textContent = opt.label;
        modeSelect.appendChild(option);
      });
      modeSelect.value = item.kind === "song" ? "song" : item.preset || "720p";
      modeSelect.addEventListener("change", () => {
        if (modeSelect.value === "song") {
          item.kind = "song";
        } else {
          item.kind = "media";
          item.preset = modeSelect.value;
        }
        renderSetlistChecklist();
      });

      const titleInput = document.createElement("input");
      titleInput.type = "text";
      titleInput.setAttribute("aria-label", `Title for item ${index + 1}`);
      titleInput.className = "input";
      titleInput.value = item.title || "";
      titleInput.disabled = setlistRunning;
      titleInput.placeholder =
        item.kind === "song" ? "Song title or chorus line..." : "Optional title override...";
      titleInput.addEventListener("input", () => {
        item.title = titleInput.value;
        item.in_vault = false;
      });

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.setAttribute("aria-label", `Remove item ${index + 1}`);
      removeBtn.className = "btn btn-ghost btn-sm";
      removeBtn.textContent = "\u00D7";
      removeBtn.title = "Remove item";
      removeBtn.disabled = setlistRunning;
      removeBtn.addEventListener("click", () => {
        setlistItems.splice(index, 1);
        delete setlistResultMap[item.id];
        renderSetlistChecklist();
      });

      main.appendChild(checkbox);
      main.appendChild(modeSelect);
      main.appendChild(titleInput);
      main.appendChild(removeBtn);
      row.appendChild(main);

      if (item.kind === "media") {
        const mediaOpts = document.createElement("div");
        mediaOpts.className = "setlist-row-media-opts";

        const urlInput = document.createElement("input");
        urlInput.type = "text";
        urlInput.setAttribute("aria-label", `Media link for item ${index + 1}`);
        urlInput.className = "input";
        urlInput.value = item.url || "";
        urlInput.disabled = setlistRunning;
        urlInput.placeholder = "Paste a video or audio link…";
        urlInput.addEventListener("input", () => {
          item.url = urlInput.value.trim();
        });

        const startInput = document.createElement("input");
        startInput.type = "text";
        startInput.setAttribute("aria-label", `Start time for item ${index + 1}`);
        startInput.className = "input";
        startInput.value = item.start_time || "";
        startInput.disabled = setlistRunning;
        startInput.placeholder = "Start MM:SS";
        startInput.addEventListener("input", () => {
          item.start_time = startInput.value.trim() || null;
        });

        const endInput = document.createElement("input");
        endInput.type = "text";
        endInput.setAttribute("aria-label", `End time for item ${index + 1}`);
        endInput.className = "input";
        endInput.value = item.end_time || "";
        endInput.disabled = setlistRunning;
        endInput.placeholder = "End MM:SS";
        endInput.addEventListener("input", () => {
          item.end_time = endInput.value.trim() || null;
        });

        const loudLabel = document.createElement("label");
        loudLabel.className = "hygiene-toggle";
        const loudCheck = document.createElement("input");
        loudCheck.type = "checkbox";
        loudCheck.checked = item.loudnorm !== false;
        loudCheck.disabled = setlistRunning;
        loudCheck.addEventListener("change", () => {
          item.loudnorm = loudCheck.checked;
        });
        const loudText = document.createElement("span");
        loudText.textContent = "Level Audio";
        loudLabel.appendChild(loudCheck);
        loudLabel.appendChild(loudText);

        mediaOpts.appendChild(urlInput);
        mediaOpts.appendChild(startInput);
        mediaOpts.appendChild(endInput);
        mediaOpts.appendChild(loudLabel);
        row.appendChild(mediaOpts);
      }

      const footer = document.createElement("div");
      footer.className = "setlist-row-footer";

      const badgesWrap = document.createElement("div");
      badgesWrap.className = "setlist-row-badges";

      if (item.kind === "song") {
        const vaultTag = document.createElement("span");
        vaultTag.className = `source-tag ${item.in_vault ? "source-vault" : "source-lrclib"}`;
        vaultTag.textContent = item.in_vault ? "In vault" : vaultOnly.checked ? "Check vault" : "Online lookup";
        badgesWrap.appendChild(vaultTag);
      } else {
        const folderTag = document.createElement("span");
        folderTag.className = "source-tag source-web";
        folderTag.textContent = item.preset === "mp3" ? "Audio folder" : "Video folder";
        badgesWrap.appendChild(folderTag);
      }

      const statusBadge = getSetlistStatusBadge(res);
      if (statusBadge) {
        const sb = document.createElement("span");
        sb.className = `badge ${statusBadge.cls}`;
        sb.innerHTML = `<span class="dot"></span>${statusBadge.label}`;
        badgesWrap.appendChild(sb);
      }

      if (res && res.message) {
        const msgSpan = document.createElement("span");
        msgSpan.className = "setlist-row-msg";
        msgSpan.textContent = res.message;
        badgesWrap.appendChild(msgSpan);
      }

      const actionsWrap = document.createElement("div");
      actionsWrap.className = "setlist-row-actions";

      if (res && item.kind === "song" && res.status === "done" && res.song) {
        const btnOpen = document.createElement("button");
        btnOpen.type = "button";
        btnOpen.className = "btn btn-secondary btn-sm";
        btnOpen.textContent = "Open in Lyrics Editor";
        btnOpen.addEventListener("click", () => {
          switchTab("lyrics");
          loadLyricIntoEditor(res.song);
        });

        const btnCopy = document.createElement("button");
        btnCopy.type = "button";
        btnCopy.className = "btn btn-primary btn-sm";
        btnCopy.textContent = "Copy for EasyWorship";
        btnCopy.addEventListener("click", async () => {
          const ok = await copyTextToClipboard(res.formatted_text || res.song.raw_lyrics || "");
          if (ok) {
            showToast("Copied! Paste into EasyWorship with Ctrl+V", "ok");
          } else {
            showToast("Clipboard blocked by browser.", "err");
          }
        });

        actionsWrap.appendChild(btnOpen);
        actionsWrap.appendChild(btnCopy);
      } else if (res && item.kind === "song" && res.status === "needs_review") {
        const btnBridge = document.createElement("button");
        btnBridge.type = "button";
        btnBridge.className = "btn btn-warning btn-sm";
        btnBridge.textContent = "Find a lyric video";
        btnBridge.addEventListener("click", () => {
          const q = (item.title || "").trim();
          if (!q) return;
          switchTab("media");
          elements.mediaQueryInput.value = `${q} lyric video`;
          updateMediaInputMode();
          lookupMediaQuery();
        });
        actionsWrap.appendChild(btnBridge);
      }

      footer.appendChild(badgesWrap);
      footer.appendChild(actionsWrap);
      row.appendChild(footer);
      for (const field of row.querySelectorAll("input,select,button")) {
        if (!field.hasAttribute("aria-label")) field.setAttribute("aria-label",
          (field.placeholder || field.title || (field === modeSelect ? "Format" : field.textContent) || "Level audio") + " · " + (index+1));
      }
      row.addEventListener("input", event => {
        if (event.target === checkbox) return;
        delete setlistResultMap[item.id];
        footer.hidden = true;
        row.classList.remove("status-done", "status-error", "status-needs_review");
      });
      elements.setlistChecklistRows.appendChild(row);
    });

    updateSetlistSummary();
  }

  async function handleParseSetlist() {
    setSetlistError("");
    const rawText = elements.setlistRaw.value.trim();
    if (!rawText) {
      setSetlistError("Paste a WhatsApp setlist message before parsing.");
      return;
    }

    elements.btnSetlistParse.disabled = true;
    elements.btnSetlistParse.textContent = "Parsing...";
    try {
      const resp = await fetch("/api/setlist/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_text: rawText }),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSetlistError(body.detail || "Could not parse setlist.");
        return;
      }

      setlistItems = body.items || [];
      setlistResultMap = {};
      elements.setlistBatchProgress.classList.add("hidden");
      if (!setlistItems.length) {
        renderSetlistChecklist();
        setSetlistError("No song titles or media URLs were found in that message.");
        return;
      }
      renderSetlistChecklist();
    } catch (_err) {
      setSetlistError("Could not reach Sidekick. Check the connection and retry.");
    } finally {
      elements.btnSetlistParse.disabled = false;
      elements.btnSetlistParse.textContent = "Review setlist";
    }
  }

  function handleClearSetlist() {
    closeSetlistStream();
    setlistRunning = false;
    elements.setlistRaw.value = "";
    setlistItems = [];
    setlistResultMap = {};
    setSetlistError("");
    elements.setlistBatchProgress.classList.add("hidden");
    renderSetlistChecklist();
  }

  function handleAddSetlistRow() {
    const id = `custom-${customRowCounter++}`;
    setlistItems.push({
      id,
      kind: "song",
      title: "",
      url: null,
      checked: true,
      preset: elements.mediaPreset.value || "720p",
      loudnorm: elements.mediaLoudnorm.checked,
      start_time: null,
      end_time: null,
      in_vault: false,
    });
    renderSetlistChecklist();
  }

  function updateBatchProgressUi(evt) {
    const total = Math.max(1, Number(evt.total || 1));
    const completed = Number(evt.completed || 0);
    const pct = Math.round((completed / total) * 100);

    elements.setlistBatchProgress.classList.remove("hidden");
    elements.setlistBatchCounts.textContent = `${completed} / ${total}`;
    elements.setlistProgressFill.style.width = `${pct}%`;
    elements.setlistBatchStatus.textContent = evt.done
      ? `Prep batch complete (${completed}/${total})`
      : `Processing item ${Math.min(completed + 1, total)} of ${total}...`;

    (evt.items || []).forEach((itemRes) => {
      setlistResultMap[itemRes.id] = itemRes;
      if (itemRes.kind === "song" && itemRes.status === "done") {
        const match = setlistItems.find((row) => row.id === itemRes.id);
        if (match) match.in_vault = true;
      }
    });

    if (evt.done) {
      setlistRunning = false;
      closeSetlistStream();
      refreshVaultCount();
      if (evt.status === "cancelled") {
        elements.setlistBatchStatus.textContent = `Stopped after ${completed} of ${total} items`;
      } else {
        showToast("Setlist prep batch finished.", "ok");
      }
    }
    renderSetlistChecklist();
  }

  async function handleRunSetlistBatch() {
    setSetlistError("");
    const confirmed = setlistItems.filter((item) => item.checked);
    if (!confirmed.length) {
      setSetlistError("Select at least one checklist item to run.");
      return;
    }

    if (vaultOnly.checked && confirmed.some(item => item.kind === "media")) {
      setSetlistError("Uncheck media links or turn off Vault only to download them.");
      elements.setlistError.scrollIntoView({block:"nearest"});
      return;
    }
    closeSetlistStream();
    setlistRunning = true;
    setlistResultMap = {};
    renderSetlistChecklist();

    try {
      const resp = await fetch("/api/setlist/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items: setlistItems, vault_only: vaultOnly.checked }),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setlistRunning = false;
        setSetlistError(body.detail || "Could not start setlist batch.");
        renderSetlistChecklist();
        return;
      }

      elements.setlistBatchProgress.classList.remove("hidden");
      elements.setlistBatchStatus.textContent = `Starting prep batch (${body.total} items)...`;
      elements.setlistBatchCounts.textContent = `0 / ${body.total}`;
      elements.setlistProgressFill.style.width = "0%";

      const source = new EventSource(`/api/setlist/progress/${encodeURIComponent(body.job_id)}`);
      activeSetlistSource = source;
      offerStop("setlist", body.job_id);

      source.onmessage = (messageEvent) => {
        try {
          const evt = JSON.parse(messageEvent.data);
          updateBatchProgressUi(evt);
        } catch (_err) {
          // Ignore malformed chunk.
        }
      };

      source.onerror = () => {
        if (source !== activeSetlistSource) return;
        if (source.readyState === EventSource.CONNECTING) {
          elements.setlistBatchStatus.textContent = "Reconnecting to setlist…";
          return;
        }
        if (activeSetlistSource) {
          setSetlistError("Progress disconnected. Check outputs before running again.");
          closeSetlistStream();
          setlistRunning = false;
          elements.setlistBatchStatus.textContent = "Disconnected from batch progress stream.";
          renderSetlistChecklist();
        }
      };
    } catch (_err) {
      setlistRunning = false;
      setSetlistError("Could not reach Sidekick. Check the connection and retry.");
      renderSetlistChecklist();
    }
  }

  // --- Tab 4: IPHC Order-of-Service Slide Generator ---

  function setSlidesBanner(el, message, type) {
    if (!message) {
      el.classList.add("hidden");
      el.textContent = "";
      return;
    }
    el.textContent = message;
    el.className = `form-feedback ${type}`;
  }

  function populateSlideConfigForm(cfg) {
    elements.slideCfgMaxChars.value = String(cfg.max_chars_text);
    elements.slideCfgLight.value = cfg.light_color || "#FAF7F2";
    elements.slideCfgMuted.value = cfg.muted_color || "#A8A29E";
    elements.slideCfgAccent.value = cfg.accent_color_override || "";
    elements.slideCfgTitleMin.value = String(cfg.title_font_min);
    elements.slideCfgTitleMax.value = String(cfg.title_font_max);
    elements.slideCfgPointMin.value = String(cfg.point_font_min);
    elements.slideCfgPointMax.value = String(cfg.point_font_max);
    elements.slideCfgVerseMin.value = String(cfg.verse_font_min);
    elements.slideCfgVerseMax.value = String(cfg.verse_font_max);
    elements.slideCfgConfMin.value = String(cfg.confession_font_min);
    elements.slideCfgConfMax.value = String(cfg.confession_font_max);
    elements.slideCfgSplitDecks.checked = Boolean(cfg.split_decks);
  }

  async function loadSlidesWorkspaceData() {
    try {
      const [cfgResp, corrResp, tplResp] = await Promise.all([
        fetch("/api/slides/config", { cache: "no-store" }),
        fetch("/api/slides/corrections", { cache: "no-store" }),
        fetch("/api/slides/templates", { cache: "no-store" }),
      ]);

      if (cfgResp.ok) {
        populateSlideConfigForm(await cfgResp.json());
      }
      if (corrResp.ok) {
        const corr = await corrResp.json();
        elements.slidesCorrectionsText.value = corr.raw_text || "";
        elements.slidesCorrectionsCount.textContent = `${corr.rules.length} active rule${
          corr.rules.length === 1 ? "" : "s"
        }`;
      }
      if (tplResp.ok) {
        renderTemplatesSelect(await tplResp.json());
      }

    } catch (_err) {
      // Non-fatal if loaded lazily later.
    }
  }

  function renderTemplatesSelect(tplData) {
    elements.slidesTemplateSelect.innerHTML = "";
    const templates = tplData.templates || [];
    if (!templates.length) {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = "No .pptx templates found";
      elements.slidesTemplateSelect.appendChild(opt);
      return;
    }

    templates.forEach((tpl) => {
      const opt = document.createElement("option");
      opt.value = tpl.path;
      const title = tpl.source === "default" ? "Original IPHC design" : tpl.name.replace(/\.pptx$/i, "");
      opt.textContent = tpl.valid ? title : `${title} (unavailable)`;
      elements.slidesTemplateSelect.appendChild(opt);
    });

    if (tplData.selected_template) {
      const hasMatch = templates.some((t) => t.path === tplData.selected_template);
      if (hasMatch) {
        elements.slidesTemplateSelect.value = tplData.selected_template;
      }
    }
  }

  function invalidateSlides() {
    slideVersion++;
    currentSlidesData = [];
    elements.btnSlidesGenerate.disabled = true;
    elements.slidesPreviewCard.classList.add("hidden");
    elements.slidesOutputBox.classList.add("hidden");
  }

  function renderSlidePreview(preview) {
    elements.btnSlidesGenerate.disabled = !preview.template_ok || !preview.slides.length;
    currentSlidesData = (preview.slides || []).map((s) => ({
      ...s,
      details: Array.isArray(s.details) ? [...s.details] : [],
    }));
    elements.slidesPreviewCard.classList.remove("hidden");
    elements.slidesPreviewSummary.textContent = `${currentSlidesData.length} total slides \u2022 ${preview.prayer_slide_count} prayer deck, ${preview.confession_slide_count} confessions deck`;

    // Warnings panel
    const warnings = preview.warnings || [];
    elements.slidesWarningsBox.innerHTML = "";
    elements.slidesWarningsBox.classList.remove("hidden", "has-warnings", "all-clear");
    if (warnings.length) {
      elements.slidesWarningsBox.classList.add("has-warnings");
      const heading = document.createElement("strong");
      heading.textContent = `${warnings.length} Pre-Build Warning${warnings.length === 1 ? "" : "s"}`;
      const ul = document.createElement("ul");
      ul.className = "slides-warnings-list";
      warnings.forEach((w) => {
        const li = document.createElement("li");
        li.textContent = w;
        ul.appendChild(li);
      });
      elements.slidesWarningsBox.appendChild(heading);
      elements.slidesWarningsBox.appendChild(ul);
    } else {
      elements.slidesWarningsBox.classList.add("all-clear");
      elements.slidesWarningsBox.textContent = "Slides checked. Ready to build your PowerPoint.";
    }

    // Editable Slide-by-Slide Preview Cards
    elements.slidesPreviewGrid.innerHTML = "";
    const typeLabels = {
      title: "Title Slide",
      heading_points: "Section Heading",
      point: "Prayer Point",
      heading_confessions: "Section Heading",
      confession: "Confession Slide",
    };

    currentSlidesData.forEach((slide, idx) => {
      const card = document.createElement("article");
      card.className = "deck-slide-card";

      const head = document.createElement("div");
      head.className = "deck-slide-head";

      const numSpan = document.createElement("span");
      numSpan.className = "slide-card-num";
      numSpan.textContent =
        slide.type === "point" && slide.n
          ? `Slide ${idx + 1} \u2022 Prayer Point ${slide.n}`
          : `Slide ${idx + 1}`;

      const badge = document.createElement("span");
      badge.className = "source-tag source-lrclib";
      badge.textContent = typeLabels[slide.type] || slide.type;

      head.appendChild(numSpan);
      head.appendChild(badge);
      card.appendChild(head);

      if (slide.type === "heading_points" || slide.type === "heading_confessions") {
        const box = document.createElement("div");
        box.className = "deck-slide-heading-preview";
        box.textContent =
          slide.type === "heading_points"
            ? "PRAYER POINTS FOR THE WEEK"
            : "CONFESSIONS FOR THE WEEK";
        card.appendChild(box);
      } else if (slide.type === "title") {
        const titleField = document.createElement("label");
        titleField.className = "field";
        titleField.innerHTML = "<span>Sermon / Service Title</span>";
        const titleInput = document.createElement("input");
        titleInput.type = "text";
        titleInput.className = "input";
        titleInput.id = `preview-slide-title-${idx}`;
        titleInput.name = `preview_slide_title_${idx}`;
        titleInput.value = slide.title || "";
        titleInput.addEventListener("input", () => {
          slide.title = titleInput.value;
        });
        titleField.appendChild(titleInput);

        const dateField = document.createElement("label");
        dateField.className = "field";
        dateField.innerHTML = "<span>Date</span>";
        const dateInput = document.createElement("input");
        dateInput.type = "text";
        dateInput.className = "input";
        dateInput.id = `preview-slide-date-${idx}`;
        dateInput.name = `preview_slide_date_${idx}`;
        dateInput.value = slide.date || "";
        dateInput.addEventListener("input", () => {
          slide.date = dateInput.value;
        });
        dateField.appendChild(dateInput);

        const detField = document.createElement("label");
        detField.className = "field";
        detField.innerHTML = "<span>Details (one per line)</span>";
        const detArea = document.createElement("textarea");
        detArea.className = "input";
        detArea.rows = 3;
        detArea.id = `preview-slide-details-${idx}`;
        detArea.name = `preview_slide_details_${idx}`;
        detArea.value = (slide.details || []).join("\n");
        detArea.addEventListener("input", () => {
          slide.details = detArea.value
            .split(/\r?\n/)
            .map((l) => l.trim())
            .filter(Boolean);
        });
        detField.appendChild(detArea);

        card.appendChild(titleField);
        card.appendChild(dateField);
        card.appendChild(detField);
      } else if (slide.type === "point") {
        const bodyField = document.createElement("label");
        bodyField.className = "field";
        bodyField.innerHTML = "<span>Prayer Point</span>";
        const bodyArea = document.createElement("textarea");
        bodyArea.className = "input";
        bodyArea.rows = 3;
        bodyArea.id = `preview-slide-body-${idx}`;
        bodyArea.name = `preview_slide_body_${idx}`;
        bodyArea.value = slide.body || "";
        bodyArea.addEventListener("input", () => {
          slide.body = bodyArea.value;
        });
        bodyField.appendChild(bodyArea);

        const refField = document.createElement("label");
        refField.className = "field";
        refField.innerHTML = "<span>Scripture Reference</span>";
        const refInput = document.createElement("input");
        refInput.type = "text";
        refInput.className = "input";
        refInput.id = `preview-slide-ref-${idx}`;
        refInput.name = `preview_slide_ref_${idx}`;
        refInput.value = slide.ref || "";
        refInput.addEventListener("input", () => {
          slide.ref = refInput.value;
          slide.verse = "";
          verseArea.value = "";
        });
        refField.appendChild(refInput);

        const verseField = document.createElement("label");
        verseField.className = "field";
        verseField.innerHTML = "<span>KJV Verse Text</span>";
        const verseArea = document.createElement("textarea");
        verseArea.className = "input";
        verseArea.rows = 3;
        verseArea.id = `preview-slide-verse-${idx}`;
        verseArea.name = `preview_slide_verse_${idx}`;
        verseArea.value = slide.verse || "";
        verseArea.addEventListener("input", () => {
          slide.verse = verseArea.value;
        });
        verseField.appendChild(verseArea);

        card.appendChild(bodyField);
        card.appendChild(refField);
        card.appendChild(verseField);
      } else {
        const confField = document.createElement("label");
        confField.className = "field";
        confField.innerHTML = "<span>Confession Text</span>";
        const confArea = document.createElement("textarea");
        confArea.className = "input";
        confArea.rows = 4;
        confArea.id = `preview-slide-conf-${idx}`;
        confArea.name = `preview_slide_conf_${idx}`;
        confArea.value = slide.body || "";
        confArea.addEventListener("input", () => {
          slide.body = confArea.value;
        });
        confField.appendChild(confArea);
        card.appendChild(confField);
      }

      elements.slidesPreviewGrid.appendChild(card);
    });
  }

  async function handlePreviewSlides({ fromEditedSlides = false } = {}) {
    setSlidesBanner(elements.slidesFeedback, "", "");
    elements.slidesOutputBox.classList.add("hidden");

    const payload = {
      template_path: elements.slidesTemplateSelect.value || null,
    };
    if (fromEditedSlides && currentSlidesData.length) {
      payload.slides = currentSlidesData;
      payload.raw_text = elements.slidesRawText.value;
    } else {
      const raw = elements.slidesRawText.value.trim();
      if (!raw) {
        setSlidesBanner(
          elements.slidesFeedback,
          "Upload a bulletin PDF or paste order-of-service text before previewing.",
          "error"
        );
        return;
      }
      payload.raw_text = raw;
    }

    const version = ++slideVersion;
    elements.btnSlidesGenerate.disabled = true;
    elements.btnSlidesPreview.disabled = true;
    try {
      const resp = await fetch("/api/slides/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, body.detail || "Preview failed.", "error");
        return;
      }
      if (version !== slideVersion) return;
      renderSlidePreview(body);
    } catch (_err) {
      setSlidesBanner(elements.slidesFeedback, "Could not reach Sidekick. Check the connection and retry.", "error");
    } finally {
      elements.btnSlidesPreview.disabled = false;
    }
  }

  async function handleGenerateSlides() {
    setSlidesBanner(elements.slidesFeedback, "", "");
    elements.slidesOutputBox.classList.add("hidden");

    const version = slideVersion;
    const deckName = elements.slidesDeckName.value.trim() || "IPHC_Sunday_Service";
    const payload = {
      deck_name: deckName,
      template_path: elements.slidesTemplateSelect.value || null,
      split_decks: elements.slideCfgSplitDecks.checked,
    };

    if (currentSlidesData.length) {
      payload.slides = currentSlidesData;
      payload.raw_text = elements.slidesRawText.value;
    } else if (elements.slidesRawText.value.trim()) {
      payload.raw_text = elements.slidesRawText.value;
    } else {
      setSlidesBanner(
        elements.slidesFeedback,
        "Upload a bulletin PDF or paste order-of-service text first.",
        "error"
      );
      return;
    }

    elements.btnSlidesGenerate.disabled = true;
    elements.btnSlidesGenerate.textContent = "Building PowerPoint…";
    try {
      const resp = await fetch("/api/slides/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, body.detail || "Failed to generate .pptx.", "error");
        return;
      }

      if (version !== slideVersion) {
        showToast("Previous preview exported. Check the output folder.");
        return;
      }
      elements.slidesOutputBox.innerHTML = "";
      const title = document.createElement("strong");
      title.textContent = `Generated ${body.files.length} PowerPoint deck${
        body.files.length === 1 ? "" : "s"
      }`;
      elements.slidesOutputBox.appendChild(title);

      body.files.forEach((f) => {
        const line = document.createElement("div");
        line.textContent = `${f.slide_count} slides · ${f.path}`;
        elements.slidesOutputBox.appendChild(line);
      });
      elements.slidesOutputBox.classList.remove("hidden");
      showToast(`Generated ${body.files.map((f) => f.filename).join(", ")}`, "ok");
    } catch (_err) {
      setSlidesBanner(elements.slidesFeedback, "Could not reach Sidekick. Check the connection and retry.", "error");
    } finally {
      if (version === slideVersion) elements.btnSlidesGenerate.disabled = false;
      elements.btnSlidesGenerate.textContent = "Build PowerPoint";
    }
  }

  async function handlePdfUpload() {
    const file = elements.slidesPdfFile.files && elements.slidesPdfFile.files[0];
    if (!file) return;
    setSlidesBanner(elements.slidesFeedback, "", "");

    const formData = new FormData();
    formData.append("file", file);

    const version = ++slideVersion;
    elements.btnSlidesUploadPdf.disabled = true;
    elements.btnSlidesUploadPdf.textContent = "Parsing PDF...";
    try {
      const resp = await fetch("/api/slides/parse-pdf", {
        method: "POST",
        body: formData,
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, body.detail || "Could not parse PDF.", "error");
        return;
      }
      if (version !== slideVersion) return;
      const stem = file.name.replace(/\.pdf$/i, "");
      if (stem) {
        elements.slidesDeckName.value = stem;
      }
      elements.slidesRawText.value = body.raw_text || "";
      renderSlidePreview(body);
      showToast(`Loaded ${file.name}`, "ok");
    } catch (_err) {
      setSlidesBanner(elements.slidesFeedback, "Network error uploading PDF.", "error");
    } finally {
      elements.slidesPdfFile.value = "";
      elements.btnSlidesUploadPdf.disabled = false;
      elements.btnSlidesUploadPdf.textContent = "Upload Bulletin PDF";
    }
  }

  async function handleTemplateUpload() {
    const file = elements.slidesTemplateFile.files && elements.slidesTemplateFile.files[0];
    if (!file) return;
    setSlidesBanner(elements.slidesFeedback, "", "");

    const formData = new FormData();
    formData.append("file", file);

    elements.btnSlidesUploadTemplate.disabled = true;
    try {
      const resp = await fetch("/api/slides/templates/upload", {
        method: "POST",
        body: formData,
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, body.detail || "Invalid .pptx template.", "error");
        return;
      }
      renderTemplatesSelect(await (await fetch("/api/slides/templates")).json());
      invalidateSlides();
      elements.slidesTemplateSelect.value = body.path;
      showToast(`Uploaded template: ${body.name}`, "ok");
    } catch (_err) {
      setSlidesBanner(elements.slidesFeedback, "Error uploading template.", "error");
    } finally {
      elements.slidesTemplateFile.value = "";
      elements.btnSlidesUploadTemplate.disabled = false;
    }
  }

  async function handleSaveSlideConfig(event) {
    event.preventDefault();
    setSlidesBanner(elements.slideConfigFeedback, "", "");

    const payload = {
      max_chars_text: Number(elements.slideCfgMaxChars.value),
      light_color: elements.slideCfgLight.value,
      muted_color: elements.slideCfgMuted.value,
      accent_color_override: elements.slideCfgAccent.value.trim() || null,
      title_font_min: Number(elements.slideCfgTitleMin.value),
      title_font_max: Number(elements.slideCfgTitleMax.value),
      point_font_min: Number(elements.slideCfgPointMin.value),
      point_font_max: Number(elements.slideCfgPointMax.value),
      verse_font_min: Number(elements.slideCfgVerseMin.value),
      verse_font_max: Number(elements.slideCfgVerseMax.value),
      confession_font_min: Number(elements.slideCfgConfMin.value),
      confession_font_max: Number(elements.slideCfgConfMax.value),
      selected_template: elements.slidesTemplateSelect.value || "",
      split_decks: elements.slideCfgSplitDecks.checked,
    };

    elements.btnSaveSlideConfig.disabled = true;
    try {
      const resp = await fetch("/api/slides/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        const msg = Array.isArray(body.detail)
          ? body.detail.map((entry) => entry.msg).join("; ")
          : body.detail || "Could not save slide config.";
        setSlidesBanner(elements.slideConfigFeedback, msg, "error");
        return;
      }
      invalidateSlides();
      populateSlideConfigForm(body);
      setSlidesBanner(elements.slideConfigFeedback, "Slide settings saved.", "success");
      showToast("Slide config saved.", "ok");
    } catch (_err) {
      setSlidesBanner(elements.slideConfigFeedback, "Could not save slide settings.", "error");
    } finally {
      elements.btnSaveSlideConfig.disabled = false;
    }
  }

  async function handleSaveCorrections() {
    setSlidesBanner(elements.slidesCorrectionsFeedback, "", "");
    elements.btnSaveCorrections.disabled = true;
    try {
      const resp = await fetch("/api/slides/corrections", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_text: elements.slidesCorrectionsText.value }),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSlidesBanner(elements.slidesCorrectionsFeedback, body.detail || "Could not save corrections.", "error");
        return;
      }
      elements.slidesCorrectionsCount.textContent = `${body.rules.length} active rule${
        body.rules.length === 1 ? "" : "s"
      }`;
      setSlidesBanner(
        elements.slidesCorrectionsFeedback,
        `Saved ${body.rules.length} rule${body.rules.length === 1 ? "" : "s"}.`,
        "success"
      );
      invalidateSlides();
      showToast("Corrections saved.", "ok");
    } catch (_err) {
      setSlidesBanner(elements.slidesCorrectionsFeedback, "Error saving corrections.", "error");
    } finally {
      elements.btnSaveCorrections.disabled = false;
    }
  }

  function clearSlidesWorkspace() {
    invalidateSlides();
    elements.slidesRawText.value = "";
    currentSlidesData = [];
    elements.slidesPreviewCard.classList.add("hidden");
    elements.slidesOutputBox.classList.add("hidden");
    setSlidesBanner(elements.slidesFeedback, "", "");
  }

  // --- Event Binding & Init ---

  const verticalNav = globalThis.matchMedia("(min-width: 1050px)");

  function showSettingsPage(index) {
    document.querySelectorAll(".settings-pages button").forEach((button, i) => {
      button.setAttribute("aria-pressed", String(i === index));
    });
    elements.settingsForm.querySelectorAll("fieldset").forEach((field, i) => {
      field.hidden = i !== index;
    });
    elements.modalRoutingBanner.hidden = index !== 0;
    elements.settingsForm.scrollTop = 0;
  }

  function bindWorkspace() {
    const syncNav = () => document.querySelector(".tab-nav").setAttribute("aria-orientation",
      verticalNav.matches ? "vertical" : "horizontal");
    syncNav();
    verticalNav.addEventListener("change", syncNav);
    document.querySelectorAll(".settings-pages button").forEach((button, i) => {
      button.addEventListener("click", () => showSettingsPage(i));
    });
    document.getElementById("folder-status").addEventListener("click", openSettingsModal);
    document.getElementById("media-readiness").addEventListener("click", () => {
      void openSettingsModal();
      if (latestHealth && !latestHealth.dev_mode && latestHealth.ew7_audio_ok && latestHealth.ew7_videos_ok) {
        showSettingsPage(2);
      }
    });
    const sample = document.getElementById("use-example");
    sample.addEventListener("click", () => {
      if (setlistRunning || ((elements.setlistRaw.value.trim() || setlistItems.length) &&
          !globalThis.confirm("Replace your message and checklist with the example?"))) return;
      elements.setlistRaw.value = document.getElementById("sample-message").textContent;
      elements.setlistRaw.dispatchEvent(new Event("input"));
      elements.setlistRaw.focus();
    });

    const dialog = document.getElementById("expanded-preview");
    const previous = document.getElementById("previous-slide");
    const next = document.getElementById("next-slide");
    const words = document.getElementById("expanded-words");
    let index = 0;
    let slides = [];
    function show(indexToShow) {
      if (!slides.length) return;
      index = Math.max(0, Math.min(indexToShow, slides.length - 1));
      words.textContent = slides[index].textContent;
      words.parentElement.scrollTop = 0;
      document.getElementById("expanded-number").textContent = `${index + 1} / ${slides.length}`;
      previous.disabled = !index;
      next.disabled = index === slides.length - 1;
      if (!dialog.open) dialog.showModal();
      else if (!dialog.contains(document.activeElement)) words.parentElement.focus();
    }
    function expand(card) {
      slides = Array.from(elements.lyricsPreviewSlides.querySelectorAll(".slide-card-body"));
      show(card ? slides.indexOf(card.querySelector(".slide-card-body")) : 0);
    }
    document.getElementById("expand-lyrics").addEventListener("click", () => expand());
    elements.lyricsPreviewSlides.addEventListener("click", event => {
      const card = event.target.closest(".slide-card");
      if (card) expand(card);
    });
    dialog.addEventListener("close", () => { slides = []; });
    previous.addEventListener("click", () => show(index - 1));
    next.addEventListener("click", () => show(index + 1));
    dialog.addEventListener("keydown", event => {
      if (event.key === "ArrowRight") show(index + 1);
      if (event.key === "ArrowLeft") show(index - 1);
    });
  }

  function bindEvents() {
    elements.tabButtons.forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    elements.btnThemeToggle.addEventListener("click", toggleTheme);

    elements.btnRefreshHealth.addEventListener("click", async () => {
      if (await refreshHealth()) showToast("Media status refreshed.", "ok");
    });

    elements.btnOpenSettings.addEventListener("click", openSettingsModal);
    elements.btnCloseSettings.addEventListener("click", closeSettingsModal);
    elements.btnCancelSettings.addEventListener("click", closeSettingsModal);
    elements.settingsForm.addEventListener("submit", handleSaveSettings);
    elements.btnUpdateYtDlp.addEventListener("click", handleUpdateYtDlp);

    // Tab 3 Setlist events
    elements.setlistRaw.addEventListener("input", () => {
      if (setlistItems.length) {
        setlistItems = [];
        setlistResultMap = {};
        renderSetlistChecklist();
        setSetlistError("Message changed. Review the setlist again.");
      }
    });
    elements.btnSetlistParse.addEventListener("click", handleParseSetlist);
    elements.btnSetlistClear.addEventListener("click", handleClearSetlist);
    elements.btnSetlistSelectAll.addEventListener("click", () => {
      setlistItems.forEach((i) => {
        i.checked = true;
      });
      renderSetlistChecklist();
    });
    elements.btnSetlistDeselectAll.addEventListener("click", () => {
      setlistItems.forEach((i) => {
        i.checked = false;
      });
      renderSetlistChecklist();
    });
    elements.btnSetlistAddRow.addEventListener("click", handleAddSetlistRow);
    elements.btnSetlistRun.addEventListener("click", handleRunSetlistBatch);

    // Tab 4 IPHC Slides events
    elements.btnSlidesUploadPdf.addEventListener("click", () => elements.slidesPdfFile.click());
    elements.slidesPdfFile.addEventListener("change", handlePdfUpload);
    elements.btnSlidesUploadTemplate.addEventListener("click", () => elements.slidesTemplateFile.click());
    elements.slidesTemplateFile.addEventListener("change", handleTemplateUpload);
    elements.btnSlidesSample.addEventListener("click", () => {
      elements.slidesRawText.value = SAMPLE_SLIDES_TEXT;
      handlePreviewSlides({ fromEditedSlides: false });
    });
    elements.btnSlidesClear.addEventListener("click", clearSlidesWorkspace);
    elements.btnSlidesPreview.addEventListener("click", () =>
      handlePreviewSlides({ fromEditedSlides: false })
    );
    elements.btnSlidesRecheck.addEventListener("click", () =>
      handlePreviewSlides({ fromEditedSlides: true })
    );
    elements.btnSlidesGenerate.addEventListener("click", handleGenerateSlides);
    elements.slideConfigForm.addEventListener("submit", handleSaveSlideConfig);
    elements.btnSaveCorrections.addEventListener("click", handleSaveCorrections);

    elements.settingsModal.addEventListener("click", (event) => {
      if (event.target === elements.settingsModal) {
        closeSettingsModal();
      }
    });

    document.getElementById("btn-help").addEventListener("click", () => {
      const help = document.getElementById("booth-help");
      const current = document.querySelector(".tab-btn.active").dataset.tab;
      help.querySelectorAll("[data-help]").forEach(section => {
        section.classList.toggle("relevant", section.dataset.help === current);
      });
      help.showModal();
      help.querySelector(".modal-body").scrollTop = 0;
    });
    elements.lyricsQueryInput.addEventListener("input", () => { searchVersion++; });
    online.addEventListener("click", handleLyricsSearch);
    vaultOnly.addEventListener("change", renderSetlistChecklist);
    elements.slidesRawText.addEventListener("input", invalidateSlides);
    elements.slidesTemplateSelect.addEventListener("change", invalidateSlides);
    elements.slidesPreviewGrid.addEventListener("input", () => {
      slideVersion++;
      elements.btnSlidesGenerate.disabled = true;
      elements.slidesOutputBox.classList.add("hidden");
      setSlidesBanner(elements.slidesFeedback, "Re-check edits before building the deck.", "warning");
    });
    for (const input of [elements.lyricsRaw, elements.lyricsTitle, elements.lyricsArtist, elements.lyricsLanguage]) {
      input.addEventListener("input", () => { dirty = true; });
    }
    document.getElementById("letters").addEventListener("click", event => {
      if (!event.target.matches("button")) return;
      const field = elements.lyricsRaw;
      field.setRangeText(event.target.textContent, field.selectionStart, field.selectionEnd, "end");
      field.focus();
      field.dispatchEvent(new Event("input"));
    });
    switchTab("lyrics");
    document.addEventListener("keydown", event => {
      if (event.isComposing || document.querySelector("dialog[open]")) return;
      const tabs = elements.tabButtons;
      const index = tabs.indexOf(event.target);
      if (index >= 0 && ["ArrowLeft","ArrowRight","Home","End", ...(verticalNav.matches ? ["ArrowUp","ArrowDown"] : [])].includes(event.key)) {
        event.preventDefault();
        const next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 :
          (index + (["ArrowLeft", "ArrowUp"].includes(event.key) ? -1 : 1) + tabs.length) % tabs.length;
        switchTab(tabs[next].dataset.tab);
        tabs[next].focus();
      }
      if (event.key === "/" && !event.target.matches("input,textarea,select")) {
        event.preventDefault();
        switchTab("lyrics");
        elements.lyricsQueryInput.select();
      }
      if (event.ctrlKey && event.key === "Enter" && !elements.tabPanels.lyrics.hidden && !event.repeat) {
        event.preventDefault();
        elements.btnLyricsCopy.click();
      }
    });

    elements.lyricsSearchForm.addEventListener("submit", handleLyricsSearch);
    elements.btnLyricsVault.addEventListener("click", handleBrowseVault);
    if (elements.btnLyricsEmptyOnline) {
      elements.btnLyricsEmptyOnline.addEventListener("click", () => online.click());
    }
    elements.btnLyricVideoBridge.addEventListener("click", triggerLyricVideoEmergencyBridge);
    elements.lyricsRaw.addEventListener("input", scheduleLiveFormat);
    elements.lyricsStripHeaders.addEventListener("change", formatLyricsLive);
    elements.lyricsSlideLines2.addEventListener("change", formatLyricsLive);
    elements.lyricsSlideLines4.addEventListener("change", formatLyricsLive);
    elements.lyricsCleanCaps.addEventListener("change", formatLyricsLive);
    elements.lyricsAsciiFallback.addEventListener("change", formatLyricsLive);
    elements.btnLyricsClear.addEventListener("click", clearLyricsEditor);
    elements.btnLyricsCopy.addEventListener("click", handleCopyForEasyWorship);
    elements.btnLyricsExport.addEventListener("click", handleExportLyricsTxt);
    elements.btnLyricsSave.addEventListener("click", () => saveCurrentSongToVault({ silent: false }));

    // Tab 2 Media events
    elements.mediaQueryInput.addEventListener("input", () => {
      updateMediaInputMode();
      clearSelectedMedia();
      renderSearchResults([]);
    });
    elements.mediaPreset.addEventListener("change", updateSelectedFilenamePreview);
    elements.mediaSearchForm.addEventListener("submit", handleMediaLookup);
    elements.btnMediaDrop.addEventListener("click", () => startMediaDownload(selectedMedia));
    elements.btnMediaClear.addEventListener("click", clearSelectedMedia);
  }

  async function init() {
    initTheme();
    bindWorkspace();
    bindEvents();
    renderSlideCards([]);
    updateMediaInputMode();
    void refreshHealth();
    try {
      await loadSettings();
    } catch (_err) {
      // Retain safe default chips if initial settings fetch fails transiently.
    }
    await Promise.all([refreshVaultCount(), loadSlidesWorkspaceData()]);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
