/* Gráficos operativos. Nadie configura ECharts a mano en las pantallas. */
(function () {
  const PG = (window.PG = window.PG || {});

  function cssVar(name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name);
    return (v && v.trim()) || fallback;
  }

  function chartTheme() {
    return window.__vigiaEchartsTheme || null;
  }

  function registerVigiaTheme() {
    if (!window.echarts || window.__vigiaEchartsThemeRegistered) return;
    const palette = [
      cssVar("--data-1", cssVar("--c-agua", "#0E5A6B")),
      cssVar("--data-2", "#5B7F3A"),
      cssVar("--data-3", "#7A5C99"),
      cssVar("--data-4", "#9A6B2F"),
      cssVar("--data-5", "#3E6F8E"),
      cssVar("--data-6", "#6B7A73"),
    ];
    echarts.registerTheme("vigia", {
      color: palette,
      textStyle: {
        fontFamily: cssVar("--font-ui", "IBM Plex Sans, Segoe UI, sans-serif"),
        fontSize: 12,
        color: cssVar("--text-2", "#455061"),
      },
      grid: { left: 48, right: 16, top: 24, bottom: 40, containLabel: true },
      categoryAxis: {
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: cssVar("--text-2", "#455061") },
      },
      valueAxis: {
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { lineStyle: { color: cssVar("--border", "#DDE2E8"), width: 1 } },
        axisLabel: { color: cssVar("--text-2", "#455061") },
      },
      line: { connectNulls: false, symbol: "circle", symbolSize: 4 },
      bar: {
        itemStyle: { borderRadius: [2, 2, 0, 0] },
        barMaxWidth: 28,
      },
      tooltip: {
        backgroundColor: cssVar("--surface", "#fff"),
        borderColor: cssVar("--border", "#DDE2E8"),
        borderWidth: 1,
        padding: [8, 10],
        textStyle: { fontSize: 13, color: cssVar("--text", "#132420") },
        extraCssText: "border-radius:4px;box-shadow:0 4px 12px rgba(19,36,32,.08);",
      },
    });
    window.__vigiaEchartsTheme = "vigia";
    window.__vigiaEchartsThemeRegistered = true;
  }

  function countAxis() {
    return { minInterval: 1, axisLabel: { formatter: function (v) { return String(Math.round(v)); } } };
  }

  function initChart(el) {
    registerVigiaTheme();
    return echarts.init(el, chartTheme(), { renderer: "svg" });
  }

  function t(key) {
    return PG.t ? PG.t(key) : "";
  }

  function fmtNum(v) {
    if (v == null || Number.isNaN(Number(v))) return "—";
    return Number(v).toLocaleString("es-CO", { maximumFractionDigits: 2 });
  }

  function asPair(p) {
    if (Array.isArray(p)) return p;
    return [p.t, p.v];
  }
  function asBand(p) {
    if (Array.isArray(p)) return p;
    return [p.t, p.lo, p.hi];
  }

  function fmtTime(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    return d.toLocaleTimeString("es-CO", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: "America/Bogota",
    });
  }

  function dispose(el) {
    if (!window.echarts || !el) return;
    const prev = echarts.getInstanceByDom(el);
    if (prev) prev.dispose();
  }

  function showMessage(el, text, retryUrl) {
    dispose(el);
    el.classList.add("chart--empty");
    el.innerHTML = "";
    const box = document.createElement("div");
    box.className = "chart-empty";
    box.setAttribute("role", "status");
    const p = document.createElement("p");
    p.textContent = text || t("charts.empty_generic");
    box.appendChild(p);
    if (retryUrl) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-light border";
      btn.textContent = t("errors.chart_action");
      btn.addEventListener("click", function () {
        el.removeAttribute("data-booted");
        initCharts(el.parentElement || document);
      });
      box.appendChild(btn);
    }
    el.appendChild(box);
  }

  function clearMessage(el) {
    el.classList.remove("chart--empty");
    if (el.querySelector(".chart-empty")) {
      el.innerHTML = "";
    }
  }

  function baseOption() {
    const text = cssVar("--text-2", "#455061");
    const border = cssVar("--border", "#DDE2E8");
    const accent = cssVar("--chart-expected", cssVar("--accent", "#0E5A6B"));
    return {
      textStyle: { fontFamily: cssVar("--font-ui", "IBM Plex Sans, Segoe UI, sans-serif"), color: text },
      grid: { left: 48, right: 16, top: 24, bottom: 32 },
      tooltip: {
        trigger: "axis",
        formatter: function (params) {
          if (!params || !params.length) return "";
          const t = fmtTime(params[0].axisValue);
          const bits = params
            .filter((p) => p.seriesName !== "rango")
            .map((p) => {
              if (p.seriesName === "esperado") {
                return `A las ${t} se esperan ${fmtNum(p.data)} %`;
              }
              if (p.seriesName === "medido") {
                return `A las ${t} el sensor marca ${fmtNum(p.data)} %`;
              }
              return `${p.seriesName}: ${fmtNum(p.data)}`;
            });
          const band = params.find((p) => p.seriesName === "rango");
          if (band && Array.isArray(band.data)) {
            bits.push(`rango probable ${fmtNum(band.data[0])}–${fmtNum(band.data[1])} %`);
          }
          return bits.join("<br>");
        },
      },
      xAxis: {
        type: "time",
        axisLine: { lineStyle: { color: border } },
        axisLabel: { formatter: function (v) { return fmtTime(v); } },
        splitLine: { show: false },
      },
      yAxis: {
        type: "value",
        axisLabel: { formatter: function (v) { return fmtNum(v); } },
        splitLine: { lineStyle: { type: "dashed", color: border } },
      },
      color: [accent, cssVar("--st-vigilar", "#B08000")],
    };
  }

  function nowAndNext(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const measured = (data.measured || []).map(asPair);
    const expected = (data.expected || []).map(asPair);
    if (!measured.length && !expected.length) {
      showMessage(el, data.empty_message || t("charts.empty"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const band = (data.band || []).map(asBand);
    const markLine = {
      symbol: "none",
      lineStyle: { color: cssVar("--text-3", "#5B6676") },
      data: [{ xAxis: data.now || data.reference_time, label: { formatter: "Ahora" } }].concat(
        (data.thresholds || []).map((th) => ({
          yAxis: th.value,
          label: { formatter: th.label, position: "insideEndTop" },
        }))
      ),
    };
    const opt = Object.assign(baseOption(), {
      series: [
        {
          name: "rango",
          type: "line",
          data: band.map((b) => [b[0], b[1]]),
          lineStyle: { opacity: 0 },
          areaStyle: { opacity: 0 },
          stack: "band",
          symbol: "none",
          tooltip: { show: true },
          z: 1,
        },
        {
          name: "rango",
          type: "line",
          data: band.map((b) => [b[0], (b[2] != null && b[1] != null ? b[2] - b[1] : null)]),
          lineStyle: { opacity: 0 },
          areaStyle: { color: cssVar("--accent-soft", "#ECEFFB"), opacity: 0.9 },
          stack: "band",
          symbol: "none",
          z: 1,
        },
        {
          name: "medido",
          type: "line",
          data: measured,
          showSymbol: false,
          lineStyle: { width: 2.2, color: cssVar("--chart-measured", "#14191F") },
          markLine: markLine,
          z: 3,
        },
        {
          name: "esperado",
          type: "line",
          data: expected,
          showSymbol: false,
          lineStyle: {
            width: 2,
            type: "dashed",
            color: cssVar("--st-vigilar", "#B08000"),
          },
          z: 4,
        },
      ],
    });
    chart.setOption(opt, true);
    return chart;
  }

  function history(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const measured = (data.measured || data.points || []).map(function (p) {
      if (Array.isArray(p)) return p;
      if (p.t != null) return [p.t, p.v != null ? p.v : p.leyendo];
      return p;
    });
    if (!measured.length) {
      showMessage(el, data.empty_message || t("charts.empty"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const markArea = (data.alert_windows || []).map((w) => [
      { xAxis: w.start, itemStyle: { color: "rgba(217,96,26,0.12)" } },
      { xAxis: w.end },
    ]);
    const opt = Object.assign(baseOption(), {
      dataZoom: [{ type: "inside" }, { type: "slider", height: 18 }],
      series: [
        {
          name: "medido",
          type: "line",
          data: measured,
          showSymbol: false,
          lineStyle: { width: 2.2, color: cssVar("--chart-measured", "#14191F") },
          markArea: { data: markArea, silent: true },
        },
      ],
    });
    chart.setOption(opt, true);
    return chart;
  }

  function reliability(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const items = data.items || data.trend || [];
    if (!items.length) {
      showMessage(el, data.empty_message || t("charts.empty_lead"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const labels = items.map((i) => i.label);
    const values = items.map((i) => i.value);
    chart.setOption(
      {
        grid: { left: 120, right: 80, top: 8, bottom: 8 },
        xAxis: { type: "value", show: false },
        yAxis: { type: "category", data: labels, inverse: true, axisLine: { show: false }, axisTick: { show: false } },
        series: [
          {
            type: "bar",
            data: values,
            barWidth: 16,
            itemStyle: { color: cssVar("--accent", "#0E5A6B"), borderRadius: 6 },
            label: { show: true, position: "right", formatter: function (p) { return fmtNum(p.value); } },
          },
        ],
      },
      true
    );
    return chart;
  }

  function assistant(el, data) {
    if (!data) return null;
    if (data.kind === "serie") return history(el, data);
    if (data.kind === "confiabilidad") {
      return reliability(el, { items: data.items || [], empty_message: data.empty_message });
    }
    const categories = data.categories || [];
    const values = data.values || [];
    if (!categories.length) {
      showMessage(el, data.empty_message || t("charts.empty_generic"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    chart.setOption(Object.assign(baseOption(), {
      xAxis: { type: "category", data: categories, axisLabel: { color: cssVar("--chart-axis", "#455061") } },
      yAxis: { type: "value", axisLabel: { color: cssVar("--chart-axis", "#455061") }, splitLine: { lineStyle: { color: cssVar("--chart-grid", "#E6EAEF") } } },
      series: [{
        type: "bar",
        data: values,
        itemStyle: { color: cssVar("--accent", "#0E5A6B") },
      }],
    }), true);
    return chart;
  }

  function tableroSerie(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const gases = data.gases || [];
    if (!gases.length || data.empty) {
      showMessage(el, t("charts.empty"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const series = gases.map(function (gas, idx) {
      const pts = (gas.puntos || []).map(function (p) {
        return [p[0], p[1]];
      });
      const lim = gas.limite || {};
      const areas = [];
      if (lim.vigilar) {
        areas.push([
          { yAxis: 0, itemStyle: { color: cssVar("--st-vigilar-soft", "rgba(253,243,211,.35)") } },
          { yAxis: lim.vigilar },
        ]);
      }
      return {
        name: (gas.codigo || "") + (gas.unidad ? " (" + gas.unidad + ")" : ""),
        type: "line",
        data: pts,
        showSymbol: false,
        connectNulls: false,
        lineStyle: { width: 2 },
        markArea: areas.length ? { silent: true, data: areas } : undefined,
        z: 2 + idx,
      };
    });
    const opt = {
      aria: { enabled: true, decal: { show: false } },
      legend: { top: 0, left: 0, type: "scroll" },
      grid: { left: 48, right: 16, top: 36, bottom: data.agrupado === "hora" ? 32 : 56, containLabel: true },
      tooltip: { trigger: "axis" },
      xAxis: { type: "time", splitLine: { show: false } },
      yAxis: { type: "value", splitLine: { show: true } },
      dataZoom:
        data.agrupado !== "hora"
          ? [{ type: "inside" }, { type: "slider", height: 18, bottom: 4 }]
          : [{ type: "inside" }],
      series: series,
    };
    chart.setOption(opt, true);
    return chart;
  }

  function tableroAvisos(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const dias = data.dias || [];
    if (!dias.length || data.empty) {
      showMessage(el, t("charts.empty_generic"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const s = data.series || {};
    const levels = [
      ["vigilar", cssVar("--st-vigilar", "#B08000")],
      ["actuar", cssVar("--st-actuar", "#BF3F0B")],
      ["evacuar", cssVar("--st-evacuar", "#A3141E")],
    ];
    chart.setOption(
      {
        aria: { enabled: true, decal: { show: false } },
        legend: { top: 0, left: 0 },
        grid: { left: 48, right: 16, top: 32, bottom: 40, containLabel: true },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        xAxis: { type: "category", data: dias },
        yAxis: Object.assign({ type: "value" }, countAxis()),
        series: levels.map(function (pair) {
          return {
            name: pair[0],
            type: "bar",
            stack: "avisos",
            data: s[pair[0]] || [],
            itemStyle: { color: pair[1], borderRadius: [2, 2, 0, 0] },
          };
        }),
      },
      true
    );
    return chart;
  }

  function tableroCalor(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    if (!data.zonas || !data.zonas.length || data.empty) {
      showMessage(el, t("charts.empty_generic"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const vals = (data.valores || []).map(function (v) {
      return [v[0], v[1], v[2]];
    });
    chart.setOption(
      {
        aria: { enabled: true, decal: { show: false } },
        grid: { left: 80, right: 24, top: 16, bottom: 48, containLabel: true },
        tooltip: { position: "top" },
        xAxis: { type: "category", data: data.horas || [], splitArea: { show: true } },
        yAxis: { type: "category", data: data.zonas || [], splitArea: { show: true } },
        visualMap: {
          min: 0,
          max: 2,
          calculable: false,
          orient: "horizontal",
          left: "center",
          bottom: 0,
          inRange: { color: [cssVar("--surface-2", "#EBF0ED"), cssVar("--st-vigilar", "#B08000"), cssVar("--st-evacuar", "#A3141E")] },
        },
        series: [
          {
            type: "heatmap",
            data: vals,
            emphasis: { itemStyle: { shadowBlur: 6 } },
          },
        ],
      },
      true
    );
    return chart;
  }

  function tableroRanking(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const items = data.items || [];
    if (!items.length || data.empty) {
      showMessage(el, t("charts.empty_generic"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    const labels = items.map(function (i) {
      return i.nombre;
    });
    const values = items.map(function (i) {
      return i.valor;
    });
    chart.setOption(
      {
        aria: { enabled: true, decal: { show: false } },
        grid: { left: 8, right: 48, top: 8, bottom: 8, containLabel: true },
        xAxis: Object.assign({ type: "value" }, countAxis()),
        yAxis: { type: "category", data: labels, inverse: true, axisLine: { show: false }, axisTick: { show: false } },
        series: [
          {
            type: "bar",
            data: values,
            barMaxWidth: 28,
            itemStyle: { color: cssVar("--data-1", "#1F5A3D"), borderRadius: [0, 2, 2, 0] },
            label: { show: true, position: "right", formatter: function (p) { return String(Math.round(p.value)); } },
          },
        ],
      },
      true
    );
    return chart;
  }

  function resumenTrend(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const points = data.points || [];
    if (!points.length || data.empty) {
      showMessage(el, t("charts.empty_generic"));
      return null;
    }
    dispose(el);
    const chart = initChart(el);
    chart.setOption(
      {
        aria: { enabled: true, decal: { show: false } },
        grid: { left: 48, right: 16, top: 16, bottom: 40, containLabel: true },
        tooltip: { trigger: "axis" },
        xAxis: {
          type: "category",
          data: points.map(function (p) { return p.date; }),
          axisLabel: { hideOverlap: true },
        },
        yAxis: Object.assign({ type: "value" }, countAxis()),
        series: [
          {
            type: "bar",
            data: points.map(function (p) { return p.count; }),
            barMaxWidth: 28,
            itemStyle: { color: cssVar("--c-bosque", "#1F5A3D"), borderRadius: [2, 2, 0, 0] },
          },
        ],
      },
      true
    );
    return chart;
  }

  PG.charts = {
    nowAndNext,
    history,
    reliability,
    assistant,
    tableroSerie,
    tableroAvisos,
    tableroCalor,
    tableroRanking,
    resumenTrend,
    dispose,
  };

  function runKind(el, kind, data) {
    if (kind === "now") return PG.charts.nowAndNext(el, data);
    if (kind === "history") return PG.charts.history(el, data);
    if (kind === "reliability") return PG.charts.reliability(el, data);
    if (kind === "assistant") return PG.charts.assistant(el, data);
    if (kind === "tablero-serie") return PG.charts.tableroSerie(el, data);
    if (kind === "tablero-avisos") return PG.charts.tableroAvisos(el, data);
    if (kind === "tablero-calor") return PG.charts.tableroCalor(el, data);
    if (kind === "tablero-ranking") return PG.charts.tableroRanking(el, data);
    return null;
  }

  function initCharts(root) {
    const scope = root && root.querySelectorAll ? root : document;
    const nodes = scope.querySelectorAll
      ? scope.querySelectorAll("[data-chart]")
      : [];
    nodes.forEach((el) => {
      const kind = el.getAttribute("data-chart");
      let payload = {};
      const raw = el.getAttribute("data-payload");
      if (raw) {
        try {
          payload = JSON.parse(raw);
        } catch (_) {
          payload = {};
        }
      }
      const url = el.getAttribute("data-url");
      if (url) {
        fetch(url, { credentials: "same-origin" })
          .then((r) => {
            if (!r.ok) throw new Error("http " + r.status);
            return r.json();
          })
          .then((data) => runKind(el, kind, data))
          .catch(function () {
            showMessage(el, t("errors.chart"), url);
          });
      } else {
        runKind(el, kind, payload);
      }
    });
  }

  PG.charts.initCharts = initCharts;
  PG.charts.boot = initCharts;

  document.addEventListener("DOMContentLoaded", function () {
    registerVigiaTheme();
    initCharts(document);
  });
  document.body &&
    document.body.addEventListener("htmx:afterSwap", function (e) {
      initCharts(e.detail && e.detail.target ? e.detail.target : document);
    });
  document.addEventListener("htmx:beforeSwap", function (e) {
    const target = e.detail && e.detail.target;
    if (!target || !target.querySelectorAll) return;
    target.querySelectorAll("[data-chart]").forEach(dispose);
  });
  /* Cambio de tema (claro / noche): se recalculan los colores y se repintan
     todos los gráficos, para que no queden con la paleta anterior. */
  document.addEventListener("vigia:theme", function () {
    if (!window.echarts) return;
    window.__vigiaEchartsThemeRegistered = false;
    registerVigiaTheme();
    initCharts(document);
  });
  window.addEventListener("resize", function () {
    document.querySelectorAll("[data-chart]").forEach((el) => {
      const c = window.echarts && echarts.getInstanceByDom(el);
      if (c) c.resize();
    });
  });
  if (window.ResizeObserver) {
    const ro = new ResizeObserver(function (entries) {
      entries.forEach(function (entry) {
        const c = window.echarts && echarts.getInstanceByDom(entry.target);
        if (c) c.resize();
      });
    });
    document.addEventListener("DOMContentLoaded", function () {
      document.querySelectorAll("[data-chart]").forEach(function (el) {
        ro.observe(el);
      });
    });
  }
})();
