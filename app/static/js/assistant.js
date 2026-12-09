(function () {
  var pageRoot = document.querySelector("[data-ask-page]");
  var panel = document.getElementById("ask-panel");
  if (!panel && !pageRoot) return;

  var log = pageRoot
    ? document.getElementById("ask-page-thread")
    : document.getElementById("ask-log");
  var form = pageRoot
    ? document.getElementById("ask-page-form")
    : document.getElementById("ask-form");
  var input = pageRoot
    ? document.getElementById("ask-page-input")
    : document.getElementById("ask-input");
  var send = pageRoot
    ? document.getElementById("ask-page-send")
    : document.getElementById("ask-send");
  var mic = pageRoot
    ? document.getElementById("ask-page-mic")
    : document.getElementById("ask-mic");
  var micStatus = pageRoot
    ? document.getElementById("ask-page-mic-status")
    : document.getElementById("ask-mic-status");
  var statusBox = pageRoot
    ? document.getElementById("ask-page-status")
    : document.getElementById("ask-status");
  var suggestBox = pageRoot
    ? document.getElementById("ask-page-suggestions")
    : document.getElementById("ask-suggestions");
  var charCount = pageRoot
    ? document.getElementById("ask-page-char-count")
    : document.getElementById("ask-char-count");
  var opener = null;
  var history = [];
  var welcome = "";
  var recognition = null;
  var listening = false;
  var busy = false;
  var abortCtrl = null;
  var slowTimer = null;
  var thinkingNode = null;
  var screenContext = null;
  var STORAGE_KEY = "vigia-ask-history";

  function t(key) {
    return window.PG && PG.t ? PG.t("ask." + key) : "";
  }

  function csrf() {
    var match = document.cookie.match(/(?:^|; )csrf_token=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  function assistantStatus() {
    var node = document.getElementById("vigia-assistant-status");
    if (!node) return "listo";
    try {
      return JSON.parse(node.textContent || "{}").status || "listo";
    } catch (e) {
      return "listo";
    }
  }

  function openPanel(from) {
    if (!panel) {
      window.location.href = "/preguntar";
      return;
    }
    opener = from || document.activeElement;
    panel.hidden = false;
    ensureWelcome();
    if (input) input.focus();
  }

  function closePanel() {
    if (!panel) return;
    stopMic();
    stopRequest();
    panel.hidden = true;
    if (opener && opener.focus) opener.focus();
  }

  function bindOpeners() {
    document.querySelectorAll("[data-ask-open]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var ctx = btn.getAttribute("data-ask-context");
        if (ctx) {
          try { screenContext = JSON.parse(ctx); } catch (e) { screenContext = null; }
        }
        var pre = btn.getAttribute("data-ask-prefill");
        openPanel(btn);
        if (pre && input) input.value = pre;
      });
    });
    if (panel) {
      var closer = panel.querySelector("[data-ask-close]");
      if (closer) closer.addEventListener("click", closePanel);
      var expand = panel.querySelector("[data-ask-expand]");
      if (expand) {
        expand.addEventListener("click", function () {
          saveHistory();
          window.location.href = "/preguntar";
        });
      }
      var fresh = panel.querySelector("[data-ask-new]");
      if (fresh) {
        fresh.addEventListener("click", function () {
          history = [];
          saveHistory();
          if (log) log.innerHTML = "";
          ensureWelcome();
        });
      }
    }
  }

  document.addEventListener("keydown", function (event) {
    if ((event.ctrlKey || event.metaKey) && (event.key === "k" || event.key === "K")) {
      if (!panel) return;
      event.preventDefault();
      openPanel(document.getElementById("ask-open"));
    }
  });

  function appendMsg(role, bodyEl) {
    var node = document.createElement("div");
    node.className = "ask-msg" + (role === "user" ? " ask-msg--user" : " ask-msg--assistant");
    node.appendChild(bodyEl);
    log.appendChild(node);
    log.scrollTop = log.scrollHeight;
    return node;
  }

  function addPlain(role, text) {
    var body = document.createElement("div");
    body.className = "ask-msg__body";
    if (role === "assistant") renderMarkdown(body, text || "");
    else body.textContent = text || "";
    return appendMsg(role, body);
  }

  function renderMarkdown(container, text) {
    var lines = String(text || "").split(/\r?\n/);
    var list = null;
    function closeList() {
      if (list) {
        container.appendChild(list);
        list = null;
      }
    }
    function inlineMarkdown(parent, piece) {
      var re = /(\*\*[^*]+\*\*|\*[^*]+\*|_[^_]+_|\[[^\]]+\]\([^)]+\))/g;
      var last = 0;
      var m;
      while ((m = re.exec(piece))) {
        if (m.index > last) parent.appendChild(document.createTextNode(piece.slice(last, m.index)));
        var token = m[0];
        if (token.indexOf("**") === 0) {
          var strong = document.createElement("strong");
          strong.textContent = token.slice(2, -2);
          parent.appendChild(strong);
        } else if (token.indexOf("*") === 0 || token.indexOf("_") === 0) {
          var em = document.createElement("em");
          em.textContent = token.slice(1, -1);
          parent.appendChild(em);
        } else if (token.indexOf("[") === 0) {
          var label = token.slice(1, token.indexOf("]"));
          var url = token.slice(token.indexOf("(") + 1, -1);
          if (url.indexOf("/") === 0) {
            var a = document.createElement("a");
            a.href = url;
            a.textContent = label;
            parent.appendChild(a);
          } else parent.appendChild(document.createTextNode(label));
        }
        last = m.index + token.length;
      }
      if (last < piece.length) parent.appendChild(document.createTextNode(piece.slice(last)));
    }
    lines.forEach(function (line) {
      var trimmed = line.trim();
      if (!trimmed) {
        closeList();
        return;
      }
      if (/^[-*]\s+/.test(trimmed)) {
        if (!list) list = document.createElement("ul");
        var li = document.createElement("li");
        inlineMarkdown(li, trimmed.replace(/^[-*]\s+/, ""));
        list.appendChild(li);
        return;
      }
      closeList();
      var p = document.createElement("p");
      inlineMarkdown(p, trimmed);
      container.appendChild(p);
    });
    closeList();
  }

  function showThinking() {
    stopThinking();
    var body = document.createElement("div");
    body.className = "ask-msg__body ask-thinking";
    body.setAttribute("aria-live", "polite");
    var label = document.createElement("span");
    label.className = "ask-thinking__label";
    label.textContent = t("thinking") || "Pensando…";
    var dots = document.createElement("span");
    dots.className = "ask-thinking__dots";
    dots.setAttribute("aria-hidden", "true");
    dots.textContent = "…";
    var stop = document.createElement("button");
    stop.type = "button";
    stop.className = "btn btn-light border btn-sm ask-thinking__stop";
    stop.textContent = t("stop") || "Detener";
    stop.addEventListener("click", stopRequest);
    body.appendChild(label);
    body.appendChild(dots);
    body.appendChild(stop);
    thinkingNode = appendMsg("assistant", body);
    slowTimer = window.setTimeout(function () {
      if (thinkingNode) {
        var slow = thinkingNode.querySelector(".ask-thinking__label");
        if (slow) slow.textContent = t("thinking_slow") || slow.textContent;
      }
    }, 20000);
  }

  function stopThinking() {
    if (slowTimer) {
      window.clearTimeout(slowTimer);
      slowTimer = null;
    }
    if (thinkingNode) {
      thinkingNode.remove();
      thinkingNode = null;
    }
  }

  function stopRequest() {
    if (abortCtrl) abortCtrl.abort();
    abortCtrl = null;
    stopThinking();
    setBusy(false);
  }

  function addBlocks(blocks) {
    (blocks || []).forEach(function (block) {
      var body = document.createElement("div");
      body.className = "ask-msg__body";
      if (block.type === "chart") {
        var chart = document.createElement("div");
        chart.className = "ask__block";
        chart.setAttribute("data-chart", "assistant");
        chart.setAttribute("data-url", block.data_url);
        body.appendChild(chart);
        if (window.PG && PG.charts && PG.charts.initCharts) PG.charts.initCharts(body);
      } else if (block.type === "table") {
        var table = document.createElement("table");
        table.className = "table table-vigia table-sm";
        var head = document.createElement("tr");
        (block.columns || []).forEach(function (col) {
          var th = document.createElement("th");
          th.textContent = col;
          head.appendChild(th);
        });
        table.appendChild(head);
        (block.rows || []).slice(0, 8).forEach(function (row) {
          var tr = document.createElement("tr");
          row.forEach(function (cell) {
            var td = document.createElement("td");
            td.textContent = cell == null ? "" : String(cell);
            tr.appendChild(td);
          });
          table.appendChild(tr);
        });
        body.appendChild(table);
      } else if (block.type === "report") {
        var link = document.createElement("a");
        link.className = "btn btn-light border btn-sm";
        link.href = block.download_url || "#";
        var fmt = String(block.format || "pdf").toLowerCase();
        link.textContent = block.title || (fmt === "xlsx" ? t("download_xlsx") : t("download_pdf"));
        if (block.download_url && window.PG && PG.download) {
          link.addEventListener("click", function (ev) {
            ev.preventDefault();
            PG.download(block.download_url, link.textContent);
          });
        }
        body.appendChild(link);
      } else if (block.type === "manual") {
        var manual = document.createElement("a");
        manual.href = block.url;
        var rawTitle = block.title || "Manual";
        manual.textContent = rawTitle.indexOf("Ver en la ayuda") === 0
          ? rawTitle
          : (t("manual_link") || "Ver en la ayuda: {title}").replace("{title}", rawTitle);
        body.appendChild(manual);
      } else if (block.type === "link") {
        var a = document.createElement("a");
        a.className = "btn btn-light border btn-sm";
        a.href = block.url;
        a.textContent = block.title || "Abrir";
        body.appendChild(a);
      }
      appendMsg("assistant", body);
    });
    log.scrollTop = log.scrollHeight;
  }

  function addSources(sources, turnId, replyText) {
    if (!sources || !sources.length) return;
    var body = document.createElement("div");
    body.className = "ask-msg__body";
    var details = document.createElement("details");
    details.className = "ask__sources";
    var summary = document.createElement("summary");
    summary.textContent = (t("sources") || "De dónde sale esta respuesta") + " (" + sources.length + ")";
    details.appendChild(summary);
    sources.forEach(function (source) {
      var line = document.createElement("p");
      var label = source.label || source.tool || "";
      line.textContent = label + " · " + source.rows + " filas";
      details.appendChild(line);
    });
  var actions = document.createElement("div");
    actions.className = "ask-msg__actions";
    var useful = document.createElement("span");
    useful.textContent = (t("useful") || "¿Te sirvió?") + " ";
    var yes = document.createElement("button");
    yes.type = "button";
    yes.className = "btn btn-light border btn-sm";
    yes.setAttribute("aria-label", "Me sirvió");
    yes.textContent = t("yes") || "Sí";
    var no = document.createElement("button");
    no.type = "button";
    no.className = "btn btn-light border btn-sm";
    no.setAttribute("aria-label", "No me sirvió");
    no.textContent = t("no") || "No";
    function vote(util) {
      fetch("/api/asistente/" + turnId + "/valoracion", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
        body: JSON.stringify({ util: util })
      });
      actions.textContent = t("thanks") || "Gracias.";
    }
    yes.addEventListener("click", function () { vote(true); });
    no.addEventListener("click", function () { vote(false); });
    actions.appendChild(useful);
    actions.appendChild(yes);
    actions.appendChild(no);
    if (replyText) {
      var copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "btn btn-light border btn-sm";
      copyBtn.textContent = t("copy_reply") || "Copiar respuesta";
      copyBtn.addEventListener("click", function () {
        navigator.clipboard.writeText(replyText);
      });
      actions.appendChild(copyBtn);
      var follow = document.createElement("button");
      follow.type = "button";
      follow.className = "btn btn-light border btn-sm";
      follow.textContent = t("follow_up") || "Hacer otra pregunta sobre esto";
      follow.addEventListener("click", function () {
        if (input) input.value = "Y " + replyText.split(/[.!?]/)[0].trim();
        input.focus();
      });
      actions.appendChild(follow);
    }
    body.appendChild(details);
    body.appendChild(actions);
    appendMsg("assistant", body);
  }

  function renderStatus() {
    if (!statusBox) return;
    var st = assistantStatus();
    if (st === "listo") {
      statusBox.hidden = true;
      statusBox.textContent = "";
      return;
    }
    statusBox.hidden = false;
    var key = st === "sin_clave" ? "no_key" : st === "apagado" ? "off" : "offline";
    statusBox.textContent = t("status." + key) || statusBox.textContent;
  }

  function clearSuggestions() {
    if (suggestBox) suggestBox.innerHTML = "";
  }

  function addSuggestionButtons(items) {
    if (!suggestBox || !items || !items.length) return;
    clearSuggestions();
    items.slice(0, 4).forEach(function (item) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-light border btn-sm";
      btn.textContent = item;
      btn.addEventListener("click", function () { sendMessage(item); });
      suggestBox.appendChild(btn);
    });
  }

  function saveHistory() {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(-20)));
    } catch (e) { /* ignore */ }
  }

  function loadHistory() {
    try {
      var raw = sessionStorage.getItem(STORAGE_KEY);
      if (!raw) return false;
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed) || !parsed.length) return false;
      history = parsed.slice(-20);
      log.innerHTML = "";
      history.forEach(function (msg) {
        addPlain(msg.role, msg.content);
      });
      return true;
    } catch (e) {
      return false;
    }
  }

  function setMicStatus(kind) {
    if (!micStatus) return;
    if (!kind) {
      micStatus.hidden = true;
      micStatus.textContent = "";
      return;
    }
    var msg = micStatus.getAttribute("data-" + kind) || "";
    micStatus.textContent = msg;
    micStatus.hidden = !msg;
  }

  function stopMic() {
    listening = false;
    if (mic) mic.setAttribute("aria-pressed", "false");
    if (recognition) {
      try { recognition.stop(); } catch (err) { /* ignore */ }
    }
    if (micStatus && micStatus.getAttribute("data-listening") === micStatus.textContent) {
      setMicStatus(null);
    }
  }

  function speechEngine() {
    var Ctor = window.SpeechRecognition || window.webkitSpeechRecognition;
    return Ctor ? new Ctor() : null;
  }

  function setBusy(on) {
    busy = on;
    if (send) send.disabled = on;
    if (mic) mic.disabled = on;
  }

  function sendMessage(rawText) {
    var text = (rawText == null && input ? input.value : rawText);
    text = String(text || "").trim();
    if (!text || busy) return;
    clearSuggestions();
    stopMic();
    setMicStatus(null);
    addPlain("user", text);
    history.push({ role: "user", content: text });
    if (history.length > 20) history = history.slice(-20);
    if (input) input.value = "";
    updateCharCount();
    setBusy(true);
    showThinking();
    abortCtrl = new AbortController();
    var payload = { messages: history.slice(-20) };
    if (screenContext) payload.contexto = screenContext;
    fetch("/api/asistente", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
      body: JSON.stringify(payload),
      signal: abortCtrl.signal
    })
      .then(function (res) {
        return res.json().then(function (body) { return { ok: res.ok, status: res.status, body: body }; });
      })
      .then(function (result) {
        stopThinking();
        abortCtrl = null;
        if (result.status === 401) {
          window.location.href = "/ingresar";
          return;
        }
        if (!result.ok) {
          var err = (result.body && result.body.error) || t("offline");
          if (result.status === 429) err = t("rate_limit") || err;
          var errBody = document.createElement("div");
          errBody.className = "ask-msg__body";
          errBody.textContent = err;
          var retry = document.createElement("button");
          retry.type = "button";
          retry.className = "btn btn-light border btn-sm mt-2";
          retry.textContent = t("retry") || "Reintentar";
          retry.addEventListener("click", function () { sendMessage(text); });
          errBody.appendChild(retry);
          appendMsg("assistant", errBody);
          history.pop();
          return;
        }
        addPlain("assistant", result.body.reply || "");
        addBlocks(result.body.blocks);
        addSources(result.body.sources, result.body.turn_id, result.body.reply || "");
        history.push({ role: "assistant", content: result.body.reply || "" });
        saveHistory();
      })
      .catch(function (err) {
        stopThinking();
        abortCtrl = null;
        if (err && err.name === "AbortError") return;
        addPlain("assistant", t("offline"));
        history.pop();
      })
      .finally(function () {
        setBusy(false);
        if (input) input.focus();
      });
  }

  function updateCharCount() {
    if (!charCount || !input) return;
    var n = input.value.length;
    if (n < 1800) {
      charCount.hidden = true;
      return;
    }
    charCount.hidden = false;
    charCount.textContent = n + " / 2000";
  }

  function ensureWelcome() {
    if (!log || log.childElementCount) return;
    if (loadHistory()) return;
    fetch("/api/asistente/sugerencias", { credentials: "same-origin" })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) {
        if (!data || log.childElementCount) return;
        welcome = data.welcome || welcome;
        if (welcome) addPlain("assistant", welcome);
        addSuggestionButtons(data.items || []);
      })
      .catch(function () {
        if (assistantStatus() !== "listo") renderStatus();
      });
  }

  if (mic) {
    mic.addEventListener("click", function () {
      if (busy) return;
      if (listening) {
        stopMic();
        setMicStatus(null);
        return;
      }
      recognition = speechEngine();
      if (!recognition) {
        setMicStatus("unsupported");
        return;
      }
      recognition.lang = "es-CO";
      recognition.interimResults = true;
      recognition.continuous = false;
      recognition.maxAlternatives = 1;
      recognition.onstart = function () {
        listening = true;
        mic.setAttribute("aria-pressed", "true");
        setMicStatus("listening");
      };
      recognition.onerror = function (event) {
        stopMic();
        if (event.error === "not-allowed" || event.error === "service-not-allowed") setMicStatus("denied");
        else if (event.error === "no-speech") setMicStatus("nospeech");
        else setMicStatus("unsupported");
      };
      recognition.onend = function () {
        listening = false;
        if (mic) mic.setAttribute("aria-pressed", "false");
      };
      recognition.onresult = function (event) {
        var transcript = "";
        var finalText = "";
        for (var i = 0; i < event.results.length; i += 1) {
          var piece = event.results[i][0].transcript || "";
          transcript += piece;
          if (event.results[i].isFinal) finalText += piece;
        }
        if (transcript && input) input.value = transcript.trim();
        if (!finalText.trim()) return;
        if (input) input.value = finalText.trim();
        stopMic();
        setMicStatus(null);
        sendMessage(finalText);
      };
      try { recognition.start(); } catch (err) {
        stopMic();
        setMicStatus("unsupported");
      }
    });
  }

  if (input) {
    input.addEventListener("input", updateCharCount);
    input.addEventListener("keydown", function (event) {
      if (event.key !== "Enter" || event.shiftKey) return;
      if (event.isComposing || event.keyCode === 229) return;
      event.preventDefault();
      sendMessage();
    });
  }

  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      sendMessage();
    });
  }

  bindOpeners();
  renderStatus();
  ensureWelcome();
})();