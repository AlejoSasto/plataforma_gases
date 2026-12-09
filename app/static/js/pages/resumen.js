(function () {
  function readJson(id) {
    var node = document.getElementById(id);
    if (!node) return null;
    try {
      return JSON.parse(node.textContent || "{}");
    } catch (e) {
      return null;
    }
  }

  function boot() {
    if (!window.PG || !PG.charts) return;
    var rankingEl = document.querySelector('[data-chart="resumen-ranking"]');
    var trendEl = document.querySelector('[data-chart="resumen-trend"]');
    var ranking = readJson("resumen-ranking-data");
    var trend = readJson("resumen-trend-data");
    if (rankingEl && ranking) {
      var items = (ranking.items || []).map(function (row) {
        return { nombre: row.name, valor: row.count };
      });
      PG.charts.tableroRanking(rankingEl, { items: items, empty: !items.length });
    }
    if (trendEl && trend && PG.charts.resumenTrend) {
      PG.charts.resumenTrend(trendEl, trend);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
