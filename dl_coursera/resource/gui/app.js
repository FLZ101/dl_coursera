(function () {
  'use strict';

  var tokenMeta = document.querySelector('meta[name="api-token"]');
  var token = tokenMeta ? tokenMeta.getAttribute('content') : '';

  var els = {
    form: document.getElementById('job-form'),
    fields: document.getElementById('form-fields'),
    cookiesFile: document.getElementById('cookies-file'),
    cookiesUpload: document.getElementById('cookies-upload'),
    cookiesStatus: document.getElementById('cookies-status'),
    cookiesHelp: document.getElementById('cookies-help'),
    slug: document.getElementById('slug'),
    outdir: document.getElementById('outdir'),
    subtitleList: document.getElementById('subtitle-list'),
    subtitleCustom: document.getElementById('subtitles-custom'),
    subtitlesHelp: document.getElementById('subtitles-help'),
    includeQuiz: document.getElementById('include-quiz'),
    quizWarning: document.getElementById('quiz-warning'),
    forceDownload: document.getElementById('force-download'),
    startBtn: document.getElementById('start-btn'),
    cancelBtn: document.getElementById('cancel-btn'),
    quitBtn: document.getElementById('quit-btn'),
    themeToggle: document.getElementById('theme-toggle'),
    languageSelect: document.getElementById('language-select'),
    statusPill: document.getElementById('status-pill'),
    statusText: document.getElementById('status-text'),
    elapsed: document.getElementById('elapsed'),
    idleCard: document.getElementById('idle-card'),
    activeView: document.getElementById('active-view'),
    crawlProgress: document.getElementById('crawl-progress'),
    crawlText: document.getElementById('crawl-text'),
    downloadProgress: document.getElementById('download-progress'),
    downloadText: document.getElementById('download-text'),
    currentActivity: document.getElementById('current-activity'),
    resultCard: document.getElementById('result-card'),
    resultTitle: document.getElementById('result-title'),
    resultDetail: document.getElementById('result-detail'),
    resultHint: document.getElementById('result-hint'),
    resultSummary: document.getElementById('result-summary'),
    summaryCounts: document.getElementById('summary-counts'),
    outputPath: document.getElementById('output-path'),
    copyPathBtn: document.getElementById('copy-path-btn'),
    openFolderBtn: document.getElementById('open-folder-btn'),
    failedList: document.getElementById('failed-list'),
    troubleshootingLink: document.getElementById('troubleshooting-link'),
    logPane: document.getElementById('log-pane'),
    autoScroll: document.getElementById('auto-scroll'),
    connectionBanner: document.getElementById('connection-banner'),
  };

  var THEME_STORAGE_KEY = 'dl_coursera_theme';
  var LANGUAGE_STORAGE_KEY = 'dl_coursera_language';
  var uploadFile = null;
  var sharedMessages = {};
  var i18nStrings = {};
  var currentLanguage = 'en';
  var languagesRendered = false;
  var lastView = null;
  var pollTimer = null;
  var missingPollCount = 0;
  var lastState = 'idle';
  var prefsLoaded = false;

  function normalizeLanguage(value) {
    if (!value) {
      return null;
    }
    var text = String(value).toLowerCase().replace('_', '-');
    if (text.indexOf('zh') === 0) {
      return 'zh-CN';
    }
    if (text.indexOf('en') === 0) {
      return 'en';
    }
    return null;
  }

  function getSavedLanguage() {
    try {
      var value = window.localStorage.getItem(LANGUAGE_STORAGE_KEY);
      if (value) {
        return normalizeLanguage(value) || value;
      }
    } catch (err) {
      return null;
    }
    return null;
  }

  function detectLanguage() {
    var saved = getSavedLanguage();
    if (saved) {
      return saved;
    }
    var candidates = [];
    if (navigator.languages && navigator.languages.length) {
      candidates = Array.from(navigator.languages);
    } else if (navigator.language) {
      candidates = [navigator.language];
    }
    for (var i = 0; i < candidates.length; i += 1) {
      var normalized = normalizeLanguage(candidates[i]);
      if (normalized) {
        return normalized;
      }
    }
    return 'en';
  }

  function t(key, vars) {
    var template = Object.prototype.hasOwnProperty.call(i18nStrings, key)
      ? i18nStrings[key]
      : key;
    if (!vars) {
      return template;
    }
    return template.replace(/\{(\w+)\}/g, function (match, name) {
      if (Object.prototype.hasOwnProperty.call(vars, name)) {
        return String(vars[name]);
      }
      return match;
    });
  }

  function applyStaticTranslations() {
    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      var key = el.getAttribute('data-i18n');
      if (Object.prototype.hasOwnProperty.call(i18nStrings, key)) {
        el.textContent = t(key);
      }
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(function (el) {
      var key = el.getAttribute('data-i18n-placeholder');
      if (Object.prototype.hasOwnProperty.call(i18nStrings, key)) {
        el.setAttribute('placeholder', t(key));
      }
    });
  }

  function getSavedTheme() {
    try {
      var value = window.localStorage.getItem(THEME_STORAGE_KEY);
      if (value === 'light' || value === 'dark') {
        return value;
      }
    } catch (err) {
      return null;
    }
    return null;
  }

  function systemTheme() {
    if (
      window.matchMedia &&
      window.matchMedia('(prefers-color-scheme: dark)').matches
    ) {
      return 'dark';
    }
    return 'light';
  }

  function themeToggleLabel(nextTheme) {
    var key = nextTheme === 'dark' ? 'theme.to_dark' : 'theme.to_light';
    var label = t(key);
    if (label === key) {
      return nextTheme === 'dark' ? 'Dark mode' : 'Light mode';
    }
    return label;
  }

  function applyTheme(theme, persist) {
    document.documentElement.setAttribute('data-theme', theme);
    if (persist) {
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, theme);
      } catch (err) {
        // Ignore storage failures (private browsing, etc.).
      }
    }
    if (els.themeToggle) {
      var next = theme === 'dark' ? 'light' : 'dark';
      var label = themeToggleLabel(next);
      els.themeToggle.textContent = label;
      els.themeToggle.setAttribute('aria-label', label);
    }
  }

  function initTheme() {
    applyTheme(getSavedTheme() || systemTheme(), false);
    if (window.matchMedia) {
      var media = window.matchMedia('(prefers-color-scheme: dark)');
      if (media.addEventListener) {
        media.addEventListener('change', function (event) {
          if (!getSavedTheme()) {
            applyTheme(event.matches ? 'dark' : 'light', false);
          }
        });
      }
    }
  }

  function handleThemeToggle() {
    var current = document.documentElement.getAttribute('data-theme');
    applyTheme(current === 'dark' ? 'light' : 'dark', true);
  }

  function applyI18nData(data) {
    if (!data || !data.i18n) {
      return;
    }
    var i18n = data.i18n;
    currentLanguage = i18n.language || currentLanguage;
    i18nStrings = i18n.strings || {};
    document.documentElement.lang = currentLanguage;

    if (els.languageSelect) {
      var options =
        Array.isArray(i18n.languages) && i18n.languages.length
          ? i18n.languages
          : [
              { code: 'en', label: 'English' },
              { code: 'zh-CN', label: '简体中文' },
            ];
      els.languageSelect.innerHTML = '';
      options.forEach(function (item) {
        var option = document.createElement('option');
        option.value = item.code;
        option.textContent = item.label;
        els.languageSelect.appendChild(option);
      });
      els.languageSelect.value = currentLanguage;
      if (!els.languageSelect.value && options.length) {
        els.languageSelect.value = options[0].code;
      }
      els.languageSelect.setAttribute('aria-label', t('language_label'));
    }

    sharedMessages = {
      quiz_warning: t('quiz_warning'),
      quiz_confirm: t('quiz_confirm'),
      subtitles_help: t('subtitles_help'),
      cookies_help: t('cookies_help'),
      troubleshooting_url: t('troubleshooting_url'),
    };

    applyStaticTranslations();
    applyTheme(
      document.documentElement.getAttribute('data-theme') || systemTheme(),
      false
    );
    updateLanguageLabels();
    updateQuizWarning();
    updateCookiesStatus();
    if (sharedMessages.troubleshooting_url) {
      els.troubleshootingLink.href = sharedMessages.troubleshooting_url;
    }
    if (lastView) {
      renderView(lastView);
    }
  }

  function api(path, options) {
    options = options || {};
    var headers = options.headers || {};
    headers['X-API-Token'] = token;
    if (options.body !== undefined) {
      headers['Content-Type'] = 'application/json';
    }
    options.headers = headers;
    return fetch(path, options).then(function (response) {
      return response
        .json()
        .catch(function () {
          return { ok: false, error: 'Invalid server response' };
        })
        .then(function (data) {
          data.httpStatus = response.status;
          return data;
        });
    });
  }

  function setText(el, text) {
    if (el) {
      el.textContent = text || '';
    }
  }

  function clearFieldErrors() {
    document.querySelectorAll('.field-error').forEach(function (el) {
      el.textContent = '';
    });
    document.querySelectorAll('input[type="text"]').forEach(function (el) {
      el.classList.remove('invalid');
    });
  }

  function showFieldErrors(errors) {
    clearFieldErrors();
    if (!errors) {
      return;
    }
    Object.keys(errors).forEach(function (field) {
      var errorEl = document.getElementById('error-' + field);
      if (errorEl) {
        errorEl.textContent = errors[field];
      }
      var inputEl = document.getElementById(fieldInputId(field));
      if (inputEl) {
        inputEl.classList.add('invalid');
      }
    });
    var first = Object.keys(errors)[0];
    if (first) {
      var inputEl = document.getElementById(fieldInputId(first));
      if (inputEl) {
        inputEl.focus();
      }
    }
  }

  function fieldInputId(field) {
    if (field === 'cookies_file') {
      return 'cookies-file';
    }
    if (field === 'subtitle_langs') {
      return 'subtitles-custom';
    }
    return field;
  }

  function languageName(code, fallback) {
    var key = 'language.' + code;
    var value = t(key);
    return value === key ? fallback || code : value;
  }

  function renderLanguageList(languages) {
    if (languagesRendered || !Array.isArray(languages)) {
      return;
    }
    languagesRendered = true;
    languages.forEach(function (lang) {
      var label = document.createElement('label');
      label.className = 'lang-row';
      label.dataset.fallbackName = lang.name || lang.code;
      var displayName = languageName(lang.code, lang.name);
      label.title = displayName + ' (' + lang.code + ')';
      var input = document.createElement('input');
      input.type = 'checkbox';
      input.value = lang.code;
      var nameSpan = document.createElement('span');
      nameSpan.className = 'lang-name';
      nameSpan.textContent = displayName;
      var codeEl = document.createElement('small');
      codeEl.className = 'lang-code';
      codeEl.textContent = lang.code;
      label.appendChild(input);
      label.appendChild(nameSpan);
      label.appendChild(codeEl);
      els.subtitleList.appendChild(label);
    });
  }

  function updateLanguageLabels() {
    els.subtitleList
      .querySelectorAll('.lang-row')
      .forEach(function (row) {
        var input = row.querySelector('input[type="checkbox"]');
        if (!input) {
          return;
        }
        var code = input.value;
        var fallback = row.dataset.fallbackName || code;
        var displayName = languageName(code, fallback);
        var nameEl = row.querySelector('.lang-name');
        if (nameEl) {
          nameEl.textContent = displayName;
        }
        row.title = displayName + ' (' + code + ')';
      });
  }

  function setSubtitleSelection(codes) {
    if (!Array.isArray(codes)) {
      return;
    }
    var inputs = Array.from(
      els.subtitleList.querySelectorAll('input[type="checkbox"]')
    );
    var byLower = {};
    inputs.forEach(function (input) {
      input.checked = false;
      byLower[input.value.toLowerCase()] = input;
    });
    var custom = [];
    codes.forEach(function (code) {
      var input = byLower[String(code).toLowerCase()];
      if (input) {
        input.checked = true;
      } else {
        custom.push(code);
      }
    });
    if (custom.length) {
      els.subtitleCustom.value = custom.join(', ');
    }
  }

  function collectSubtitleText() {
    var selected = Array.from(
      els.subtitleList.querySelectorAll('input[type="checkbox"]:checked')
    ).map(function (input) {
      return input.value;
    });
    var custom = els.subtitleCustom.value.trim();
    if (custom) {
      selected.push(custom);
    }
    return selected.join(',');
  }

  function selectedMode() {
    var checked = document.querySelector('input[name="mode"]:checked');
    return checked ? checked.value : 'course';
  }

  function setSelectedMode(isSpec) {
    var value = isSpec ? 'spec' : 'course';
    var input = document.querySelector('input[name="mode"][value="' + value + '"]');
    if (input) {
      input.checked = true;
    }
  }

  function updateQuizWarning() {
    var show = els.includeQuiz.checked;
    els.quizWarning.hidden = !show;
    if (show) {
      setText(
        els.quizWarning,
        sharedMessages.quiz_warning || t('quiz_warning')
      );
    }
  }

  function updateCookiesStatus() {
    if (uploadFile) {
      setText(
        els.cookiesStatus,
        t('cookies_status_upload', { name: uploadFile.name })
      );
    } else if (els.cookiesFile.value.trim()) {
      setText(
        els.cookiesStatus,
        t('cookies_status_path', { path: els.cookiesFile.value.trim() })
      );
    } else {
      setText(els.cookiesStatus, t('cookies_status_none'));
    }
  }

  function readFileBase64(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () {
        var result = String(reader.result || '');
        var idx = result.indexOf(',');
        resolve(idx >= 0 ? result.slice(idx + 1) : result);
      };
      reader.onerror = function () {
        reject(reader.error || new Error('Failed to read file'));
      };
      reader.readAsDataURL(file);
    });
  }

  function loadPrefs(language) {
    var query = '?lang=' + encodeURIComponent(language || currentLanguage);
    return api('/api/prefs' + query)
      .then(function (data) {
        if (!data.ok) {
          return;
        }
        applyI18nData(data);
        renderLanguageList(data.languages || []);
        if (!prefsLoaded) {
          prefsLoaded = true;
          var prefs = data.prefs || {};
          if (!els.outdir.value) {
            els.outdir.value =
              prefs.outdir || (data.defaults && data.defaults.outdir) || '';
          }
          if (!els.slug.value && prefs.slug) {
            els.slug.value = prefs.slug;
          }
          if (prefs.is_spec !== undefined) {
            setSelectedMode(Boolean(prefs.is_spec));
          }
          if (Array.isArray(prefs.subtitle_langs)) {
            setSubtitleSelection(prefs.subtitle_langs);
          }
        }
      })
      .catch(function () {});
  }

  function handleLanguageChange() {
    var lang = els.languageSelect.value;
    currentLanguage = lang;
    try {
      window.localStorage.setItem(LANGUAGE_STORAGE_KEY, lang);
    } catch (err) {
      // Ignore storage failures.
    }
    clearFieldErrors();
    loadPrefs(lang);
  }

  function setFormDisabled(disabled) {
    els.fields.disabled = disabled;
    els.startBtn.disabled = disabled;
    els.fields.querySelectorAll('input, button').forEach(function (el) {
      el.disabled = disabled;
    });
  }

  function renderSummary(view) {
    var summary = view.summary;
    if (!summary) {
      els.resultSummary.hidden = true;
      return;
    }
    els.resultSummary.hidden = false;
    setText(
      els.summaryCounts,
      t('summary.completed', {
        completed: summary.completed_downloads,
        total: summary.total_downloads,
        elapsed: summary.elapsed_text,
      })
    );
    setText(els.outputPath, summary.output_dir || '');
    els.failedList.innerHTML = '';
    (summary.failed_downloads || []).forEach(function (failure) {
      var li = document.createElement('li');
      li.textContent =
        failure.filename || failure.url || t('failure.unknown');
      if (failure.url && failure.filename) {
        li.title = failure.url;
      }
      els.failedList.appendChild(li);
    });
  }

  function renderView(view) {
    lastView = view;
    var state = view.state || 'idle';
    var running = state === 'running';

    var pillKey =
      'status.pill.' +
      (running
        ? view.phase === 'downloading'
          ? 'downloading'
          : 'crawling'
        : state);
    var pillText = t(pillKey);
    if (pillText === pillKey) {
      pillText = view.status_label || '';
    }
    setText(els.statusPill, pillText);
    els.statusPill.className = 'pill state-' + state;
    setText(els.elapsed, view.elapsed_text || '00:00');

    if (running) {
      setText(
        els.statusText,
        view.phase === 'downloading'
          ? t('status.downloading')
          : t('status.crawling')
      );
    } else if (state === 'done') {
      setText(els.statusText, t('status.done'));
    } else if (state === 'failed') {
      setText(els.statusText, t('status.failed'));
    } else if (state === 'cancelled') {
      setText(els.statusText, t('status.cancelled'));
    } else {
      setText(els.statusText, t('status.ready'));
    }

    els.idleCard.hidden = state !== 'idle';
    els.activeView.hidden = !running;

    var crawlPercent = view.crawl_total
      ? Math.min(100, Math.round((100 * view.crawl_done) / view.crawl_total))
      : 0;
    els.crawlProgress.value = crawlPercent;
    setText(els.crawlText, view.crawl_progress_text || '0 / 0');
    els.downloadProgress.value = view.download_percent || 0;
    setText(els.downloadText, view.download_progress_text || '0 / 0');
    setText(els.currentActivity, view.current_activity || '—');

    if (running) {
      els.resultCard.hidden = true;
    } else if (state === 'done' || state === 'failed' || state === 'cancelled') {
      els.resultCard.hidden = false;
      els.resultCard.className = 'result-card result-' + state;
      if (state === 'done') {
        setText(els.resultTitle, t('result.done_title'));
        setText(els.resultDetail, t('result.done_detail'));
        setText(els.resultHint, '');
        els.troubleshootingLink.parentElement.hidden = true;
      } else {
        var error = view.error || {};
        setText(
          els.resultTitle,
          state === 'cancelled'
            ? t('result.cancelled_title')
            : error.title || t('result.failed_title')
        );
        setText(els.resultDetail, error.detail || '');
        setText(els.resultHint, error.hint || '');
        els.troubleshootingLink.parentElement.hidden = state !== 'failed';
      }
      renderSummary(view);
    } else {
      els.resultCard.hidden = true;
    }

    var logText = (view.logs || []).join('\n');
    if (els.logPane.textContent !== logText) {
      els.logPane.textContent = logText;
      if (els.autoScroll.checked) {
        els.logPane.scrollTop = els.logPane.scrollHeight;
      }
    }

    lastState = state;
    setFormDisabled(running);
    els.cancelBtn.disabled = !view.can_cancel;
  }

  function poll() {
    if (pollTimer) {
      clearTimeout(pollTimer);
    }
    api('/api/status')
      .then(function (data) {
        missingPollCount = 0;
        els.connectionBanner.hidden = true;
        if (data.ok && data.view) {
          renderView(data.view);
        } else {
          missingPollCount += 1;
        }
      })
      .catch(function () {
        missingPollCount += 1;
        if (missingPollCount >= 2) {
          els.connectionBanner.hidden = false;
        }
      })
      .then(function () {
        var delay = lastState === 'running' ? 500 : 2000;
        pollTimer = setTimeout(poll, delay);
      });
  }

  function handleSubmit(event) {
    event.preventDefault();
    clearFieldErrors();

    if (els.includeQuiz.checked) {
      var message = sharedMessages.quiz_confirm || t('quiz_confirm');
      if (!window.confirm(message)) {
        return;
      }
    }

    var payload = {
      cookies_file: uploadFile ? '' : els.cookiesFile.value.trim(),
      slug: els.slug.value.trim(),
      outdir: els.outdir.value.trim(),
      is_spec: selectedMode() === 'spec',
      include_quiz: els.includeQuiz.checked,
      subtitle_langs_text: collectSubtitleText(),
      force: els.forceDownload.checked,
      lang: currentLanguage,
    };

    var uploadPromise = uploadFile
      ? readFileBase64(uploadFile).then(function (b64) {
          payload.cookies_content_base64 = b64;
          payload.cookies_filename = uploadFile.name;
        })
      : Promise.resolve();

    els.startBtn.disabled = true;
    uploadPromise
      .then(function () {
        return api('/api/start', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
      })
      .then(function (data) {
        if (!data.ok) {
          if (data.errors) {
            showFieldErrors(data.errors);
            setText(els.statusText, t('status.fix_fields'));
          } else {
            setText(
              els.statusText,
              data.error || t('status.could_not_start')
            );
          }
          els.startBtn.disabled = false;
          return;
        }
        poll();
      })
      .catch(function () {
        setText(els.statusText, t('status.local_server_unreachable'));
        els.startBtn.disabled = false;
      });
  }

  function handleCancel() {
    els.cancelBtn.disabled = true;
    setText(els.statusText, t('status.canceling'));
    api('/api/cancel', { method: 'POST', body: '{}' }).catch(function () {});
  }

  function handleQuit() {
    api('/api/shutdown', { method: 'POST', body: '{}' })
      .catch(function () {})
      .then(function () {
        els.connectionBanner.hidden = false;
        els.connectionBanner.textContent = t('server_stopped');
        window.close();
      });
  }

  function handleCopyPath() {
    var text = els.outputPath.textContent || '';
    if (!text) {
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(function () {});
    }
  }

  function handleOpenFolder() {
    api('/api/open-folder', { method: 'POST', body: '{}' })
      .then(function (data) {
        if (!data.ok) {
          setText(
            els.resultHint,
            data.error || t('could_not_open_folder')
          );
        }
      })
      .catch(function () {
        setText(els.resultHint, t('could_not_open_folder'));
      });
  }

  els.cookiesFile.addEventListener('input', function () {
    uploadFile = null;
    els.cookiesUpload.value = '';
    updateCookiesStatus();
  });

  els.cookiesUpload.addEventListener('change', function () {
    var file = els.cookiesUpload.files && els.cookiesUpload.files[0];
    uploadFile = file || null;
    if (uploadFile) {
      els.cookiesFile.value = '';
    }
    updateCookiesStatus();
  });

  els.subtitleList.addEventListener('change', function () {
    var errorEl = document.getElementById('error-subtitle_langs');
    if (errorEl) {
      errorEl.textContent = '';
    }
    els.subtitleCustom.classList.remove('invalid');
  });
  els.subtitleCustom.addEventListener('input', function () {
    var errorEl = document.getElementById('error-subtitle_langs');
    if (errorEl) {
      errorEl.textContent = '';
    }
    els.subtitleCustom.classList.remove('invalid');
  });
  els.themeToggle.addEventListener('click', handleThemeToggle);
  if (els.languageSelect) {
    els.languageSelect.addEventListener('change', handleLanguageChange);
  }
  els.includeQuiz.addEventListener('change', updateQuizWarning);
  els.form.addEventListener('submit', handleSubmit);
  els.cancelBtn.addEventListener('click', handleCancel);
  els.quitBtn.addEventListener('click', handleQuit);
  els.copyPathBtn.addEventListener('click', handleCopyPath);
  els.openFolderBtn.addEventListener('click', handleOpenFolder);

  initTheme();
  currentLanguage = detectLanguage();
  if (els.languageSelect) {
    els.languageSelect.value = currentLanguage;
  }
  updateCookiesStatus();
  loadPrefs(currentLanguage).then(function () {
    poll();
  });
})();
