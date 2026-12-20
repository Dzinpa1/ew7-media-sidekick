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
  let mediaLookupVersion = 0;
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
  let lyricRevision = "";
  let editingSession = 0;
  const languageFilter = document.getElementById("result-language");
  const songStatus = document.getElementById("song-status");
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
  let parseVersion = 0;
  let parsedMessage = "";
  let skippedLines = 0;
  let choosingItem = null;
  let choiceVersion = 0;
  const chooser = document.getElementById("choose-song");
  const choiceQuery = document.getElementById("choose-query");
  const unfinished = document.getElementById("select-unfinished");

  // Tab 4 Slides state
  let currentSlidesData = [];
  let previewSource = "";
  let editedSlides = false;
  const reviewAction = document.getElementById("review-action");
  const restoreBulletin = document.getElementById("restore-bulletin");


  const serviceDate = document.getElementById("preview-slide-date-0");
  const serviceName = document.getElementById("service-name");
  const dateEvidence = document.getElementById("date-evidence");
  const confirmDate = document.getElementById("confirm-date");
  const confirmRow = document.getElementById("confirm-date-row");
  let groups = [];
  let serviceISO = "";
  let templateChecked = false;
  let autoName = "";

  const scripturePrep = globalThis.createScripturePrep(copyTextToClipboard);

  const designer = globalThis.createSlideDesigner(showToast);
  const openDesign = document.getElementById("design-slides");
  const templatePath = () => elements.slidesTemplateSelect.value || null;
  openDesign.onclick = () => {
    if (!currentSlidesData.length || !templateChecked) {
      showToast("Choose slides and check edits first.", "warning");
      return;
    }
    const items = currentSlidesData;
    designer.slides(items, templatePath(), (styles, fit) => {
      items.forEach((slide, i) => { slide.design = styles[i]; });
      editedSlides = true;
      elements.slidesOutputBox.classList.add("hidden");
      const messages = currentWarnings.filter(w => !/^Slide \d+ \(design\)/.test(w));
      fit.forEach((issue,i) => { if (issue) messages.push("Slide " + (i+1) + " (design): " + issue); });
      renderCards(messages);
      showToast("Design applied to the slide review.", "ok");
    });
  };
  document.getElementById("design-scripture").onclick = () => {
    const source = scripturePrep.selection();
    if (!source) {
      showToast("Choose a scripture after the checklist is ready.", "warning");
      return;
    }
    const same = source.raw === previewSource;
    designer.scriptures(source, templatePath(), same && (confirmRow.hidden || confirmDate.checked) ? serviceISO : "",
      same ? serviceName.value.trim() : "");
  };
  let currentWarnings = [];

  const SAMPLE_SLIDES_TEXT = [
    "20th December 2026 / 8:30AM-11:30AM",
    "ORDER OF SERVICE",
    "➢ Intercession",
    "➢ Sermon",
    "➢ Closing hymn",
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
    "",
    "CONGREGATIONAL (SONG)",
    "1ST SONG: Our morning song",
    "Mɛkra, hyira Awurade",
    "We lift our voices as one",
    "",
    "Current Events",
    "1. Choir rehearsal on Saturday at 4 pm.",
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
    updateSelectedFilenamePreview();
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

  function errorText(body, fallback) {
    const detail = body?.detail;
    if (Array.isArray(detail)) return detail.map(item => item.msg).filter(Boolean).join(" · ") || fallback;
    return typeof detail === "string" && detail.trim() ? detail : fallback;
  }

  function markSong(unsaved, revision = lyricRevision) {
    dirty = unsaved;
    lyricRevision = revision;
    songStatus.textContent = unsaved ? "Unsaved" : revision ? "Saved" : "";
    songStatus.className = unsaved ? "warning" : "success";
  }

  function filterResults() {
    let matches = 0;
    for (const button of elements.lyricsResultsList.children) {
      button.hidden = Boolean(languageFilter.value && button.dataset.language !== languageFilter.value);
      if (!button.hidden) matches++;
    }
    elements.lyricsResultsCount.textContent = matches + (matches === 1 ? " match" : " matches");
    elements.lyricsResultsList.scrollTop = 0;
  }

  function languageName(code) {
    return Array.from(elements.lyricsLanguage.options).find(option => option.value === code)?.text || "Other";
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
    const languages = new Set(currentLyricResults.map(item => item.language || "en"));
    languageFilter.replaceChildren(new Option("All languages", ""));
    for (const code of languages) languageFilter.add(new Option(languageName(code), code));
    languageFilter.hidden = languages.size < 2;

    currentLyricResults.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "lyric-result-item";
      btn.dataset.language = item.language || "en";
      btn.setAttribute("aria-pressed", String(Boolean(lyricRevision && lyricRevision === item.revision)));

      const top = document.createElement("div");
      top.className = "lyric-result-top";

      const titleSpan = document.createElement("span");
      titleSpan.className = "lyric-result-title";
      titleSpan.textContent = item.title;

      const meta = getSourceMeta(item.revision ? "vault" : item.source);
      const badge = document.createElement("span");
      badge.className = `source-tag ${meta.cls}`;
      badge.textContent = meta.label;

      top.appendChild(titleSpan);
      top.appendChild(badge);
      btn.appendChild(top);

      const artistSpan = document.createElement("span");
      artistSpan.className = "lyric-result-artist";
      artistSpan.textContent = [item.artist, languageName(item.language)].filter(Boolean).join(" · ");
      btn.appendChild(artistSpan);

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
        if (loadLyricIntoEditor(item)) {
          elements.lyricsTitle.focus({preventScroll: true});
          document.querySelector(".lyrics-editor-shell").scrollIntoView({block: "nearest"});
        }
      });

      elements.lyricsResultsList.appendChild(btn);
    });

    elements.lyricsResultsSection.classList.remove("hidden");
    filterResults();
  }

  function loadLyricIntoEditor(item) {
    if (dirty && !globalThis.confirm("Replace the unsaved song in the editor?")) return;
    editingSession++;
    markSong(!item.revision, item.revision || "");
    Array.from(elements.lyricsResultsList.children).forEach((child, i) => {
      child.setAttribute("aria-pressed", String(currentLyricResults[i] === item));
    });
    elements.lyricsTitle.value = item.title || "";
    elements.lyricsArtist.value = item.artist || "";
    elements.lyricsLanguage.value = ["en", "tw", "ga", "ee", "other"].includes(item.language)
      ? item.language
      : "en";
    elements.lyricsRaw.value = item.raw_lyrics || "";
    activeLyricSource = item.source || "manual";
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    formatLyricsLive();
    return true;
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
    renderLyricResults([]);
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
    renderLyricResults([]);
    setLyricsBanner(elements.lyricsWarning, "", "");
    setLyricsBanner(elements.lyricsError, "", "");
    elements.lyricsEmptyBridge.classList.add("hidden");

    try {
      const resp = await fetch("/api/lyrics/vault", { cache: "no-store" });
      if (version !== searchVersion) return;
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
      if (version !== searchVersion) return;
      setLyricsBanner(elements.lyricsError, "Could not open the vault.", "error");
    }
  }

  function songPayload() {
    const raw = elements.lyricsRaw.value.trim();
    if (!elements.lyricsTitle.value.trim()) {
      const firstLine = raw.split(/\r?\n/).map(line => line.trim()).find(line => line && !line.startsWith("["));
      elements.lyricsTitle.value = (firstLine || "Untitled Song").slice(0, 80);
    }
    return {
      title: elements.lyricsTitle.value.trim(),
      artist: elements.lyricsArtist.value.trim(),
      language: elements.lyricsLanguage.value,
      raw_lyrics: raw,
      source: activeLyricSource,
      expected_revision: lyricRevision,
    };
  }

  function compareSong(current, draft) {
    const dialog = document.getElementById("song-conflict");
    document.getElementById("conflict-explanation").textContent =
      "The vault contains a different version of “" + current.title + "”. Check both versions before replacing it.";
    for (const [id, item] of [["saved-words", current], ["edited-words", draft]]) {
      document.getElementById(id).textContent =
        [item.title, item.artist, languageName(item.language)].filter(Boolean).join(" · ") + "\n\n" + item.raw_lyrics;
    }
    dialog.returnValue = "cancel";
    return new Promise(resolve => {
      dialog.addEventListener("close", () => resolve(dialog.returnValue === "replace"), {once: true});
      dialog.showModal();
    });
  }

  async function storeSong({ exporting = false, copied = false } = {}) {
    const feedback = elements.lyricsActionFeedback;
    if (!elements.lyricsRaw.value.trim()) {
      setLyricsBanner(feedback, "Enter lyrics first.", "error");
      return;
    }
    const session = editingSession;
    const payload = songPayload();
    if (exporting) Object.assign(payload, {
      strip_headers: elements.lyricsStripHeaders.checked,
      slide_lines: getSelectedSlideLines(),
      clean_caps_punctuation: elements.lyricsCleanCaps.checked,
      ascii_fallback: elements.lyricsAsciiFallback.checked,
    });
    const unchanged = () => session === editingSession && payload.title === elements.lyricsTitle.value.trim()
      && payload.artist === elements.lyricsArtist.value.trim() && payload.language === elements.lyricsLanguage.value
      && payload.raw_lyrics === elements.lyricsRaw.value.trim();
    const send = () => fetch(exporting ? "/api/lyrics/export" : "/api/lyrics/vault", {
      method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload),
    });
    try {
      let resp = await send();
      let body = await resp.json();
      if (resp.status === 409 && body.current && unchanged()) {
        markSong(true);
        if (copied) {
          setLyricsBanner(feedback, "Copied. Saved lyrics differ. Use Save to vault to compare them.", "warning");
          return;
        }
        if (!(await compareSong(body.current, payload))) {
          setLyricsBanner(feedback, "Saved version kept. Your changes are still in the editor.", "warning");
          return;
        }
        payload.expected_revision = body.current.revision;
        resp = await send();
        body = await resp.json();
      }
      if (!resp.ok) {
        if (session === editingSession) setLyricsBanner(feedback,
          (copied ? "Copied. " : "") + errorText(body, "Check the vault and try again."), "warning");
        return;
      }
      const saved = exporting ? body.song : body;
      void refreshVaultCount();
      if (session !== editingSession) return;
      activeLyricSource = saved.source;
      markSong(!unchanged(), saved.revision);
      // A previous search still holds the old lyrics. Never re-open that snapshot.
      renderLyricResults([]);
      const message = exporting ? `Exported "${body.filename}" (${body.slide_count} slides) and saved to the vault.`
        : copied ? "Copied and saved. Paste into EasyWorship with Ctrl + V."
        : `Saved "${saved.title}" to the vault.`;
      setLyricsBanner(feedback, dirty ? "Earlier version saved. Save your latest changes too." : message, "success");
      showToast(dirty ? "New edits still need saving." : message, dirty ? "warning" : "ok");
    } catch {
      if (session === editingSession) setLyricsBanner(feedback,
        (copied ? "Copied. " : "") + (exporting ? "Check the export folder and vault before retrying." :
          "Could not confirm the vault save. Check the connection and retry."), "error");
    }
  }

  function manualCopy(text) {
    const field = document.getElementById("manual-words");
    field.value = text;
    document.getElementById("manual-copy").showModal();
    field.select();
  }

  async function runSongAction(action) {
    const buttons = [elements.btnLyricsCopy, elements.btnLyricsSave, elements.btnLyricsExport];
    if (buttons.some(button => button.disabled)) return;
    buttons.forEach(button => { button.disabled = true; });
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    try {
      await action();
    } finally {
      buttons.forEach(button => { button.disabled = false; });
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
    const parent = document.querySelector("dialog[open]") || document.body;
    parent.appendChild(helper);
    helper.select();
    helper.setSelectionRange(0, helper.value.length);

    let copied = false;
    try {
      copied = document.execCommand("copy");
    } catch (_err) {
      copied = false;
    } finally {
      helper.remove();
    }
    return copied;
  }

  async function handleCopyForEasyWorship() {
    setLyricsBanner(elements.lyricsActionFeedback, "", "");
    if (!elements.lyricsRaw.value.trim()) {
      setLyricsBanner(elements.lyricsActionFeedback, "Enter or select lyrics before copying.", "error");
      return;
    }

    const session = editingSession;
    const identity = [elements.lyricsTitle, elements.lyricsArtist, elements.lyricsLanguage];
    const metadata = identity.map(field => field.value);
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

    if (!(await copyTextToClipboard(textToCopy))) {
      manualCopy(textToCopy);
      return;
    }
    if (session !== editingSession || version !== formatVersion ||
        identity.some((field, index) => metadata[index] !== field.value)) {
      showToast("Copied the previous lyrics. Save your latest changes separately.", "warning");
      return;
    }
    await storeSong({copied: true});
  }

  function clearLyricsEditor() {
    if (dirty && !globalThis.confirm("Discard unsaved lyrics and start a new song?")) return;
    editingSession++;
    markSong(false, "");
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
    const query = (elements.lyricsQueryInput.value || lastSearchedLyricQuery || "").trim();
    if (!query) return;
    switchTab("media");
    elements.mediaQueryInput.value = (query.slice(0, 228) + " lyric video").trim();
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

  function parseTime(value) {
    const parts = /^(?:(\d{1,2}):)?(\d{1,2}):([0-5]\d)(?:\.(\d{1,3}))?$/.exec(value);
    if (!parts || (parts[1] && Number(parts[2]) > 59)) return NaN;
    return Number(parts[1] || 0) * 3600 + Number(parts[2]) * 60 + Number(parts[3]) +
      Number("0." + (parts[4] || "0"));
  }

  function clipRange(start, end, duration) {
    const from = start ? parseTime(start) : 0;
    const to = end ? parseTime(end) : duration || null;
    if (Number.isNaN(from) || Number.isNaN(to)) {
      return {error: "Use minutes and seconds (01:30) or hours, minutes and seconds (1:02:30).",
        start: Number.isNaN(from)};
    }
    if (duration && from >= duration) return {error: "Start before the end of this track.", start: true};
    if (to !== null && to <= from) return {error: "End time must be later than start time."};
    if (duration && to > duration) return {error: "End time exceeds the track length."};
    return {seconds: to === null ? null : to - from};
  }

  function renderTrim() {
    const start = elements.mediaStart.value.trim();
    const end = elements.mediaEnd.value.trim();
    const range = clipRange(start, end, selectedMedia?.duration);
    const status = document.getElementById("trim-status");
    document.getElementById("trim-bar").hidden = !start && !end;
    status.className = range.error ? "error" : "success";
    const seconds = range.seconds;
    const ms = Math.round((seconds || 0) * 1000);
    const length = Math.floor(ms / 60000) + ":" + String(Math.floor(ms / 1000) % 60).padStart(2, "0")
      + (ms % 1000 ? "." + String(ms % 1000).padStart(3, "0") : "");
    status.textContent = range.error || (seconds === null ? "From " + start + " to the end" : "Clip length " + length);
    for (const field of [elements.mediaStart, elements.mediaEnd]) {
      field.setAttribute("aria-invalid", String(Boolean(range.error && field === (range.start ? elements.mediaStart : elements.mediaEnd))));
    }
    return range;
  }

  function resetTrim() {
    elements.mediaStart.value = "";
    elements.mediaEnd.value = "";
    renderTrim();
  }

  function updateSelectedFilenamePreview() {
    if (!selectedMedia) return;
    const ext = elements.mediaPreset.value === "mp3" ? ".mp3" : ".mp4";
    const folder = ext === ".mp3" ? elements.stripAudioDir : elements.stripVideosDir;
    document.getElementById("media-route").textContent = "Save to " + folder.textContent;
    elements.selectedMediaThumbFallback.textContent = ext.slice(1).toUpperCase();
    const base = selectedMedia.sanitized_filename || sanitizePreviewName(selectedMedia.title);
    elements.selectedMediaFilename.textContent = `${base}${ext}`;
  }

  function selectMediaItem(item) {
    if (selectedMedia && selectedMedia.url !== item.url) resetTrim();
    selectedMedia = item;
    renderTrim();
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
    if (selectedMedia) resetTrim();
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

    currentResults.forEach((item, index) => {
      const card = document.createElement("article");
      card.className = "result-card";
      if (selectedMedia && selectedMedia.url === item.url) {
        card.classList.add("is-selected");
      }

      const rank = document.createElement("span");
      rank.className = "rank";
      rank.textContent = String(index + 1).padStart(2, "0");

      const body = document.createElement("div");
      body.className = "result-body";

      const titleEl = document.createElement("h4");
      titleEl.className = "result-title";
      titleEl.textContent = item.title;
      titleEl.title = item.title;

      const channelEl = document.createElement("p");
      channelEl.className = "result-channel";
      channelEl.textContent = [item.channel || "YouTube", item.duration_text].filter(Boolean).join(" · ");

      const actions = document.createElement("div");
      actions.className = "result-actions";

      const btnSelect = document.createElement("button");
      btnSelect.type = "button";
      btnSelect.className = "btn btn-secondary btn-sm";
      const chosen = item.url === selectedMedia?.url;
      btnSelect.textContent = chosen ? "Selected" : "Choose";
      btnSelect.setAttribute("aria-pressed", String(chosen));
      btnSelect.setAttribute("aria-label", btnSelect.textContent + " " + item.title);
      btnSelect.addEventListener("click", () => {
        selectMediaItem(item);
        elements.mediaSelectedCard.scrollIntoView({block: "nearest"});
        elements.btnMediaDrop.focus({preventScroll:true});
      });
      actions.appendChild(btnSelect);
      body.append(titleEl, channelEl);
      card.append(rank, body, actions);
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
    if (raw.length > (urlMode ? 4096 : 240)) {
      setMediaError(urlMode ? "Use a shorter link." : "Use up to 240 characters for a search.");
      return;
    }
    const version = ++mediaLookupVersion;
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
        if (version !== mediaLookupVersion) return;
        if (!resp.ok) {
          setMediaError(errorText(body, "Unable to check that link."));
          return;
        }
        renderSearchResults([]);
        selectMediaItem(body);
      } else {
        const resp = await fetch(`/api/media/search?q=${encodeURIComponent(raw)}`, {
          cache: "no-store",
        });
        const body = await resp.json();
        if (version !== mediaLookupVersion) return;
        if (!resp.ok) {
          setMediaError(errorText(body, "YouTube search failed."));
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
      if (version === mediaLookupVersion) setMediaError("Search failed. Check the connection and try again.");
    } finally {
      if (version === mediaLookupVersion) {
        elements.btnMediaLookup.disabled = false;
        updateMediaInputMode();
      }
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
      showToast("Download failed. Check the message above.", "err");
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
    const range = renderTrim();
    if (range.error) {
      (range.start ? elements.mediaStart : elements.mediaEnd).focus();
      return;
    }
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
    elements.mediaProgressCard.scrollIntoView({block:"nearest"});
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
        if (activeEventSource !== source) return;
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

  function allowedRow(item) {
    return item.kind === "song" || !vaultOnly.checked;
  }

  function resetMatch(item) {
    item.in_vault = false;
    item.vault_song_id = null;
    item.chosen_revision = null;
    item.vault_title = null;
  }

  function addChoice(song, item) {
    const select = document.createElement("button");
    select.type = "button";
    select.className = "lyric-result-item";
    const label = document.createElement("strong");
    label.textContent = [song.title, song.artist, languageName(song.language)].filter(Boolean).join(" · ");
    const words = document.createElement("span");
    words.className = "lyric-result-snippet";
    words.textContent = song.raw_lyrics.slice(0, 220);
    select.append(label, words);
    select.addEventListener("click", () => {
      if (!setlistItems.includes(item) || setlistRunning) return;
      item.title = song.title;
      item.in_vault = true;
      item.vault_song_id = song.id;
      item.chosen_revision = song.revision;
      item.vault_title = song.artist || song.title;
      item.checked = true;
      delete setlistResultMap[item.id];
      chooser.close();
      renderSetlistChecklist();
      elements.setlistChecklistRows.children[setlistItems.indexOf(item)].querySelector(".setlist-check").focus();
    });
    document.getElementById("choices").appendChild(select);
  }

  async function findChoices(event) {
    event?.preventDefault();
    const version = ++choiceVersion;
    const info = document.getElementById("choose-info");
    const item = choosingItem;
    document.getElementById("choices").replaceChildren();
    info.textContent = "Checking the vault…";
    try {
      const resp = await fetch("/api/lyrics/vault?q=" + encodeURIComponent(choiceQuery.value.trim()));
      if (!resp.ok) throw new Error();
      const songs = await resp.json();
      if (choiceVersion !== version || !chooser.open) return;
      info.textContent = songs.length ? "Select the right arrangement for this row." :
        "No saved matches. Try a chorus or save the song in Lyrics Rescue first.";
      songs.forEach(song => addChoice(song, item));
    } catch {
      if (version === choiceVersion) info.textContent = "Could not open the vault. Try again.";
    }
  }

  function updateSetlistSummary() {
    const total = setlistItems.length;
    const checked = setlistItems.filter((i) => i.checked).length;
    const songs = setlistItems.filter((i) => i.kind === "song").length;
    const media = setlistItems.filter((i) => i.kind === "media").length;
    elements.setlistSummary.textContent = `${checked} of ${total} selected \u2022 ${songs} song${
      songs === 1 ? "" : "s"
    }, ${media} media link${media === 1 ? "" : "s"}`;
    const changed = parsedMessage !== elements.setlistRaw.value.trim();
    elements.btnSetlistRun.disabled = setlistRunning || changed || checked === 0;
    elements.btnSetlistAddRow.disabled = setlistRunning || total >= 60;
    elements.btnSetlistSelectAll.textContent = vaultOnly.checked ? "Select songs" : "Select all";
    const done = setlistItems.filter(i => setlistResultMap[i.id]?.status === "done").length;
    const retryable = setlistItems.filter(i => allowedRow(i) && setlistResultMap[i.id]?.status !== "done");
    unfinished.hidden = !done || !retryable.length || setlistRunning;
    document.getElementById("setlist-notes").textContent = [
      skippedLines ? skippedLines + " message lines skipped. Check for missing songs." : "",
      vaultOnly.checked && media ? "Media links are paused in Vault only." : "",
      done ? done + " ready. Completed items stay available when you retry." : "",
    ].filter(Boolean).join(" ");
    document.getElementById("setlist-run-hint").textContent = changed
      ? "Message changed. Review it again or restore the original to keep this checklist."
      : vaultOnly.checked ? "Only selected songs will be checked and exported offline."
      : "Missing titles and selected links may be sent to online services.";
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
      checkbox.disabled = setlistRunning || !allowedRow(item);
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
        { value: "song", label: "Song lyrics" },
        { value: "720p", label: "720p video" },
        { value: "1080p", label: "1080p video" },
        { value: "mp3", label: "MP3 audio" },
      ].forEach((opt) => {
        const option = document.createElement("option");
        option.value = opt.value;
        option.textContent = opt.label;
        modeSelect.appendChild(option);
      });
      modeSelect.value = item.kind === "song" ? "song" : item.preset || "720p";
      modeSelect.addEventListener("change", () => {
        resetMatch(item);
        delete setlistResultMap[item.id];
        if (modeSelect.value === "song") {
          item.kind = "song";
        } else {
          item.kind = "media";
          item.preset = modeSelect.value;
          if (vaultOnly.checked) item.checked = false;
        }
        renderSetlistChecklist();
      });

      const titleInput = document.createElement("input");
      titleInput.type = "text";
      titleInput.setAttribute("aria-label", `Title for item ${index + 1}`);
      titleInput.className = "input";
      titleInput.maxLength = 300;
      titleInput.value = item.title || "";
      titleInput.disabled = setlistRunning;
      titleInput.placeholder =
        item.kind === "song" ? "Song title or chorus line..." : "Optional title override...";
      titleInput.addEventListener("input", () => {
        item.title = titleInput.value;
        resetMatch(item);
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
        vaultTag.textContent = item.chosen_revision ? "Selected · " + item.vault_title : item.in_vault ? "In vault" : vaultOnly.checked ? "Check vault" : "Online lookup";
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
        btnOpen.textContent = "Open in Lyrics Rescue";
        btnOpen.addEventListener("click", () => {
          if (loadLyricIntoEditor(res.song)) {
            switchTab("lyrics");
            elements.lyricsTitle.focus();
          }
        });

        const btnCopy = document.createElement("button");
        btnCopy.type = "button";
        btnCopy.className = "btn btn-primary btn-sm";
        btnCopy.textContent = "Copy for EasyWorship";
        btnCopy.addEventListener("click", async () => {
          if (!res.formatted_text) {
            showToast("Open the song in Lyrics Rescue to check slide breaks.", "err");
            return;
          }
          const ok = await copyTextToClipboard(res.formatted_text);
          if (ok) {
            showToast("Copied! Paste into EasyWorship with Ctrl+V", "ok");
          } else {
            manualCopy(res.formatted_text);
          }
        });

        actionsWrap.appendChild(btnOpen);
        actionsWrap.appendChild(btnCopy);
      } else if (!vaultOnly.checked && res && item.kind === "song" && res.status === "needs_review") {
        const btnBridge = document.createElement("button");
        btnBridge.type = "button";
        btnBridge.className = "btn btn-warning btn-sm";
        btnBridge.textContent = "Find a lyric video";
        btnBridge.addEventListener("click", () => {
          const q = (item.title || "").trim();
          if (!q) return;
          switchTab("media");
          elements.mediaQueryInput.value = (q.slice(0, 228) + " lyric video").trim();
          updateMediaInputMode();
          lookupMediaQuery();
        });
        actionsWrap.appendChild(btnBridge);
      }

      if (item.kind === "song" && !setlistRunning) {
        const choose = document.createElement("button");
        choose.className = "btn btn-secondary btn-sm choose-version";
        choose.textContent = "Choose from vault";
        choose.addEventListener("click", () => {
          choosingItem = item;
          choiceQuery.value = item.title.slice(0, 240);
          chooser.showModal();
          void findChoices();
        });
        actionsWrap.appendChild(choose);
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
        badgesWrap.replaceChildren();
        for (const action of actionsWrap.querySelectorAll("button:not(.choose-version)")) action.remove();
        row.classList.add("edited");
        row.classList.remove("status-cancelled");
        updateSetlistSummary();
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

    if (setlistItems.length && !globalThis.confirm("Replace the current checklist and results with a fresh review?")) return;
    const version = ++parseVersion;
    elements.setlistChecklistCard.inert = true;
    elements.btnSetlistParse.disabled = true;
    elements.btnSetlistParse.textContent = "Checking songs…";
    try {
      const resp = await fetch("/api/setlist/parse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ raw_text: rawText }),
      });
      const body = await resp.json();
      if (parseVersion !== version) return;
      if (!resp.ok) {
        setSetlistError(errorText(body, "Could not read this setlist."));
        return;
      }

      parsedMessage = rawText;
      skippedLines = body.skipped_lines || 0;
      setlistItems = body.items || [];
      for (const item of setlistItems) if (!allowedRow(item)) item.checked = false;
      setlistResultMap = {};
      elements.setlistBatchProgress.classList.add("hidden");
      if (!setlistItems.length) {
        renderSetlistChecklist();
        setSetlistError("No song titles or media URLs were found in that message.");
        return;
      }
      renderSetlistChecklist();
      elements.setlistChecklistCard.scrollIntoView({block:"start"});
    } catch (_err) {
      if (parseVersion === version) setSetlistError("Could not reach Sidekick. Check the connection and retry.");
    } finally {
      if (parseVersion === version) finishParsing();
    }
  }

  function finishParsing() {
    parseVersion++;
    elements.setlistChecklistCard.inert = false;
    elements.btnSetlistParse.disabled = setlistRunning;
    elements.btnSetlistParse.textContent = "Review setlist";
    updateSetlistSummary();
  }

  function handleClearSetlist() {
    if (setlistRunning || (setlistItems.length && !globalThis.confirm("Clear this message, checklist and results?"))) return;
    finishParsing();
    parsedMessage = "";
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
    if (setlistItems.length >= 60) return;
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
    elements.setlistChecklistRows.lastElementChild.querySelector('input[type="text"]').focus();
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
      const match = setlistItems.find(row => row.id === itemRes.id);
      if (match && itemRes.status === "done") {
        match.checked = false;
        if (itemRes.kind === "song") match.in_vault = true;
      }
    });

    if (evt.done) {
      setlistRunning = false;
      closeSetlistStream();
      refreshVaultCount();
      if (evt.status === "cancelled") {
        elements.setlistBatchStatus.textContent = `Stopped after ${completed} of ${total} items`;
      } else {
        const ready = evt.items.filter(i => i.status === "done").length;
        elements.setlistBatchStatus.textContent = ready + " ready · " + (total - ready) + " to review";
        showToast(elements.setlistBatchStatus.textContent, ready === total ? "ok" : "warning");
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
    for (const item of confirmed) {
      const error = item.kind === "media"
        ? !isUrlInput(item.url) ? "Paste a link before preparing this item." : clipRange(item.start_time, item.end_time).error
        : !item.title.trim() ? "Enter a song title." : "";
      if (error) {
        const index = setlistItems.indexOf(item);
        setSetlistError("Item " + (index + 1) + ". " + error);
        elements.setlistError.scrollIntoView({block:"nearest"});
        return;
      }
    }
    if (!vaultOnly.checked && !globalThis.confirm("Allow online searches for missing songs and download checked media?")) return;
    closeSetlistStream();
    setlistRunning = true;
    finishParsing();
    renderSetlistChecklist();

    try {
      const resp = await fetch("/api/setlist/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items: confirmed, vault_only: vaultOnly.checked }),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setlistRunning = false;
        setSetlistError(errorText(body, "Could not start preparing the setlist."));
        renderSetlistChecklist();
        return;
      }

      for (const item of confirmed) delete setlistResultMap[item.id];
      renderSetlistChecklist();
      elements.setlistBatchProgress.classList.remove("hidden");
      elements.setlistBatchStatus.textContent = `Starting prep batch (${body.total} items)...`;
      elements.setlistBatchCounts.textContent = `0 / ${body.total}`;
      elements.setlistProgressFill.style.width = "0%";

      const source = new EventSource(`/api/setlist/progress/${encodeURIComponent(body.job_id)}`);
      activeSetlistSource = source;
      offerStop("setlist", body.job_id);

      source.onmessage = (messageEvent) => {
        if (source !== activeSetlistSource) return;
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

  function updateFileHint() {
    const split = elements.slideCfgSplitDecks.checked;
    const count = new Set(currentSlidesData.map(s => s.type === "reading" ? "bulletin"
      : s.type.includes("confession") ? "confessions" : "prayer")).size;
    const decks = count === 0 ? 0 : split ? count : 1;
    document.getElementById("plan-summary").textContent = !count
      ? "Choose a section for PowerPoint. Scripture prep works independently." : currentSlidesData.length + " slides in " + decks + " presentation" + (decks === 1 ? "" : "s") +
      (split && currentSlidesData.some(s => s.type === "reading") ? " · Extra sections go in the bulletin deck." : "");
    const hint = document.getElementById("file-hint");
    const name = elements.slidesDeckName.value.trim() || "IPHC";
    const label = serviceName.value.trim() || "Service";
    const stem = [serviceISO, label, name].map(t => t.replace(/[<>:"/\\|?*]/g, "").trim()).join("_");
    hint.textContent = serviceISO ? "Files start with " + stem.slice(0, 95) : "Check the date to organise this service by day.";
  }

  function showDateStatus(day) {
    serviceISO = day.iso;
    dateEvidence.textContent = [day.evidence, day.time && "Printed time " + day.time].filter(Boolean).join(" · ");
    confirmRow.hidden = day.confidence !== "review";
    confirmDate.checked = false;
    dateEvidence.classList.toggle("check-date", !day.iso || !confirmRow.hidden);
  }

  function prepareService(preview) {
    const day = preview.service_date;
    serviceDate.value = day.display;
    showDateStatus(day);
    const time = /^(\d+):\d+\s*(AM|PM)/i.exec(day.time);
    const hour = time ? Number(time[1]) % 12 + (time[2].toUpperCase() === "PM" ? 12 : 0) : null;
    serviceName.value = hour === null ? "Service" : hour < 12 ? "Morning" : hour < 17 ? "Afternoon" : "Evening";
    autoName = preview.slides.find(s => s.type === "title")?.title || "IPHC";
    elements.slidesDeckName.value = autoName;
    groups = [
      {name: "Sermon title", types: ["title"], optional:true},
      {name: "Prayer points", types: ["point", "heading_points", "passage"]},
      {name: "Confessions", types: ["confession", "heading_confessions"]},
    ].map(g => ({name:g.name, selected:!g.optional, slides:preview.slides.filter(s => g.types.includes(s.type))}))
      .filter(g => g.slides.length);
    groups.push(...preview.sections.map(g => ({...g, selected:false})));
    const options = document.getElementById("section-options");
    const hymns = document.getElementById("hymn-options");
    options.replaceChildren();
    hymns.replaceChildren();
    for (const group of groups) {
      const row = document.createElement("div");
      row.className = "section-option";
      const label = document.createElement("label");
      const box = document.createElement("input");
      box.type = "checkbox";
      box.checked = group.selected;
      const name = document.createElement("span");
      name.textContent = group.name;
      const number = document.createElement("small");
      number.textContent = group.slides.length + (group.slides.length === 1 ? " slide" : " slides");
      label.append(box, name, number);
      row.append(label);
      box.addEventListener("change", () => {
        group.selected = box.checked;
        currentSlidesData = groups.filter(g => g.selected).flatMap(g => g.slides);
        editedSlides = true;
        requireReview();
        renderCards([]);
        elements.slidesWarningsBox.textContent = "Selection changed. Choose Check edits to review these slides.";
        updateFileHint();
      });
      if (group.hymn) {
        const send = document.createElement("button");
        send.type = "button";
        send.className = "btn btn-ghost btn-sm";
        send.textContent = "Open in Lyrics";
        send.setAttribute("aria-label", "Open in Lyrics · " + group.name);
        send.addEventListener("click", () => {
          if (!loadLyricIntoEditor({title:group.name, raw_lyrics:group.hymn, source:"manual"})) return;
          searchVersion++;
          renderLyricResults([]);
          switchTab("lyrics");
          elements.lyricsRaw.focus();
          showToast("Hymn opened for review. Save it to keep a copy.", "ok");
        });
        row.append(send);
        hymns.append(row);
      } else {
        options.append(row);
      }
    }
  }

  function setReviewAction(ready) {
    templateChecked = ready;
    openDesign.disabled = !ready || !currentSlidesData.length;
    ready = ready && currentSlidesData.length > 0 && !!serviceISO && (confirmRow.hidden || confirmDate.checked);
    elements.btnSlidesGenerate.disabled = !ready;
    reviewAction.textContent = ready ? "Build PowerPoint" : "Check edits";
  }

  function invalidateSlides() {
    slideVersion++;
    currentSlidesData = [];
    groups = [];
    serviceISO = "";
    editedSlides = false;
    previewSource = "";
    restoreBulletin.hidden = true;
    setReviewAction(false);
    elements.slidesPreviewGrid.replaceChildren();
    elements.slidesPreviewCard.classList.add("hidden");
    elements.slidesOutputBox.classList.add("hidden");
  }

  function requireReview() {
    slideVersion++;
    setReviewAction(false);
    elements.slidesOutputBox.classList.add("hidden");
    const changed = previewSource !== elements.slidesRawText.value;
    const hasPreview = groups.length > 0;
    restoreBulletin.hidden = !hasPreview || !changed;
    elements.slidesPreviewCard.classList.toggle("hidden", !hasPreview || changed);
    elements.slidesWarningsBox.classList.add("hidden");
    setSlidesBanner(elements.slidesFeedback, !hasPreview ? "" : changed
      ? "Bulletin changed. Preview the new text or restore your previous slides."
      : "Check edits before building the PowerPoint.", "warning");
  }

  function allowReplacement(action) {
    return (!elements.slidesRawText.value.trim() && !currentSlidesData.length) ||
      globalThis.confirm(action + " This replaces the current bulletin and any slide edits.");
  }

  function renderSlidePreview(preview, fromEditedSlides = false) {
    editedSlides = fromEditedSlides && editedSlides;
    previewSource = elements.slidesRawText.value;
    restoreBulletin.hidden = true;
    if (!fromEditedSlides) {
      prepareService(preview);
      currentSlidesData = groups.filter(g => g.selected).flatMap(g => g.slides);
      void scripturePrep.scan(previewSource);
    } else {
      // Keep edits in unselected sections. The server preserves checked slide order.
      preview.slides.forEach((s, i) => Object.assign(currentSlidesData[i], s));
      if (!serviceISO || serviceISO !== preview.service_date.iso) showDateStatus(preview.service_date);
    }
    setReviewAction(preview.template_ok && preview.slides.length > 0);
    elements.slidesPreviewCard.classList.remove("hidden");
    updateFileHint();
    const warnings = [];
    for (const message of preview.warnings || []) {
      const number = Number(/^Slide (\d+) /.exec(message)?.[1]);
      if (fromEditedSlides || !number) {
        warnings.push(message);
        continue;
      }
      const position = currentSlidesData.indexOf(preview.slides[number - 1]);
      if (position !== -1) warnings.push(message.replace(/^Slide \d+/, "Slide " + (position + 1)));
      else if (message.includes("service date")) warnings.push("Check the service date before building.");
    }
    renderCards(warnings);
  }

  function renderCards(warnings) {
    currentWarnings = warnings;
    openDesign.textContent = currentSlidesData.some(s => s.design && Object.values(s.design).some(v => v != null))
      ? "Edit design" : "Slide designer";
    elements.slidesPreviewSummary.textContent = groups.filter(g => g.selected).length + " of " + groups.length +
      " sections selected · " + currentSlidesData.length + " slides";
    // Warnings panel

    elements.slidesWarningsBox.innerHTML = "";
    elements.slidesWarningsBox.classList.remove("hidden", "has-warnings", "all-clear");
    if (warnings.length) {
      elements.slidesWarningsBox.classList.add("has-warnings");
      const heading = document.createElement("strong");
      heading.textContent = warnings.length === 1 ? "1 item to check" : warnings.length + " items to check";
      const ul = document.createElement("ul");
      ul.className = "slides-warnings-list";
      warnings.forEach((w) => {
        const li = document.createElement("li");
        const number = Number(/^Slide (\d+) /.exec(w)?.[1]);
        if ((number && currentSlidesData[number - 1]) || w.includes("service date")) {
          const jump = document.createElement("button");
          jump.className = "warning-jump";
          jump.textContent = w;
          jump.addEventListener("click", () => {
            if (w.includes("service date")) {
              serviceDate.focus();
              return;
            }
            const card = elements.slidesPreviewGrid.children[number - 1];
            card.scrollIntoView({block:"center"});
            const field = w.includes("KJV") ? '[id^="preview-slide-ref-"]' : "textarea,input";
            (card.querySelector(field) || card).focus({preventScroll:true});
          });
          li.appendChild(jump);
        } else {
          li.textContent = w;
        }
        ul.appendChild(li);
      });
      elements.slidesWarningsBox.appendChild(heading);
      elements.slidesWarningsBox.appendChild(ul);
    } else {
      elements.slidesWarningsBox.classList.add("all-clear");
      elements.slidesWarningsBox.textContent = elements.btnSlidesGenerate.disabled
        ? "Check the date and selected slides before building." : "Slides checked. Ready to build your PowerPoint.";
    }

    // Editable Slide-by-Slide Preview Cards
    elements.slidesPreviewGrid.innerHTML = "";
    const typeLabels = {
      title: "Title Slide",
      heading_points: "Section Heading",
      point: "Prayer Point",
      heading_confessions: "Section Heading",
      confession: "Confession Slide",
      reading: "Bulletin",
      passage: "Scripture",
    };

    currentSlidesData.forEach((slide, idx) => {
      const card = document.createElement("article");
      card.className = "deck-slide-card";
      card.tabIndex = -1;
      if (warnings.some(w => w.startsWith("Slide " + (idx + 1) + " "))) card.classList.add("needs-check");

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
      badge.textContent = slide.type === "reading" ? slide.title : typeLabels[slide.type] || slide.type;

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
          if (elements.slidesDeckName.value === autoName) {
            autoName = slide.title;
            elements.slidesDeckName.value = autoName;
            updateFileHint();
          }
        });
        titleField.appendChild(titleInput);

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

        card.appendChild(detField);
      } else if (slide.type === "point" || slide.type === "passage") {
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

        if (slide.type === "point") card.appendChild(bodyField);
        card.appendChild(refField);
        card.appendChild(verseField);
      } else {
        const confField = document.createElement("label");
        confField.className = "field";
        const caption = document.createElement("span");
        caption.textContent = slide.type === "reading" ? "Slide text" : "Confession text";
        confField.append(caption);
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
    if (!fromEditedSlides && editedSlides && !globalThis.confirm("Rebuild from the bulletin and discard your slide edits?")) return;
    if (fromEditedSlides && !currentSlidesData.length) {
      showToast("Select a section for PowerPoint first.", "warning");
      return;
    }
    if (fromEditedSlides && !confirmRow.hidden && !confirmDate.checked && serviceISO) {
      confirmDate.focus();
      showToast("Confirm the date or correct it before checking edits.", "warning");
      return;
    }
    if (fromEditedSlides && currentSlidesData.length) {
      payload.service_date_text = serviceDate.value;
      payload.slides = currentSlidesData;
      payload.raw_text = elements.slidesRawText.value;
    } else {
      const raw = elements.slidesRawText.value;
      if (!raw.trim()) {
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
    setReviewAction(false);
    elements.btnSlidesPreview.disabled = true;
    elements.btnSlidesRecheck.disabled = true;
    elements.btnSlidesSample.disabled = true;
    elements.btnSlidesUploadPdf.disabled = true;
    reviewAction.disabled = true;
    try {
      const resp = await fetch("/api/slides/preview", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (version !== slideVersion) return;
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, errorText(body, "Preview failed."), "error");
        elements.slidesFeedback.scrollIntoView({block:"nearest"});
        return;
      }
      renderSlidePreview(body, fromEditedSlides);
      (fromEditedSlides ? elements.slidesPreviewCard : scripturePrep.card).scrollIntoView({block:"start"});
    } catch {
      if (version === slideVersion) setSlidesBanner(elements.slidesFeedback, "Could not check the slides. Please retry.", "error");
    } finally {
      elements.btnSlidesPreview.disabled = false;
      elements.btnSlidesRecheck.disabled = false;
      elements.btnSlidesSample.disabled = false;
      elements.btnSlidesUploadPdf.disabled = false;
      reviewAction.disabled = false;
    }
  }

  async function handleGenerateSlides() {
    setSlidesBanner(elements.slidesFeedback, "", "");
    elements.slidesOutputBox.classList.add("hidden");

    const version = slideVersion;
    const deckName = elements.slidesDeckName.value.trim() || "IPHC";
    const payload = {
      deck_name: deckName,
      service_date: serviceISO,
      service_name: serviceName.value.trim(),
      template_path: elements.slidesTemplateSelect.value || null,
      split_decks: elements.slideCfgSplitDecks.checked,
    };

    if (!currentSlidesData.length || elements.btnSlidesGenerate.disabled || previewSource !== elements.slidesRawText.value) return;
    payload.slides = currentSlidesData;
    payload.raw_text = previewSource;
    elements.btnSlidesGenerate.disabled = true;
    reviewAction.disabled = true;
    reviewAction.textContent = "Building…";
    elements.btnSlidesRecheck.disabled = true;
    elements.btnSlidesPreview.disabled = true;
    elements.btnSlidesUploadPdf.disabled = true;
    elements.btnSlidesSample.disabled = true;
    elements.btnSlidesGenerate.textContent = "Building PowerPoint…";
    openDesign.disabled = true;
    document.getElementById("service-plan").inert = true;
    elements.slideCfgSplitDecks.disabled = true;
    try {
      const resp = await fetch("/api/slides/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const body = await resp.json();
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, errorText(body, "Could not build the presentation."), "error");
        elements.slidesFeedback.scrollIntoView({block:"nearest"});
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
      elements.slidesOutputBox.scrollIntoView({block:"center"});
      showToast(body.files.length === 1 ? "Presentation saved." : body.files.length + " presentations saved.", "ok");
    } catch (_err) {
      setSlidesBanner(elements.slidesFeedback, "Could not reach Sidekick. Check the connection and retry.", "error");
    } finally {
      document.getElementById("service-plan").inert = false;
      elements.slideCfgSplitDecks.disabled = false;
      if (version === slideVersion) setReviewAction(true);
      elements.btnSlidesRecheck.disabled = false;
      elements.btnSlidesPreview.disabled = false;
      elements.btnSlidesUploadPdf.disabled = false;
      elements.btnSlidesSample.disabled = false;
      reviewAction.disabled = false;
      elements.btnSlidesGenerate.textContent = "Build PowerPoint";
    }
  }

  async function handlePdfUpload() {
    const file = elements.slidesPdfFile.files && elements.slidesPdfFile.files[0];
    if (!file) return;
    if (!allowReplacement("Open this PDF?")) {
      elements.slidesPdfFile.value = "";
      return;
    }
    setSlidesBanner(elements.slidesFeedback, "", "");
    const formData = new FormData();
    formData.append("file", file);
    formData.append("template_path", elements.slidesTemplateSelect.value);

    const label = [...elements.btnSlidesUploadPdf.childNodes];
    const version = ++slideVersion;
    elements.btnSlidesUploadPdf.disabled = true;
    elements.btnSlidesUploadPdf.textContent = "Reading PDF…";
    elements.btnSlidesPreview.disabled = true;
    elements.btnSlidesRecheck.disabled = true;
    elements.btnSlidesSample.disabled = true;
    reviewAction.disabled = true;
    const previousReady = templateChecked;
    elements.btnSlidesGenerate.disabled = true;
    let loaded = false;
    try {
      const resp = await fetch("/api/slides/parse-pdf", {
        method: "POST",
        body: formData,
      });
      const body = await resp.json();
      if (version !== slideVersion) return;
      if (!resp.ok) {
        setSlidesBanner(elements.slidesFeedback, errorText(body, "Could not read PDF."), "error");
        return;
      }
      elements.slidesRawText.value = body.raw_text || "";
      renderSlidePreview(body);
      loaded = true;
      elements.slidesOutputBox.classList.add("hidden");
      scripturePrep.card.scrollIntoView({block:"start"});
      showToast("Bulletin ready for review.", "ok");
    } catch (_err) {
      if (version === slideVersion) setSlidesBanner(elements.slidesFeedback, "Could not load the PDF. Try pasting its text.", "error");
    } finally {
      elements.slidesPdfFile.value = "";
      elements.btnSlidesUploadPdf.disabled = false;
      elements.btnSlidesUploadPdf.replaceChildren(...label);
      elements.btnSlidesPreview.disabled = false;
      elements.btnSlidesRecheck.disabled = false;
      elements.btnSlidesSample.disabled = false;
      reviewAction.disabled = false;
      if (!loaded && version === slideVersion) setReviewAction(previousReady);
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
      elements.slidesTemplateSelect.value = body.path;
      requireReview();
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
          : body.detail || "Could not save slide settings.";
        setSlidesBanner(elements.slideConfigFeedback, msg, "error");
        return;
      }
      requireReview();
      populateSlideConfigForm(body);
      setSlidesBanner(elements.slideConfigFeedback, "Slide settings saved.", "success");
      showToast("Slide settings saved.", "ok");
    } catch (_err) {
      setSlidesBanner(elements.slideConfigFeedback, "Could not save slide settings.", "error");
    } finally {
      elements.btnSaveSlideConfig.disabled = false;
    }
  }

  async function handleSaveCorrections() {
    setSlidesBanner(elements.slidesCorrectionsFeedback, "", "");
    if (editedSlides && !globalThis.confirm("Save corrections and reset the edited preview?")) return;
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
    if (!allowReplacement("Clear this service?")) return;
    invalidateSlides();
    elements.slidesDeckName.value = elements.slidesDeckName.defaultValue;
    elements.slidesRawText.value = "";
    scripturePrep.clear();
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
    document.getElementById("choose-form").addEventListener("submit", findChoices);
    choiceQuery.addEventListener("input", () => {
      choiceVersion++;
      document.getElementById("choices").replaceChildren();
      document.getElementById("choose-info").textContent = "Press Enter to search.";
    });
    unfinished.addEventListener("click", () => {
      setlistItems.forEach(item => { item.checked = allowedRow(item) && setlistResultMap[item.id]?.status !== "done"; });
      renderSetlistChecklist();
    });
    elements.setlistRaw.addEventListener("input", () => {
      finishParsing();
      setSetlistError(setlistItems.length && elements.setlistRaw.value.trim() !== parsedMessage
        ? "Message changed. Review again to replace the checklist, or undo to keep it." : "");
    });
    elements.btnSetlistParse.addEventListener("click", handleParseSetlist);
    elements.btnSetlistClear.addEventListener("click", handleClearSetlist);
    elements.btnSetlistSelectAll.addEventListener("click", () => {
      setlistItems.forEach((i) => {
        i.checked = allowedRow(i);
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
      if (!allowReplacement("Load the sample?")) return;
      invalidateSlides();

      scripturePrep.clear();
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
    languageFilter.addEventListener("change", filterResults);
    document.getElementById("close-results").addEventListener("click", () => {
      renderLyricResults([]);
      elements.lyricsQueryInput.focus();
    });
    elements.lyricsQueryInput.addEventListener("input", () => {
      searchVersion++;
      renderLyricResults([]);
      elements.lyricsEmptyBridge.classList.add("hidden");
    });
    online.addEventListener("click", handleLyricsSearch);
    vaultOnly.addEventListener("change", () => {
      for (const item of setlistItems) if (!allowedRow(item)) item.checked = false;
      setSetlistError("");
      renderSetlistChecklist();
    });
    serviceDate.addEventListener("input", () => {
      serviceISO = "";
      editedSlides = true;
      for (const group of groups) {
        for (const slide of group.slides) if (slide.type === "title") slide.date = serviceDate.value;
      }
      dateEvidence.textContent = "Choose Check edits to verify this date.";
      confirmRow.hidden = true;
      requireReview();
      updateFileHint();
    });
    confirmDate.addEventListener("change", () => {
      if (reviewAction.disabled) return;
      setReviewAction(templateChecked);
      if (elements.slidesWarningsBox.classList.contains("all-clear")) {
        elements.slidesWarningsBox.textContent = elements.btnSlidesGenerate.disabled
          ? "Check the date and selected slides before building." : "Slides checked. Ready to build your PowerPoint.";
      }
    });
    for (const field of [serviceName, elements.slidesDeckName, elements.slideCfgSplitDecks]) {
      field.addEventListener("input", () => {
        editedSlides = true;
        elements.slidesOutputBox.classList.add("hidden");
        updateFileHint();
      });
    }
    elements.slidesRawText.addEventListener("input", () => {
      scripturePrep.sourceChanged(elements.slidesRawText.value);
      requireReview();
    });
    document.getElementById("find-scriptures").addEventListener("click", () => {
      if (!elements.slidesRawText.value.trim()) {
        elements.slidesRawText.focus();
        showToast("Paste a bulletin or upload a PDF first.", "warning");
        return;
      }
      void scripturePrep.scan(elements.slidesRawText.value, true);
      scripturePrep.card.scrollIntoView({block:"start"});
    });
    elements.slidesTemplateSelect.addEventListener("change", requireReview);
    elements.slidesPreviewGrid.addEventListener("input", event => {
      editedSlides = true;
      event.target.closest(".deck-slide-card").classList.remove("needs-check");
      requireReview();
    });
    restoreBulletin.addEventListener("click", () => {
      if (!globalThis.confirm("Discard changes to the bulletin text and restore your previous slide edits?")) return;
      elements.slidesRawText.value = previewSource;
      void scripturePrep.scan(previewSource);
      requireReview();
      elements.slidesPreviewCard.scrollIntoView({block:"start"});
    });
    document.getElementById("back-to-bulletin").addEventListener("click", () => elements.slidesRawText.focus());
    reviewAction.addEventListener("click", () => {
      if (elements.btnSlidesGenerate.disabled) elements.btnSlidesRecheck.click();
      else elements.btnSlidesGenerate.click();
    });
    for (const input of [elements.lyricsRaw, elements.lyricsTitle, elements.lyricsArtist, elements.lyricsLanguage]) {
      input.addEventListener("input", () => {
        markSong(true);
        setLyricsBanner(elements.lyricsActionFeedback, "", "");
      });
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
    elements.btnLyricsCopy.addEventListener("click", () => runSongAction(handleCopyForEasyWorship));
    elements.btnLyricsExport.addEventListener("click", () => runSongAction(() => storeSong({exporting:true})));
    elements.btnLyricsSave.addEventListener("click", () => runSongAction(storeSong));

    // Tab 2 Media events
    document.getElementById("reset-trim").addEventListener("click", () => {
      resetTrim();
      elements.mediaStart.focus();
    });
    for (const input of [elements.mediaStart, elements.mediaEnd]) input.addEventListener("input", renderTrim);
    elements.mediaQueryInput.addEventListener("input", () => {
      mediaLookupVersion++;
      elements.btnMediaLookup.disabled = false;
      setMediaError("");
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
