/* Movimiento de Vigía (Plan 27.5): alerta que pausa lo decorativo, inclinación,
   cifras que cuentan, destellos en lo que cambió y entradas de primera carga. */
(function () {
  var root = document.documentElement;
  var MOTION_KEY = "vigia.motion";
  var reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  var finePointer = window.matchMedia("(pointer: fine)");

  window.PG = window.PG || {};
  PG.motion = PG.motion || {};

  function applyMotionPref() {
    var saved = null;
    try { saved = localStorage.getItem(MOTION_KEY); } catch (e) { saved = null; }
    if (saved === "reduce") root.setAttribute("data-motion", "reduce");
    else root.removeAttribute("data-motion");
  }
  applyMotionPref();

  PG.motion.reduced = function () {
    return reduceQuery.matches || root.getAttribute("data-motion") === "reduce";
  };
  PG.motion.alertOn = function () {
    return root.getAttribute("data-alert") === "on";
  };
  PG.motion.setReduce = function (on) {
    try {
      if (on) localStorage.setItem(MOTION_KEY, "reduce");
      else localStorage.removeItem(MOTION_KEY);
    } catch (e) { /* almacenamiento no disponible */ }
    applyMotionPref();
    document.dispatchEvent(new CustomEvent("vigia:motion"));
  };

  /* El peor estado visible decide si hay alerta: Actuar ya o Evacuar. */
  var ALERT_SELECTOR = ".state-line.st-actuar, .state-line.st-evacuar, [data-worst='actuar'], [data-worst='evacuar']";
  function syncAlert() {
    var on = !!document.querySelector(ALERT_SELECTOR);
    if (on) root.setAttribute("data-alert", "on");
    else root.removeAttribute("data-alert");
    return on;
  }
  PG.motion.syncAlert = syncAlert;

  /* Barra superior translúcida al hacer scroll. */
  function bootTopbar() {
    var bar = document.querySelector(".topbar");
    if (!bar) return;
    var ticking = false;
    function update() {
      bar.classList.toggle("is-scrolled", window.scrollY > 4);
      ticking = false;
    }
    window.addEventListener("scroll", function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    update();
  }

  /* Inclinación con el puntero, máximo ±5°, solo con puntero fino. */
  var MAX_TILT = 5;
  function tiltAllowed() {
    return finePointer.matches && !PG.motion.reduced() && !PG.motion.alertOn();
  }
  function onTiltMove(event) {
    var el = event.target.closest && event.target.closest(".tilt");
    if (!el || !tiltAllowed()) return;
    var box = el.getBoundingClientRect();
    var px = (event.clientX - box.left) / box.width - 0.5;
    var py = (event.clientY - box.top) / box.height - 0.5;
    el.style.setProperty("--ry", (px * 2 * MAX_TILT).toFixed(2) + "deg");
    el.style.setProperty("--rx", (-py * 2 * MAX_TILT).toFixed(2) + "deg");
  }
  function onTiltLeave(event) {
    var el = event.target.closest && event.target.closest(".tilt");
    if (!el || (event.relatedTarget && el.contains(event.relatedTarget))) return;
    el.style.removeProperty("--rx");
    el.style.removeProperty("--ry");
  }

  /* Cifras que cuentan desde el valor anterior (500 ms). Formato es-CO. */
  var lastValues = new Map();
  function parseNumber(text) {
    var clean = String(text || "").trim().replace(/\./g, "").replace(",", ".");
    var match = clean.match(/^-?\d+(\.\d+)?/);
    return match ? parseFloat(match[0]) : null;
  }
  function formatLike(value, sample) {
    var decimals = (String(sample).split(",")[1] || "").replace(/\D.*$/, "").length;
    return value.toLocaleString("es-CO", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  }
  function countUp(el) {
    var key = el.getAttribute("data-kpi") || el.id;
    if (!key) return;
    var target = el.textContent;
    var to = parseNumber(target);
    var from = lastValues.has(key) ? lastValues.get(key) : null;
    lastValues.set(key, to);
    if (to === null || from === null || from === to || PG.motion.reduced() || PG.motion.alertOn()) return;
    var suffix = target.replace(/^[\s\-\d.,]+/, "");
    var start = null;
    function step(ts) {
      if (start === null) start = ts;
      var t = Math.min(1, (ts - start) / 500);
      var eased = 1 - Math.pow(1 - t, 3);
      el.textContent = formatLike(from + (to - from) * eased, target) + suffix;
      if (t < 1) window.requestAnimationFrame(step);
      else el.textContent = target;
    }
    window.requestAnimationFrame(step);
  }
  function bootKpis(scope) {
    (scope || document).querySelectorAll(".kpi__value[data-kpi]").forEach(countUp);
  }

  /* Destello solo en lo que cambió: compara data-version antes y después del sondeo. */
  var versions = new Map();
  function rememberVersions(scope) {
    (scope || document).querySelectorAll("[data-version][data-key]").forEach(function (el) {
      versions.set(el.getAttribute("data-key"), el.getAttribute("data-version"));
    });
  }
  function flashChanged(scope) {
    if (PG.motion.reduced()) { rememberVersions(scope); return; }
    (scope || document).querySelectorAll("[data-version][data-key]").forEach(function (el) {
      var key = el.getAttribute("data-key");
      var before = versions.get(key);
      if (before !== undefined && before !== el.getAttribute("data-version")) {
        el.classList.remove("flash");
        void el.offsetWidth;
        el.classList.add("flash");
      }
      versions.set(key, el.getAttribute("data-version"));
    });
  }

  /* Entrada escalonada solo en la primera carga (máximo 8 elementos). */
  function staggerFirstLoad() {
    if (PG.motion.reduced() || PG.motion.alertOn()) return;
    document.querySelectorAll("[data-stagger]").forEach(function (group) {
      Array.prototype.slice.call(group.children, 0, 8).forEach(function (child, i) {
        child.style.setProperty("--i", String(i));
      });
      group.classList.add("enter-stagger");
      window.setTimeout(function () { group.classList.remove("enter-stagger"); }, 900);
    });
  }

  /* Cambio de estado de la franja: giro corto; Evacuar aparece sin giro. */
  var bannerLevel = null;
  function bannerKey(el) {
    var m = el && el.className.match(/\bst-(normal|vigilar|actuar|evacuar|sin_datos)\b/);
    return m ? m[1] : null;
  }
  function flipBanner(scope) {
    var el = (scope || document).querySelector(".state-line");
    var level = bannerKey(el);
    if (!el || level === bannerLevel) { bannerLevel = level; return; }
    var previous = bannerLevel;
    bannerLevel = level;
    if (previous === null || level === "evacuar" || PG.motion.reduced()) return;
    el.classList.add("is-flip-in");
    el.addEventListener("animationend", function done() {
      el.removeEventListener("animationend", done);
      el.classList.remove("is-flip-in");
    });
  }

  /* Paralaje en Ingresar: la foto y la escena se separan hasta 8 px. */
  function bootParallax() {
    document.querySelectorAll("[data-parallax]").forEach(function (area) {
      var layers = area.querySelectorAll("[data-parallax-depth]");
      area.addEventListener("pointermove", function (event) {
        if (!finePointer.matches || PG.motion.reduced()) return;
        var box = area.getBoundingClientRect();
        var px = (event.clientX - box.left) / box.width - 0.5;
        var py = (event.clientY - box.top) / box.height - 0.5;
        layers.forEach(function (layer) {
          var depth = Number(layer.getAttribute("data-parallax-depth")) || 0;
          layer.style.transform = "translate3d(" + (px * 8 * depth).toFixed(1) + "px," + (py * 8 * depth).toFixed(1) + "px,0)";
        });
      }, { passive: true });
      area.addEventListener("pointerleave", function () {
        layers.forEach(function (layer) { layer.style.transform = ""; });
      });
    });
  }

  function afterSwap(scope) {
    syncAlert();
    flipBanner(scope);
    flashChanged(scope);
    bootKpis(scope);
  }
  PG.motion.afterSwap = afterSwap;

  document.addEventListener("DOMContentLoaded", function () {
    if (window.htmx && htmx.config && !PG.motion.reduced()) htmx.config.globalViewTransitions = true;
    syncAlert();
    bootTopbar();
    rememberVersions(document);
    bannerLevel = bannerKey(document.querySelector(".state-line"));
    bootKpis(document);
    staggerFirstLoad();
    bootParallax();
    document.addEventListener("pointermove", onTiltMove, { passive: true });
    document.addEventListener("pointerout", onTiltLeave, { passive: true });
    document.body.addEventListener("htmx:afterSwap", function (event) {
      afterSwap(event.detail && event.detail.target ? event.detail.target : document);
    });
    document.addEventListener("vigia:motion", function () {
      if (window.htmx && htmx.config) htmx.config.globalViewTransitions = !PG.motion.reduced();
    });
    document.querySelectorAll("[data-motion-toggle]").forEach(function (input) {
      input.checked = root.getAttribute("data-motion") === "reduce";
      input.addEventListener("change", function () { PG.motion.setReduce(input.checked); });
    });
  });
})();
