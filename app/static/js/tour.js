/* Primer ingreso: bienvenida (modal) y recorrido con globos anclados (Plan 27.6). */
(function () {
  function read(id) {
    var node = document.getElementById(id);
    if (!node) return {};
    try { return JSON.parse(node.textContent || "{}"); } catch (e) { return {}; }
  }

  var ANCHORS = {
    operador: [".state-line", ".legend", ".alert-list, a[href='/avisos']"],
    gerencia: ["a[href='/resumen']", "a[href='/informes']"],
    analista: ["a[href='/datos/cargar']", "a[href='/laboratorio']"],
  };

  function visible(el) {
    if (!el) return false;
    var box = el.getBoundingClientRect();
    return box.width > 0 && box.height > 0;
  }
  function findAnchor(selector) {
    var found = Array.prototype.slice.call(document.querySelectorAll(selector)).filter(visible);
    return found[0] || document.querySelector("#contenido h1") || document.getElementById("contenido");
  }

  document.addEventListener("DOMContentLoaded", function () {
    var welcome = document.getElementById("welcome-modal");
    if (!welcome || !window.bootstrap) return;
    var user = document.body.getAttribute("data-user") || "0";
    var key = "vigia.tour.v1." + user;
    var texts = read("vigia-tour");
    var role = "operador";
    if (document.querySelector('a[href="/laboratorio"]')) role = "analista";
    if (document.querySelector('a[href="/resumen"]') && !document.querySelector('a[href="/datos/cargar"]')) role = "gerencia";
    var lines = texts[role] || texts.operador || [];
    var selectors = ANCHORS[role] || ANCHORS.operador;
    var index = 0;
    var current = null;
    var opener = null;

    function seen() { try { localStorage.setItem(key, "1"); } catch (e) { /* sin almacenamiento */ } }
    function wasSeen() { try { return !!localStorage.getItem(key); } catch (e) { return true; } }

    function clearStep() {
      if (!current) return;
      current.anchor.classList.remove("tour-target");
      current.pop.dispose();
      current = null;
    }
    function finish() {
      clearStep();
      seen();
      document.removeEventListener("keydown", onKey);
      var back = opener && visible(opener) ? opener : findAnchor("#contenido h1");
      if (back) {
        if (!back.hasAttribute("tabindex") && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA)$/.test(back.tagName)) back.setAttribute("tabindex", "-1");
        back.focus();
      }
    }
    function onKey(event) {
      if (event.key === "Escape") finish();
    }

    function content() {
      var box = document.createElement("div");
      box.className = "tour-step";
      var count = document.createElement("span");
      count.className = "tour-step__count";
      count.textContent = (index + 1) + " / " + lines.length;
      var text = document.createElement("p");
      text.textContent = lines[index] || "";
      var actions = document.createElement("div");
      actions.className = "tour-step__actions";
      var close = document.createElement("button");
      close.type = "button";
      close.className = "btn btn-light border btn-sm";
      close.textContent = texts.close || "";
      close.addEventListener("click", finish);
      var next = document.createElement("button");
      next.type = "button";
      next.className = "btn btn-primary btn-sm";
      next.setAttribute("data-tour-next", "");
      var last = index >= lines.length - 1;
      next.textContent = last ? texts.done || "" : texts.next || "";
      next.addEventListener("click", function () {
        if (last) { finish(); return; }
        index += 1;
        show();
      });
      if (!last) actions.appendChild(close);
      actions.appendChild(next);
      box.append(count, text, actions);
      return box;
    }

    function show() {
      clearStep();
      var anchor = findAnchor(selectors[index] || selectors[0]);
      if (!anchor) { finish(); return; }
      var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      anchor.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
      anchor.classList.add("tour-target");
      var pop = new bootstrap.Popover(anchor, {
        trigger: "manual",
        html: true,
        sanitize: false,
        placement: "bottom",
        fallbackPlacements: ["top", "right", "left"],
        content: content(),
        customClass: "tour-popover",
        animation: !reduce,
      });
      current = { anchor: anchor, pop: pop };
      anchor.addEventListener("shown.bs.popover", function focusNext() {
        anchor.removeEventListener("shown.bs.popover", focusNext);
        var tip = pop.tip;
        if (tip) {
          tip.setAttribute("role", "dialog");
          tip.setAttribute("aria-modal", "false");
          var btn = tip.querySelector("[data-tour-next]");
          if (btn) btn.focus();
        }
      });
      pop.show();
    }

    function start(from) {
      if (!lines.length) return;
      opener = from || document.activeElement;
      index = 0;
      document.addEventListener("keydown", onKey);
      show();
    }

    var modal = bootstrap.Modal.getOrCreateInstance(welcome);
    var startBtn = document.getElementById("tour-start");
    if (startBtn) {
      startBtn.addEventListener("click", function () {
        welcome.addEventListener("hidden.bs.modal", function go() {
          welcome.removeEventListener("hidden.bs.modal", go);
          start(null);
        });
        modal.hide();
      });
    }
    var later = document.getElementById("tour-later");
    if (later) later.addEventListener("click", seen);

    var onHoy = document.body.getAttribute("data-page") === "hoy";
    var asked = /[?&]tour=1\b/.test(location.search);
    if (onHoy && asked) start(null);
    else if (onHoy && !wasSeen()) modal.show();

    window.VIGIA_REPLAY_TOUR = function () {
      try { localStorage.removeItem(key); } catch (e) { /* sin almacenamiento */ }
      if (onHoy) modal.show();
      else location.href = "/?tour=1";
    };
    document.addEventListener("click", function (event) {
      var el = event.target.closest("[data-tour-replay]");
      if (!el) return;
      event.preventDefault();
      window.VIGIA_REPLAY_TOUR();
    });
  });
})();
