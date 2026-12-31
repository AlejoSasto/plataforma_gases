(function () {
  var modalEl = document.getElementById("vg-modal");
  var content = document.getElementById("vg-modal-content");
  if (!modalEl || !content || !window.bootstrap) return;

  var instance = bootstrap.Modal.getOrCreateInstance(modalEl);
  var lastTrigger = null;

  function openModal(trigger, url) {
    if (!url) return;
    lastTrigger = trigger;
    var size = (trigger && trigger.getAttribute && trigger.getAttribute("data-modal-size")) || "";
    var dialog = modalEl.querySelector(".modal-dialog");
    if (dialog) {
      dialog.classList.remove("modal-lg", "modal-xl", "modal-fullscreen-sm-down");
      if (size === "lg") dialog.classList.add("modal-lg");
      if (size === "xl") dialog.classList.add("modal-xl");
      dialog.classList.add("modal-fullscreen-sm-down");
    }
    content.innerHTML = '<div class="p-4"><div class="skeleton skeleton--line"></div><div class="skeleton skeleton--line"></div><div class="skeleton skeleton--block"></div></div>';
    instance.show();
    if (window.htmx) {
      htmx.ajax("GET", url, { target: "#vg-modal-content", swap: "innerHTML" });
    }
    if (url.indexOf("/fragmentos/avisos/") >= 0 && /\/rapido$/.test(url)) {
      var id = url.match(/\/avisos\/(\d+)\//);
      if (id) {
        try {
          var u = new URL(location.href);
          u.searchParams.set("ver", "aviso-" + id[1]);
          history.replaceState(null, "", u.pathname + u.search);
        } catch (err) { /* sin historial */ }
      }
    }
    if (url.indexOf("/fragmentos/equipos/") >= 0 && /\/ficha$/.test(url)) {
      var eq = url.match(/\/equipos\/(\d+)\//);
      if (eq) {
        try {
          var u2 = new URL(location.href);
          u2.searchParams.set("ver", "equipo-" + eq[1]);
          history.replaceState(null, "", u2.pathname + u2.search);
        } catch (err2) { /* sin historial */ }
      }
    }
  }

  document.addEventListener("click", function (e) {
    var open = e.target.closest("[data-open-row]");
    var row = open && open.closest("[data-modal]");
    if (row) {
      e.preventDefault();
      openModal(row, row.getAttribute("data-modal"));
      return;
    }
    if (e.target.closest("button, a, input, textarea, select, [data-ack], [data-resolve], [data-download], [data-confirm]")) return;
    var trigger = e.target.closest("[data-modal]");
    if (!trigger) return;
    e.preventDefault();
    openModal(trigger, trigger.getAttribute("data-modal"));
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Enter" && e.key !== " ") return;
    var row = e.target.closest("[data-modal][role='button']");
    if (!row || e.target.closest("button, a")) return;
    e.preventDefault();
    openModal(row, row.getAttribute("data-modal"));
  });

  function deepLink() {
    var m = (location.search || "").match(/(?:^|[?&])ver=(aviso|equipo)-(\d+)/);
    if (!m) return;
    var url = m[1] === "aviso" ? "/fragmentos/avisos/" + m[2] + "/rapido" : "/fragmentos/equipos/" + m[2] + "/ficha";
    openModal(document.body, url);
  }

  window.PG = window.PG || {};
  PG.openModal = function (url, trigger) {
    openModal(trigger || document.body, url);
  };

  document.addEventListener("click", function (e) {
    var confirmBtn = e.target.closest("[data-confirm]");
    if (!confirmBtn) return;
    e.preventDefault();
    e.stopPropagation();
    var params = new URLSearchParams();
    params.set("title", confirmBtn.getAttribute("data-confirm-title") || "");
    params.set("texto", confirmBtn.getAttribute("data-confirm-body") || "");
    params.set("accion", confirmBtn.getAttribute("data-confirm-action") || "Confirmar");
    var note = confirmBtn.getAttribute("data-confirm-note");
    if (note) params.set("note", note);
    if (confirmBtn.getAttribute("data-resolve")) params.set("resolve_id", confirmBtn.getAttribute("data-resolve"));
    if (confirmBtn.getAttribute("data-busy")) params.set("busy", confirmBtn.getAttribute("data-busy"));
    if (confirmBtn.getAttribute("data-confirm-url")) params.set("url", confirmBtn.getAttribute("data-confirm-url"));
    openModal(confirmBtn, "/fragmentos/confirmacion?" + params.toString());
  });
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", deepLink);
  } else {
    deepLink();
  }

  modalEl.addEventListener("hidden.bs.modal", function () {
    content.innerHTML = "";
    if (lastTrigger && typeof lastTrigger.focus === "function") lastTrigger.focus();
    lastTrigger = null;
  });
})();
