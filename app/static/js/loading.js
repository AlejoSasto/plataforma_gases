(function () {
  const bar = document.getElementById("page-progress");
  let busyTimer = null;

  function start() {
    if (!bar) return;
    bar.hidden = false;
    bar.dataset.state = "run";
    clearTimeout(busyTimer);
    busyTimer = setTimeout(function () {
      var main = document.querySelector("main");
      if (main) main.setAttribute("aria-busy", "true");
    }, 600);
  }

  function done() {
    if (!bar) return;
    bar.dataset.state = "done";
    clearTimeout(busyTimer);
    setTimeout(function () {
      bar.hidden = true;
      bar.dataset.state = "";
    }, 250);
    var main = document.querySelector("main");
    if (main) main.removeAttribute("aria-busy");
  }

  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[href^='/']");
    if (!a || a.hasAttribute("download") || a.target || e.metaKey || e.ctrlKey || e.shiftKey) return;
    var href = a.getAttribute("href") || "";
    if (/\.(pdf|xlsx)$|\/descargar/.test(href)) return;
    if (href.indexOf("#") === 0) return;
    start();
  });

  document.addEventListener("submit", function (e) {
    /* Formularios que se envían sin recargar: no hay navegación que limpie la espera. */
    if (e.defaultPrevented) return;
    var method = (e.target.method || "get").toLowerCase();
    if (method === "get") start();
  });

  window.addEventListener("pageshow", done);

  if (window.htmx) {
    document.body.addEventListener("htmx:beforeRequest", function (ev) {
      var elt = ev.detail && ev.detail.elt;
      if (!elt || !window.PG || !PG.busy) return;
      var btn = elt.matches("button, [type=submit]") ? elt : elt.querySelector("[type=submit], button.btn");
      if (!btn) return;
      var key = btn.getAttribute("data-busy") || "loading";
      var label = PG.t ? PG.t("busy." + key) || PG.t("busy.loading") : "";
      PG.busy(btn, label);
      btn.__vgBusy = true;
    });
    document.body.addEventListener("htmx:afterRequest", function (ev) {
      var elt = ev.detail && ev.detail.elt;
      if (!elt || !window.PG || !PG.idle) return;
      var btn = elt.matches("button, [type=submit]") ? elt : elt.querySelector("[type=submit], button.btn");
      if (btn && btn.__vgBusy) {
        PG.idle(btn);
        btn.__vgBusy = false;
      }
    });
  }
})();
