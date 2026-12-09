/* Tablero: enlaza gráficos con los mismos filtros de la URL. */
(function () {
  function queryString() {
    var params = new URLSearchParams(window.location.search);
    if (!params.has("hours") && !params.has("desde")) {
      params.set("hours", "24");
    }
    return params.toString();
  }

  function syncGasHidden() {
    var hidden = document.getElementById("gas_filter");
    if (!hidden) return;
    var params = new URLSearchParams(window.location.search);
    hidden.value = params.get("gas") || "";
  }

  function wireGasChips() {
    document.querySelectorAll(".gas-chip").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-gas");
        if (!code) return;
        var params = new URLSearchParams(window.location.search);
        var list = (params.get("gas") || "")
          .split(",")
          .map(function (x) {
            return x.trim();
          })
          .filter(Boolean);
        var idx = list.indexOf(code);
        if (idx >= 0) list.splice(idx, 1);
        else list.push(code);
        if (list.length) params.set("gas", list.join(","));
        else params.delete("gas");
        window.location.search = params.toString();
      });
    });
  }

  function wireExport() {
    var el = document.querySelector("[data-tablero-export]");
    if (!el) return;
    var qs = queryString();
    el.setAttribute(
      "data-download",
      "/dashboard/api/tablero/exportar.xlsx" + (qs ? "?" + qs : "")
    );
  }

  function wireCharts() {
    var qs = queryString();
    var nodes = document.querySelectorAll("[data-tablero-api]");
    nodes.forEach(function (el) {
      var api = el.getAttribute("data-tablero-api");
      if (!api) return;
      el.setAttribute("data-url", "/dashboard/api/tablero/" + api + (qs ? "?" + qs : ""));
      el.removeAttribute("data-booted");
    });
    if (window.PG && PG.charts && PG.charts.initCharts) {
      PG.charts.initCharts(document);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    syncGasHidden();
    wireGasChips();
    wireExport();
    wireCharts();
  });
  window.addEventListener("popstate", function () {
    wireExport();
    wireCharts();
  });
})();