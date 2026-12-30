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

  /* Las lecturas guardan la hora que marcó el detector, rotulada como UTC.
     Se escribe tal cual: convertirla a otra zona la correría cinco horas. */
  function fmtTime(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    return d.toLocaleTimeString("es-CO", {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: "UTC",
    });
  }

  function fmtDay(iso) {
    if (!iso) return "";
    return new Date(iso).toLocaleDateString("es-CO", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      timeZone: "UTC",
    });
  }

  function fmtMoment(iso) {
    const d = new Date(iso);
    return d.getUTCHours() || d.getUTCMinutes() ? fmtDay(iso) + " " + fmtTime(iso) : fmtDay(iso);
  }

  /* Eje de tiempo: horas en tramos cortos, fechas en tramos largos. */
  function timeAxis(points) {
    let min = Infinity;
    let max = -Infinity;
    (points || []).forEach(function (p) {
      const v = +new Date(p[0]);
      if (v < min) min = v;
      if (v > max) max = v;
    });
    const long = max - min > 36 * 36e5;
    return {
      type: "time",
      splitLine: { show: false },
      axisLabel: {
        hideOverlap: true,
        formatter: function (v) { return long ? fmtDay(v) : fmtTime(v); },
      },
    };
  }

  function limitLines(items) {
    return (items || []).map(function (th) {
      const color = cssVar("--st-" + (th.level || "vigilar"), cssVar("--st-vigilar", "#B08000"));
      return {
        yAxis: th.value,
        lineStyle: { color: color, type: "dashed" },
        label: { formatter: th.label, position: "insideStartTop", color: color },
      };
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

  function baseOption(unit) {
    const text = cssVar("--text-2", "#455061");
    const border = cssVar("--border", "#DDE2E8");
    const accent = cssVar("--chart-expected", cssVar("--accent", "#0E5A6B"));
    const suffix = unit ? " " + unit : "";
    const val = function (p) { return Array.isArray(p.value) ? p.value[1] : p.value; };
    return {
      useUTC: true,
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
                return `A las ${t} se esperan ${fmtNum(val(p))}${suffix}`;
              }
              if (p.seriesName === "medido") {
                return `A las ${t} el sensor marca ${fmtNum(val(p))}${suffix}`;
              }
              return `${p.seriesName}: ${fmtNum(val(p))}`;
            });
          const band = params.filter((p) => p.seriesName === "rango");
          if (band.length === 2 && val(band[0]) != null && val(band[1]) != null) {
            const lo = Number(val(band[0]));
            bits.push(`rango probable ${fmtNum(lo)}–${fmtNum(lo + Number(val(band[1])))}${suffix}`);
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
      data: [{ xAxis: data.now || data.reference_time, label: { formatter: t("charts.now") } }].concat(
        (data.thresholds || []).map((th) => ({
          yAxis: th.value,
          label: { formatter: th.label, position: "insideEndTop" },
        }))
      ),
    };
    const opt = Object.assign(baseOption(data.unit), {
      xAxis: timeAxis(measured.concat(expected)),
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
    /* Un aviso de minutos sería invisible en un tramo de meses: se le da un ancho mínimo. */
    const times = measured.map(function (p) { return +new Date(p[0]); });
    const minWidth = Math.max((times[times.length - 1] - times[0]) / 300, 60000);
    const markArea = (data.alert_windows || []).map((w) => {
      const from = +new Date(w.start);
      return [
        { xAxis: from, itemStyle: { color: "rgba(217,96,26,0.18)" } },
        { xAxis: Math.max(+new Date(w.end), from + minWidth) },
      ];
    });
    const unit = data.unit ? " " + data.unit : "";
    const opt = Object.assign(baseOption(data.unit), {
      grid: { left: 48, right: 16, top: 24, bottom: 56, containLabel: true },
      tooltip: {
        trigger: "axis",
        formatter: function (params) {
          if (!params || !params.length) return "";
          const p = params[0];
          return fmtMoment(p.value[0]) + "<br><strong>" + fmtNum(p.value[1]) + unit + "</strong>";
        },
      },
      xAxis: timeAxis(measured),
      dataZoom: [
        { type: "inside" },
        { type: "slider", height: 18, bottom: 6, labelFormatter: function (v) { return fmtDay(v); } },
      ],
      series: [
        {
          name: "medido",
          type: "line",
          data: measured,
          showSymbol: measured.length <= 60,
          itemStyle: { color: cssVar("--chart-measured", "#14191F") },
          lineStyle: { width: 1.6, color: cssVar("--chart-measured", "#14191F") },
          markLine: {
            symbol: "none",
            silent: true,
            data: limitLines(data.thresholds),
          },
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
    /* Cada gas va en su propia franja: el CO₂ se cuenta en miles de ppm y el metano en
       décimas de %, así que en un solo eje unos esconderían a los otros. */
    const n = gases.length;
    const single = n === 1;
    const top = 28;
    const band = 112;
    const foot = data.agrupado === "hora" ? 32 : 64;
    el.style.height = single ? "" : top + band * n + foot + "px";
    const chart = initChart(el);
    const all = [];
    const series = gases.map(function (gas, idx) {
      const pts = (gas.puntos || []).map(function (p) {
        return [p[0], p[1]];
      });
      all.push.apply(all, pts);
      return {
        name: (gas.codigo || "") + (gas.unidad ? " (" + gas.unidad + ")" : ""),
        type: "line",
        data: pts,
        showSymbol: pts.length <= 60,
        connectNulls: false,
        xAxisIndex: idx,
        yAxisIndex: idx,
        lineStyle: { width: 2 },
        markLine: {
          symbol: "none",
          silent: true,
          label: { show: single },
          data: limitLines(gas.limites).map(function (line) {
            return single ? line : Object.assign({}, line, { label: { show: false } });
          }),
        },
        z: 2 + idx,
      };
    });
    const opt = {
      useUTC: true,
      aria: { enabled: true, decal: { show: false } },
      legend: single ? { top: 0, left: 0 } : undefined,
      title: single ? undefined : series.map(function (s, i) {
        return { text: s.name, left: 12, top: 6 + i * band, textStyle: { fontSize: 13, fontWeight: 600 } };
      }),
      grid: single
        ? { left: 48, right: 16, top: 36, bottom: foot, containLabel: true }
        : series.map(function (_s, i) {
            return { left: 72, right: 16, top: top + 4 + i * band, height: band - 44 };
          }),
      axisPointer: { link: [{ xAxisIndex: "all" }] },
      tooltip: {
        trigger: "axis",
        formatter: function (params) {
          if (!params || !params.length) return "";
          return [fmtMoment(params[0].value[0])]
            .concat(params.map(function (p) {
              return p.marker + p.seriesName + ": " + fmtNum(p.value[1]);
            }))
            .join("<br>");
        },
      },
      xAxis: series.map(function (_s, i) {
        const axis = timeAxis(all);
        const times = all.map(function (p) { return +new Date(p[0]); });
        axis.gridIndex = i;
        axis.min = Math.min.apply(null, times);
        axis.max = Math.max.apply(null, times);
        axis.axisLine = { onZero: false };
        axis.axisLabel.show = i === n - 1;
        return axis;
      }),
      yAxis: series.map(function (_s, i) {
        return {
          type: "value",
          gridIndex: i,
          splitNumber: single ? 5 : 2,
          splitLine: { show: true },
          axisLabel: { formatter: function (v) { return fmtNum(v); } },
        };
      }),
      dataZoom:
        data.agrupado !== "hora"
          ? [
              { type: "inside", xAxisIndex: "all" },
              { type: "slider", xAxisIndex: "all", height: 18, bottom: 4, labelFormatter: function (v) { return fmtDay(v); } },
            ]
          : [{ type: "inside", xAxisIndex: "all" }],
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
      /* El servidor manda [zona, hora, valor]; el eje X son las horas. */
      return [v[1], v[0], v[2] == null ? "-" : v[2]];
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
