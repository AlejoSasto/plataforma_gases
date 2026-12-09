/* Utilidades compartidas del front: textos, llamadas al servidor, avisos
   emergentes, estados de carga, diálogos y errores (Planes 27.4 y 27.6). */
(function () {
  window.PG = window.PG || {};

  /* ---------- Textos (copy.client_strings) ---------- */
  var strings = null;
  function copyData() {
    if (strings) return strings;
    var node = document.getElementById("vigia-copy");
    try { strings = JSON.parse((node && node.textContent) || "{}"); } catch (e) { strings = {}; }
    return strings;
  }
  PG.t = function (path, vars) {
    var data = copyData();
    var value = String(path).split(".").reduce(function (obj, key) {
      return obj && obj[key] !== undefined ? obj[key] : undefined;
    }, data);
    if (value === undefined) value = data[path];
    if (typeof value !== "string") return "";
    if (vars) {
      value = value.replace(/\{(\w+)\}/g, function (match, key) {
        return vars[key] !== undefined && vars[key] !== null ? String(vars[key]) : match;
      });
    }
    return value;
  };
  function clock(date) {
    return (date || new Date()).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "America/Bogota" });
  }
  PG.clock = clock;

  PG.csrf = function () {
    var m = document.cookie.match(/(?:^|; )csrf_token=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  };

  /* ---------- Llamadas al servidor ---------- */
  /* status 0 = sin conexión. kind: network, session, forbidden, not_found, validation, server. */
  class ApiError extends Error {
    constructor(status, code, message, data) {
      super(message);
      this.name = "ApiError";
      this.status = status || 0;
      this.code = code || String(status || "offline");
      this.kind = this.status === 0 ? "network" : kindFor(this.status);
      this.data = data || null;
    }
  }
  PG.ApiError = ApiError;

  function kindFor(status) {
    if (status === 401) return "session";
    if (status === 403) return "forbidden";
    if (status === 404) return "not_found";
    if (status === 400 || status === 409 || status === 422) return "validation";
    return "server";
  }
  function serverMessage(data) {
    if (!data) return "";
    if (typeof data.message === "string") return data.message;
    if (typeof data.detail === "string") return data.detail;
    return "";
  }

  PG.api = async function (url, options) {
    var opts = Object.assign({ credentials: "same-origin" }, options || {});
    opts.headers = Object.assign({ Accept: "application/json", "X-CSRF-Token": PG.csrf() }, opts.headers || {});
    if (opts.body && typeof opts.body === "object" && !(opts.body instanceof FormData)) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(opts.body);
    }
    var res;
    try {
      res = await fetch(url, opts);
    } catch (e) {
      throw new ApiError(0, "offline", PG.t("errors.offline"));
    }
    var data = null;
    var ct = res.headers.get("content-type") || "";
    if (ct.includes("application/json")) data = await res.json().catch(function () { return null; });
    if (!res.ok) {
      var code = (data && (data.code || data.error)) || String(res.status);
      var own = kindFor(res.status) === "validation" ? serverMessage(data) : "";
      var message = own || PG.t("errors.http_" + res.status) || PG.t("errors.generic");
      throw new ApiError(res.status, code, message, data);
    }
    return data;
  };

  PG.logout = async function () {
    try { await PG.api("/auth/logout", { method: "POST" }); } catch (_) { /* la sesión ya no importa */ }
    window.location.href = "/ingresar";
  };

  /* ---------- Avisos emergentes ---------- */
  /* PG.toast(texto, "ok" | "error") o PG.toast(texto, { variant: "error" }). */
  PG.toast = function (message, options) {
    var opts = typeof options === "string" ? { variant: options } : options || {};
    var host = document.getElementById("toasts");
    var tpl = document.getElementById(opts.variant === "error" ? "tpl-toast-error" : "tpl-toast");
    if (!host || !tpl || !message) return null;
    var el = tpl.content.firstElementChild.cloneNode(true);
    el.querySelector(".toast-body > span").textContent = message;
    host.appendChild(el);
    if (window.bootstrap && bootstrap.Toast) {
      el.addEventListener("hidden.bs.toast", function () { el.remove(); });
      bootstrap.Toast.getOrCreateInstance(el).show();
    } else {
      el.classList.add("show");
      var close = el.querySelector("[data-bs-dismiss='toast']");
      if (close) close.addEventListener("click", function () { el.remove(); });
      window.setTimeout(function () { el.remove(); }, Number(el.getAttribute("data-bs-delay")) || 4000);
    }
    return el;
  };
  var FLASH_KEY = "vigia.flash";
  PG.flashNext = function (message) {
    try { sessionStorage.setItem(FLASH_KEY, message); } catch (e) { /* sin almacenamiento */ }
  };
  function showFlash() {
    var msg = null;
    try { msg = sessionStorage.getItem(FLASH_KEY); sessionStorage.removeItem(FLASH_KEY); } catch (e) { msg = null; }
    if (msg) PG.toast(msg);
    document.querySelectorAll(".toast[data-autoshow]").forEach(function (el) {
      var host = document.getElementById("toasts");
      if (host && el.parentElement !== host) host.appendChild(el);
      if (window.bootstrap && bootstrap.Toast) bootstrap.Toast.getOrCreateInstance(el).show();
      else el.classList.add("show");
    });
  }

  /* ---------- Estado de carga en botones ---------- */
  PG.busy = function (btn, label) {
    if (!btn || btn.classList.contains("is-loading")) return;
    btn.__idleHtml = btn.innerHTML;
    btn.dataset.busy = "1";
    btn.classList.add("is-loading");
    btn.setAttribute("aria-busy", "true");
    if (btn.tagName === "BUTTON") btn.disabled = true;
    else btn.setAttribute("aria-disabled", "true");
    var tpl = document.getElementById("tpl-icon-busy");
    var text = document.createElement("span");
    text.textContent = label || PG.t("busy.loading");
    btn.replaceChildren();
    if (tpl) btn.appendChild(tpl.content.cloneNode(true));
    btn.appendChild(text);
  };
  PG.idle = function (btn) {
    if (!btn || !btn.classList.contains("is-loading")) return;
    if (btn.__idleHtml !== undefined) btn.innerHTML = btn.__idleHtml;
    delete btn.dataset.busy;
    btn.classList.remove("is-loading");
    btn.removeAttribute("aria-busy");
    btn.removeAttribute("aria-disabled");
    if (btn.tagName === "BUTTON") btn.disabled = false;
  };

  function loginUrl() {
    return "/ingresar?vencida=1&next=" + encodeURIComponent(location.pathname + location.search);
  }
  PG.handleError = function (err, title) {
    var e = err || {};
    if (e.kind === "session") {
      PG.toast(PG.t("errors.http_401"), "error");
      window.setTimeout(function () { window.location.href = loginUrl(); }, 1200);
      return;
    }
    var message = e.message || PG.t("errors.generic");
    PG.toast(title ? title + ". " + message : message, "error");
  };

  /* Acción de botón: ocupado, y después éxito o error visible; nunca silencio.
     PG.action(btn, fn, "Mensaje de éxito") o PG.action(btn, fn, { busy, ok, errorTitle }).
     Si falla, muestra el error y lo vuelve a lanzar (err.shown = true). */
  PG.action = async function (btn, fn, options) {
    var opts = typeof options === "string" ? { ok: options } : options || {};
    if (btn && btn.dataset.busy === "1") return undefined;
    PG.busy(btn, opts.busy);
    try {
      var result = await fn();
      if (opts.ok) PG.toast(opts.ok, "ok");
      return result;
    } catch (err) {
      PG.handleError(err, opts.errorTitle);
      if (err && typeof err === "object") err.shown = true;
      throw err;
    } finally {
      PG.idle(btn);
    }
  };

  /* Refresca un fragmento htmx marcado con data-refresh-target="#id". */
  PG.refresh = function (el) {
    var target = el && el.getAttribute("data-refresh-target");
    if (target && window.htmx && document.querySelector(target)) {
      htmx.trigger(target, "refresh");
      return true;
    }
    return false;
  };

  /* ---------- Diálogos ---------- */
  PG.confirm = function (modalOrId) {
    var el = typeof modalOrId === "string" ? document.getElementById(modalOrId) : modalOrId;
    if (!el || !window.bootstrap || !bootstrap.Modal) return Promise.resolve(false);
    return new Promise(function (resolve) {
      var confirmed = false;
      var ok = el.querySelector("[data-modal-confirm]");
      function onOk(event) {
        if (el.__validate && !el.__validate()) { event.preventDefault(); return; }
        confirmed = true;
        bootstrap.Modal.getOrCreateInstance(el).hide();
      }
      function onHidden() {
        el.removeEventListener("hidden.bs.modal", onHidden);
        if (ok) ok.removeEventListener("click", onOk);
        resolve(confirmed);
      }
      if (ok) ok.addEventListener("click", onOk);
      el.addEventListener("hidden.bs.modal", onHidden);
      bootstrap.Modal.getOrCreateInstance(el).show();
    });
  };

  /* ---------- Errores de formulario: bajo el campo ---------- */
  PG.fieldError = function (input, message) {
    if (!input) return;
    var id = (input.id || input.name || "campo") + "-error";
    var box = document.getElementById(id);
    if (!box) {
      box = document.createElement("div");
      box.className = "invalid-feedback";
      box.id = id;
      var anchor = input.closest(".input-group") || input;
      anchor.insertAdjacentElement("afterend", box);
    }
    box.textContent = message;
    box.style.display = "block";
    input.classList.add("is-invalid");
    input.setAttribute("aria-invalid", "true");
    var described = (input.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean);
    if (described.indexOf(id) < 0) described.push(id);
    input.setAttribute("aria-describedby", described.join(" "));
  };
  PG.clearErrors = function (scope) {
    (scope || document).querySelectorAll(".is-invalid").forEach(function (input) {
      input.classList.remove("is-invalid");
      input.removeAttribute("aria-invalid");
      var id = (input.id || input.name || "campo") + "-error";
      var box = document.getElementById(id);
      if (box) box.remove();
      var described = (input.getAttribute("aria-describedby") || "").split(/\s+/).filter(function (x) { return x && x !== id; });
      if (described.length) input.setAttribute("aria-describedby", described.join(" "));
      else input.removeAttribute("aria-describedby");
    });
  };
  PG.focusFirstError = function (scope) {
    var first = (scope || document).querySelector(".is-invalid");
    if (first) first.focus();
    return !!first;
  };

  /* ---------- Bootstrap y htmx juntos ---------- */
  function bootBootstrap(root) {
    if (!window.bootstrap) return;
    (root || document).querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) { bootstrap.Tooltip.getOrCreateInstance(el); });
    (root || document).querySelectorAll('[data-bs-toggle="popover"]').forEach(function (el) { bootstrap.Popover.getOrCreateInstance(el); });
  }
  function disposeBootstrap(root) {
    if (!window.bootstrap) return;
    (root || document).querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
      var t = bootstrap.Tooltip.getInstance(el); if (t) t.dispose();
    });
    (root || document).querySelectorAll('[data-bs-toggle="popover"]').forEach(function (el) {
      var p = bootstrap.Popover.getInstance(el); if (p) p.dispose();
    });
  }
  PG.bootBootstrap = bootBootstrap;

  /* Error en un fragmento: se muestra arriba y se conserva lo último bueno. */
  function fragmentError(target, kind) {
    if (!target) return;
    var old = target.querySelector(":scope > [data-htmx-error]");
    if (old) old.remove();
    var tpl = document.getElementById("tpl-error-box");
    if (!tpl) return;
    var box = tpl.content.firstElementChild.cloneNode(true);
    box.setAttribute("data-htmx-error", kind);
    var title = box.querySelector("strong");
    var body = title.parentElement;
    title.textContent = kind === "network" ? PG.t("errors.offline") : PG.t("errors.fragment");
    var text = body.querySelector("p") || title.insertAdjacentElement("afterend", document.createElement("p"));
    text.textContent = kind === "network" ? PG.t("errors.offline_text") : PG.t("errors.fragment_text");
    var retry = box.querySelector("[data-retry] span");
    if (retry) retry.textContent = kind === "network" ? PG.t("errors.offline_action") : PG.t("errors.fragment_action");
    if (target.__updatedAt) {
      var mark = document.createElement("p");
      mark.className = "stale-mark";
      mark.textContent = PG.t("errors.last_updated", { hora: clock(target.__updatedAt) });
      body.appendChild(mark);
    }
    Array.prototype.forEach.call(target.children, function (child) { child.classList.add("is-stale-content"); });
    target.insertAdjacentElement("afterbegin", box);
  }
  function retryFragment(button) {
    var host = button.closest("[hx-get]");
    if (!host || !window.htmx) { window.location.reload(); return; }
    PG.busy(button, PG.t("busy.loading"));
    htmx.ajax("GET", host.getAttribute("hx-get"), { target: host, swap: host.getAttribute("hx-swap") || "innerHTML" })
      .finally(function () { PG.idle(button); });
  }

  /* ---------- Avisos: Ya lo vi y Cerrar aviso ---------- */
  /* Tras guardar: refresca el fragmento si existe; si no, recarga y muestra el mensaje. */
  function afterAlertChange(btn, okMessage) {
    if (PG.refresh(btn.closest("[data-refresh-target]"))) {
      PG.toast(okMessage, "ok");
      return;
    }
    PG.flashNext(okMessage);
    window.location.reload();
  }
  async function acknowledge(btn) {
    var id = btn.getAttribute("data-ack");
    try {
      await PG.action(btn, function () {
        return PG.api("/api/alerts/" + id + "/acknowledge", { method: "POST", body: {} });
      }, { busy: PG.t("busy.acknowledging"), errorTitle: PG.t("errors.ack_failed") });
    } catch (err) {
      return;
    }
    afterAlertChange(btn, PG.t("alerts.ack_ok"));
  }
  async function resolve(btn) {
    var id = btn.getAttribute("data-resolve");
    var noteEl = document.getElementById(btn.getAttribute("data-note") || "resolve-note");
    var note = noteEl ? noteEl.value.trim() : "";
    if (noteEl) PG.clearErrors(noteEl.parentElement);
    if (btn.getAttribute("data-requires-note") === "true" && !note) {
      PG.fieldError(noteEl, PG.t("alerts.note_required"));
      PG.focusFirstError(noteEl.parentElement);
      return;
    }
    try {
      await PG.action(btn, function () {
        return PG.api("/api/alerts/" + id + "/resolve", { method: "POST", body: { resolution_note: note || null } });
      }, { busy: PG.t("busy.closing"), errorTitle: PG.t("errors.resolve_failed") });
    } catch (err) {
      return;
    }
    var modal = btn.closest(".modal");
    if (modal && window.bootstrap) bootstrap.Modal.getOrCreateInstance(modal).hide();
    afterAlertChange(btn, PG.t("alerts.resolve_ok"));
  }

  /* ---------- Controles de formulario ---------- */
  function togglePassword(btn) {
    var input = document.getElementById(btn.getAttribute("data-password-toggle"));
    if (!input) return;
    var show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.setAttribute("aria-pressed", show ? "true" : "false");
    btn.textContent = show ? btn.getAttribute("data-label-hide") : btn.getAttribute("data-label-show");
  }
  function isoDate(d) {
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  }
  function setRange(btn) {
    var days = Number(btn.getAttribute("data-range-days")) || 0;
    var from = document.getElementById(btn.getAttribute("data-range-from"));
    var to = document.getElementById(btn.getAttribute("data-range-to"));
    var end = new Date();
    var start = new Date();
    start.setDate(end.getDate() - days);
    if (from) { from.value = isoDate(start); from.dispatchEvent(new Event("change", { bubbles: true })); }
    if (to) { to.value = isoDate(end); to.dispatchEvent(new Event("change", { bubbles: true })); }
  }
  function bootDropzones(root) {
    (root || document).querySelectorAll("[data-dropzone]").forEach(function (zone) {
      if (zone.__ready) return;
      zone.__ready = true;
      var input = zone.querySelector("input[type=file]");
      ["dragenter", "dragover"].forEach(function (ev) {
        zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.add("is-dragover"); });
      });
      ["dragleave", "drop"].forEach(function (ev) {
        zone.addEventListener(ev, function () { zone.classList.remove("is-dragover"); });
      });
      zone.addEventListener("drop", function (e) {
        e.preventDefault();
        if (!input || !e.dataTransfer || !e.dataTransfer.files.length) return;
        input.files = e.dataTransfer.files;
        input.dispatchEvent(new Event("change", { bubbles: true }));
      });
    });
  }

  /* ---------- Menú lateral propio (hasta que el riel sea un offcanvas) ---------- */
  function bootRail() {
    var toggle = document.getElementById("sidebar-toggle");
    var sidebar = document.getElementById("app-sidebar");
    if (!sidebar || sidebar.classList.contains("offcanvas") || sidebar.classList.contains("offcanvas-lg")) return;
    var backdrop = document.getElementById("rail-backdrop");
    var more = document.getElementById("mobile-more");
    function setRail(open) {
      sidebar.classList.toggle("is-open", open);
      if (backdrop) backdrop.classList.toggle("is-open", open);
      if (toggle) toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }
    if (toggle) toggle.addEventListener("click", function () { setRail(!sidebar.classList.contains("is-open")); });
    if (more) more.addEventListener("click", function () { setRail(true); });
    if (backdrop) backdrop.addEventListener("click", function () { setRail(false); });
    sidebar.querySelectorAll("a").forEach(function (link) { link.addEventListener("click", function () { setRail(false); }); });
    document.addEventListener("keydown", function (event) { if (event.key === "Escape") setRail(false); });
  }

  /* ---------- Inactividad: modal con cuenta regresiva ---------- */
  function bootIdle() {
    if (document.documentElement.getAttribute("data-theme") === "sala") return;
    if (!document.body.hasAttribute("data-user")) return;
    var last = Date.now();
    var open = false;
    function ping() { if (!open) last = Date.now(); }
    ["click", "keydown", "pointermove"].forEach(function (ev) { document.addEventListener(ev, ping, { passive: true }); });
    window.setInterval(function () {
      if (open || Date.now() - last <= 30 * 60 * 1000) return;
      var el = document.getElementById("idle-modal");
      if (!el || !window.bootstrap) { PG.logout(); return; }
      open = true;
      var left = 60;
      var count = el.querySelector("[data-idle-count]");
      if (count) count.textContent = String(left);
      var timer = window.setInterval(function () {
        left -= 1;
        if (count) count.textContent = String(Math.max(left, 0));
        if (left <= 0) { window.clearInterval(timer); PG.logout(); }
      }, 1000);
      el.addEventListener("hidden.bs.modal", function onHide() {
        el.removeEventListener("hidden.bs.modal", onHide);
        window.clearInterval(timer);
        open = false;
        last = Date.now();
      });
      bootstrap.Modal.getOrCreateInstance(el).show();
    }, 30000);
  }

  document.addEventListener("DOMContentLoaded", function () {
    bootBootstrap(document);
    bootDropzones(document);
    bootRail();
    bootIdle();
    showFlash();
    document.querySelectorAll("[hx-get]").forEach(function (el) { el.__updatedAt = new Date(); });

    document.addEventListener("click", function (event) {
      var t = event.target;
      var el;
      if ((el = t.closest("#logout-btn, [data-logout], [data-idle-leave]"))) { PG.logout(); return; }
      if ((el = t.closest("[data-ack]"))) { event.preventDefault(); acknowledge(el); return; }
      if ((el = t.closest("[data-resolve]"))) { event.preventDefault(); resolve(el); return; }
      if ((el = t.closest("[data-retry]"))) { event.preventDefault(); retryFragment(el); return; }
      if ((el = t.closest("[data-password-toggle]"))) { togglePassword(el); return; }
      if ((el = t.closest("[data-range-days]"))) { setRange(el); return; }
    });

    document.addEventListener("shown.bs.modal", function (event) {
      var safe = event.target.querySelector("[data-modal-safe]");
      if (safe) safe.focus();
    });

    document.querySelectorAll("form").forEach(function (form) {
      var method = (form.getAttribute("method") || "get").toLowerCase();
      if (method !== "post" && method !== "patch" && method !== "delete") return;
      if (form.querySelector("input[name=csrf_token]")) return;
      var i = document.createElement("input");
      i.type = "hidden";
      i.name = "csrf_token";
      i.value = PG.csrf();
      form.appendChild(i);
    });

    document.body.addEventListener("htmx:configRequest", function (event) {
      event.detail.headers["X-CSRF-Token"] = PG.csrf();
    });
    document.body.addEventListener("htmx:beforeSwap", function (event) {
      if (event.detail && event.detail.target) disposeBootstrap(event.detail.target);
    });
    document.body.addEventListener("htmx:afterSwap", function (event) {
      var target = event.detail && event.detail.target;
      if (target) target.__updatedAt = new Date();
      bootBootstrap(target || document);
      bootDropzones(target || document);
      if (window.PG && PG.charts) PG.charts.boot(target || document);
    });
    document.body.addEventListener("htmx:responseError", function (event) {
      var xhr = event.detail && event.detail.xhr;
      if (xhr && xhr.status === 401) {
        window.location.href = loginUrl();
        return;
      }
      fragmentError(event.detail && event.detail.target, "fragment");
    });
    document.body.addEventListener("htmx:sendError", function (event) {
      fragmentError(event.detail && event.detail.target, "network");
    });
  });
})();
