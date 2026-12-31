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
  function isLong(points) {
    let min = Infinity;
    let max = -Infinity;
    (points || []).forEach(function (p) {
      const v = +new Date(p[0]);
      if (v < min) min = v;
      if (v > max) max = v;
    });
    return max - min > 36 * 36e5;
  }

  function timeAxis(points) {
    const long = isLong(points);
    return {
      type: "time",
      minInterval: long ? 864e5 : 6e4,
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

  /* ---------- Piezas comunes: movimiento, ejes con nombre, límites y acercamiento ---------- */
  function calm() {
    return (
      window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
      document.documentElement.getAttribute("data-motion") === "reduce"
    );
  }

  function motion() {
    return calm()
      ? { animation: false }
      : { animation: true, animationDuration: 700, animationEasing: "cubicOut", animationDurationUpdate: 300 };
  }

  function axisName(text, axis) {
    return {
      name: text,
      nameLocation: "middle",
      nameGap: axis === "y" ? 48 : 28,
      nameTextStyle: { color: cssVar("--text-2", "#455061"), fontSize: 12, fontWeight: 500 },
    };
  }

  function valueName(unit) {
    return t("charts.axis_value") + (unit ? " (" + unit + ")" : "");
  }

  function crosshair() {
    return {
      type: "cross",
      crossStyle: { color: cssVar("--text-3", "#5B6676") },
      lineStyle: { color: cssVar("--text-3", "#5B6676"), type: "dashed" },
      label: { show: false },
    };
  }

  function toolbox() {
    return {
      right: 8,
      top: 0,
      itemSize: 14,
      iconStyle: { borderColor: cssVar("--text-3", "#5B6676") },
      feature: {
        restore: { title: t("charts.zoom_reset") },
        saveAsImage: { title: t("charts.save"), name: "vigia", backgroundColor: cssVar("--surface", "#FFFFFF") },
      },
    };
  }

  /* Con la rueda sola se sigue bajando por la página; Ctrl + rueda acerca. */
  function zoomControls(extra) {
    const accent = cssVar("--accent", "#0E5A6B");
    const base = extra || {};
    return [
      Object.assign({ type: "inside", zoomOnMouseWheel: "ctrl", moveOnMouseWheel: false }, base),
      Object.assign(
        {
          type: "slider",
          height: 20,
          bottom: 6,
          borderColor: cssVar("--border", "#DDE2E8"),
          fillerColor: cssVar("--chart-band", "rgba(14,90,107,.12)"),
          handleStyle: { color: accent, borderColor: accent },
          moveHandleStyle: { color: accent },
          dataBackground: { lineStyle: { color: accent, opacity: 0.4 }, areaStyle: { color: accent, opacity: 0.08 } },
          selectedDataBackground: { lineStyle: { color: accent }, areaStyle: { color: accent, opacity: 0.15 } },
          labelFormatter: function (v) { return fmtMoment(v); },
        },
        base
      ),
    ];
  }

  function fadeArea(color) {
    return { opacity: 0.12, color: color };
  }

  /* El eje siempre deja ver el límite más cercano: sin él la línea no dice si hay peligro. */
  function valueRange(points, limits) {
    let lo = Infinity;
    let hi = -Infinity;
    points.forEach(function (p) {
      if (p[1] == null) return;
      lo = Math.min(lo, p[1]);
      hi = Math.max(hi, p[1]);
    });
    if (lo === Infinity) return {};
    const above = (limits || []).filter(function (l) { return l.direction !== "below"; }).map(function (l) { return l.value; });
    const below = (limits || []).filter(function (l) { return l.direction === "below"; }).map(function (l) { return l.value; });
    if (above.length) hi = Math.max(hi, Math.min.apply(null, above));
    if (below.length) lo = Math.min(lo, Math.max.apply(null, below));
    else lo = Math.min(lo, 0);
    const pad = (hi - lo) * 0.12 || 1;
    const nice = function (v) { return Number(v.toPrecision(3)); };
    return { min: lo === 0 ? 0 : nice(lo - pad), max: nice(hi + pad) };
  }

  function levelColor(level) {
    return cssVar("--st-" + level, cssVar("--st-vigilar", "#B08000"));
  }

  function levelWord(level) {
    return t("charts.levels." + level) || level;
  }

  function measuredLine(points, color, name) {
    return {
      name: name,
      type: "line",
      data: points,
      showSymbol: points.length <= 60,
      symbol: "circle",
      symbolSize: 5,
      itemStyle: { color: color },
      lineStyle: { width: 2, color: color },
      areaStyle: fadeArea(color),
      emphasis: { focus: "series", itemStyle: { borderWidth: 2 } },
    };
  }

  /* Punto que late sobre la última lectura. */
  function lastPoint(points, color) {
    const last = points[points.length - 1];
    return {
      name: "ultima",
      type: calm() ? "scatter" : "effectScatter",
      data: last ? [last] : [],
      symbolSize: 9,
      rippleEffect: { scale: 3, brushType: "stroke" },
      itemStyle: { color: color },
      tooltip: { show: false },
      silent: true,
      z: 6,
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
    const ink = cssVar("--chart-measured", "#14191F");
    const unit = data.unit ? " " + data.unit : "";
    const all = measured.concat(expected);
    const axis = timeAxis(all);
    const long = isLong(all);
    const opt = Object.assign(motion(), {
      useUTC: true,
      aria: { enabled: true, decal: { show: false } },
      toolbox: toolbox(),
      grid: { left: 64, right: 24, top: 48, bottom: 72 },
      tooltip: {
        trigger: "axis",
        axisPointer: crosshair(),
        formatter: function (params) {
          const rows = (params || []).filter(function (p) { return p.value && p.value[1] != null; });
          if (!rows.length) return "";
          const at = rows[0].value[0];
          const when = long ? fmtMoment(at) : fmtTime(at);
          const bits = [];
          rows.forEach(function (p) {
            const v = "<strong>" + fmtNum(p.value[1]) + unit + "</strong>";
            if (p.seriesName === "medido") bits.push(t(long ? "charts.measured_on" : "charts.measured_at").replace("{t}", when).replace("{v}", v));
            if (p.seriesName === "esperado") bits.push(t("charts.expected_at").replace("{t}", when).replace("{v}", v));
          });
          const range = band.find(function (b) { return +new Date(b[0]) === +new Date(at); });
          if (range && range[1] != null && range[2] != null) {
            bits.push(t("charts.band").replace("{lo}", fmtNum(range[1])).replace("{hi}", fmtNum(range[2]) + unit));
          }
          return bits.join("<br>");
        },
      },
      xAxis: Object.assign(axis, axisName(t(long ? "charts.axis_date" : "charts.axis_time"), "x")),
      yAxis: Object.assign(
        { type: "value", axisLabel: { formatter: fmtNum, showMaxLabel: false }, splitLine: { lineStyle: { type: "dashed", color: cssVar("--chart-grid", "#E3EAE6") } } },
        axisName(valueName(data.unit), "y"),
        valueRange(all, data.thresholds)
      ),
      dataZoom: zoomControls(),
      series: [
        {
          name: "rango", type: "line", stack: "band", symbol: "none", z: 1,
          data: band.map(function (b) { return [b[0], b[1]]; }),
          lineStyle: { opacity: 0 }, areaStyle: { opacity: 0 },
        },
        {
          name: "rango", type: "line", stack: "band", symbol: "none", z: 1,
          data: band.map(function (b) { return [b[0], b[2] != null && b[1] != null ? b[2] - b[1] : null]; }),
          lineStyle: { opacity: 0 }, areaStyle: { color: cssVar("--chart-band", "rgba(14,90,107,.12)") },
        },
        Object.assign(measuredLine(measured, ink, "medido"), {
          z: 3,
          markLine: {
            symbol: "none",
            silent: true,
            data: limitLines(data.thresholds).concat([
              {
                xAxis: data.now || data.reference_time,
                lineStyle: { color: cssVar("--text-3", "#5B6676"), type: "solid" },
                label: { formatter: data.now_label || t("charts.now"), align: data.data_until && !data.has_forecast ? "right" : "center", color: cssVar("--text-2", "#455061") },
              },
            ]),
          },
        }),
        {
          name: "esperado", type: "line", data: expected, showSymbol: false, z: 4,
          lineStyle: { width: 2, type: "dashed", color: cssVar("--chart-expected", "#0E5A6B") },
        },
        lastPoint(measured, ink),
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
    const markArea = (data.alert_windows || []).map(function (w) {
      const from = +new Date(w.start);
      return [
        { xAxis: from, itemStyle: { color: cssVar("--st-actuar", "#BF3F0B"), opacity: 0.16 } },
        { xAxis: Math.max(+new Date(w.end), from + minWidth) },
      ];
    });
    const unit = data.unit ? " " + data.unit : "";
    const accent = cssVar("--accent", "#0E5A6B");
    const opt = Object.assign(motion(), {
      useUTC: true,
      aria: { enabled: true, decal: { show: false } },
      toolbox: toolbox(),
      grid: { left: 64, right: 24, top: 48, bottom: 72 },
      tooltip: {
        trigger: "axis",
        axisPointer: crosshair(),
        formatter: function (params) {
          if (!params || !params.length) return "";
          const p = params[0];
          return fmtMoment(p.value[0]) + "<br><strong>" + fmtNum(p.value[1]) + unit + "</strong>";
        },
      },
      xAxis: Object.assign(timeAxis(measured), axisName(t(isLong(measured) ? "charts.axis_date" : "charts.axis_time"), "x")),
      yAxis: Object.assign(
        { type: "value", axisLabel: { formatter: fmtNum, showMaxLabel: false }, splitLine: { lineStyle: { type: "dashed", color: cssVar("--chart-grid", "#E3EAE6") } } },
        axisName(valueName(data.unit), "y"),
        valueRange(measured, data.thresholds)
      ),
      dataZoom: zoomControls(),
      series: [
        Object.assign(measuredLine(measured, accent, "medido"), {
          markPoint: peakMark(measured, data.thresholds, accent),
          markLine: { symbol: "none", silent: true, data: limitLines(data.thresholds) },
          markArea: { data: markArea, silent: true },
        }),
      ],
    });
    chart.setOption(opt, true);
    return chart;
  }

  /* Marca el valor más desfavorable: el más alto o, si hay un mínimo permitido (oxígeno), el más bajo. */
  function peakMark(points, limits, color) {
    if (points.length < 3) return undefined;
    if (points.every(function (p) { return p[1] === points[0][1]; })) return undefined;
    const low = (limits || []).some(function (l) { return l.direction === "below"; });
    return {
      symbol: "circle",
      symbolSize: 10,
      itemStyle: { color: color, borderColor: cssVar("--surface", "#FFFFFF"), borderWidth: 2 },
      label: {
        position: low ? "bottom" : "top",
        color: cssVar("--text", "#132420"),
        fontWeight: 600,
        formatter: function (p) { return t(low ? "charts.low" : "charts.peak") + ": " + fmtNum(p.value); },
      },
      data: [{ type: low ? "min" : "max" }],
    };
  }

  function barLabel(position) {
    return {
      show: true,
      position: position,
      color: cssVar("--text", "#132420"),
      fontWeight: 600,
      formatter: function (p) { return fmtNum(Array.isArray(p.value) ? p.value[1] : p.value); },
    };
  }

  /* Barras horizontales: de ellas salen los rankings y las cuentas. */
  function rankBars(el, labels, values, valueTitle, labelTitle) {
    dispose(el);
    const chart = initChart(el);
    chart.setOption(
      Object.assign(motion(), {
        aria: { enabled: true, decal: { show: false } },
        grid: { left: labelTitle ? 28 : 8, right: 56, top: 12, bottom: 32, containLabel: true },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "shadow" },
          formatter: function (ps) { return ps[0].name + "<br>" + valueTitle + ": <strong>" + fmtNum(ps[0].value) + "</strong>"; },
        },
        xAxis: Object.assign({ type: "value", splitNumber: 4, minInterval: 1, axisLabel: { formatter: fmtNum, hideOverlap: true } }, axisName(valueTitle, "x")),
        yAxis: Object.assign(
          { type: "category", data: labels, inverse: true, axisLine: { show: false }, axisTick: { show: false } },
          labelTitle ? { name: labelTitle, nameLocation: "start", nameGap: 4, nameTextStyle: { align: "right", fontSize: 12 } } : {}
        ),
        series: [
          {
            type: "bar",
            data: values,
            barMaxWidth: 26,
            itemStyle: { color: cssVar("--accent", "#0E5A6B"), borderRadius: [0, 4, 4, 0] },
            emphasis: { itemStyle: { opacity: 0.8 } },
            animationDelay: function (i) { return i * 60; },
            label: barLabel("right"),
          },
        ],
      }),
      true
    );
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
    return rankBars(
      el,
      items.map(function (i) { return i.label; }),
      items.map(function (i) { return i.value; }),
      data.axis || t("charts.axis_alerts")
    );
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
    chart.setOption(Object.assign(motion(), {
      aria: { enabled: true, decal: { show: false } },
      grid: { left: 16, right: 16, top: 24, bottom: 16, containLabel: true },
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: fmtNum },
      xAxis: { type: "category", data: categories, axisLabel: { hideOverlap: true } },
      yAxis: Object.assign({ type: "value", axisLabel: { formatter: fmtNum } }, axisName(data.axis || data.unit || t("charts.alerts"), "y")),
      series: [{
        type: "bar",
        data: values,
        itemStyle: { color: cssVar("--accent", "#0E5A6B") },
        label: values.length <= 12 ? barLabel("top") : undefined,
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
    const top = 56;
    const band = single ? 320 : 128;
    const foot = 36;
    el.style.height = top + band * n + foot + "px";
    const chart = initChart(el);
    const palette = ["--data-1", "--data-2", "--data-3", "--data-4", "--data-5", "--data-6"];
    const all = [];
    const series = [];
    const names = gases.map(function (gas) {
      return (gas.codigo || "") + (gas.unidad ? " (" + gas.unidad + ")" : "");
    });
    gases.forEach(function (gas, idx) {
      const color = cssVar(palette[idx % palette.length], "#0E5A6B");
      const pts = (gas.puntos || []).map(function (p) { return [p[0], p[1]]; });
      all.push.apply(all, pts);
      series.push(Object.assign(measuredLine(pts, color, names[idx]), {
        xAxisIndex: idx,
        yAxisIndex: idx,
        z: 2,
        markLine: {
          symbol: "none",
          silent: true,
          data: limitLines(gas.limites).map(function (line) {
            return single ? line : Object.assign({}, line, { label: { show: false } });
          }),
        },
      }));
    });
    /* Avisos sobre la línea: un punto del color de su nivel, más grande si hubo varios. */
    ["vigilar", "actuar", "evacuar"].forEach(function (level) {
      gases.forEach(function (gas, idx) {
        const pts = (gas.avisos || []).filter(function (a) { return a[2] === level; });
        if (!pts.length) return;
        series.push({
          name: levelWord(level),
          type: "scatter",
          xAxisIndex: idx,
          yAxisIndex: idx,
          data: pts.map(function (a) { return { value: [a[0], a[1], a[3]] }; }),
          symbolSize: function (v) { return Math.min(6 + Math.sqrt(v[2]) * 2, 14); },
          itemStyle: { color: levelColor(level), borderColor: cssVar("--surface", "#FFFFFF"), borderWidth: 1 },
          z: 5,
        });
      });
    });
    const times = all.map(function (p) { return +new Date(p[0]); });
    const from = times.reduce(function (a, b) { return Math.min(a, b); }, Infinity);
    const to = times.reduce(function (a, b) { return Math.max(a, b); }, -Infinity);
    const every = gases.map(function (_g, i) { return i; });
    const isLevel = {};
    ["vigilar", "actuar", "evacuar"].forEach(function (k) { isLevel[levelWord(k)] = true; });
    chart.setOption(
      Object.assign(motion(), {
        useUTC: true,
        aria: { enabled: true, decal: { show: false } },
        toolbox: toolbox(),
        legend: {
          top: 0,
          left: 12,
          data: ["vigilar", "actuar", "evacuar"].map(levelWord).filter(function (w) {
            return series.some(function (s) { return s.name === w; });
          }),
        },
        title: names.map(function (name, i) {
          return { text: name, left: 12, top: 30 + i * band, textStyle: { fontSize: 13, fontWeight: 600, color: cssVar("--text", "#132420") } };
        }),
        grid: gases.map(function (_g, i) {
          return { left: 72, right: 24, top: top + i * band, height: band - 48 };
        }),
        axisPointer: { link: [{ xAxisIndex: "all" }] },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "line" },
          formatter: function (params) {
            if (!params || !params.length) return "";
            return [fmtMoment(params[0].value[0])]
              .concat(params.map(function (p) {
                if (isLevel[p.seriesName]) {
                  const k = p.value[2];
                  return p.marker + t(k === 1 ? "charts.one_alert_here" : "charts.alerts_here").replace("{n}", k).replace("{nivel}", p.seriesName);
                }
                return p.marker + p.seriesName + ": <strong>" + fmtNum(p.value[1]) + "</strong>";
              }))
              .join("<br>");
          },
        },
        xAxis: gases.map(function (_g, i) {
          const axis = timeAxis(all);
          axis.gridIndex = i;
          axis.min = from;
          axis.max = to;
          axis.axisLine = { onZero: false };
          axis.axisLabel.show = i === n - 1;
          return i === n - 1 ? Object.assign(axis, axisName(t(isLong(all) ? "charts.axis_date" : "charts.axis_time"), "x")) : axis;
        }),
        yAxis: gases.map(function (gas, i) {
          return Object.assign(
            { type: "value", gridIndex: i, splitNumber: single ? 5 : 2, axisLabel: { formatter: fmtNum } },
            single ? axisName(valueName(gas.unidad), "y") : {},
            valueRange(gas.puntos || [], gas.limites)
          );
        }),
        dataZoom: zoomControls({ xAxisIndex: every }),
        series: series,
      }),
      true
    );
    return chart;
  }

  /* Barras apiladas por nivel, una por día. Sirve al tablero y al resumen de gerencia. */
  function alertBars(el, days, byLevel) {
    dispose(el);
    const chart = initChart(el);
    const pretty = days.map(function (d) { return d.split("-").reverse().join("/"); });
    const many = days.length > 14;
    chart.setOption(
      Object.assign(motion(), {
        aria: { enabled: true, decal: { show: false } },
        legend: { top: 0, left: 0 },
        grid: { left: 60, right: 16, top: 40, bottom: many ? 76 : 52 },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "shadow" },
          formatter: function (ps) {
            const total = ps.reduce(function (a, p) { return a + (p.value || 0); }, 0);
            return [ps[0].name]
              .concat(ps.filter(function (p) { return p.value; }).map(function (p) { return p.marker + p.seriesName + ": " + p.value; }))
              .concat("<strong>" + t("charts.total").replace("{n}", total) + "</strong>")
              .join("<br>");
          },
        },
        xAxis: Object.assign({ type: "category", data: pretty, axisLabel: { hideOverlap: true } }, axisName(t("charts.axis_day"), "x")),
        yAxis: Object.assign({ type: "value" }, countAxis(), axisName(t("charts.axis_alerts"), "y"), { nameGap: 36 }),
        dataZoom: many ? zoomControls().map(function (z) { return Object.assign(z, { labelFormatter: undefined }); }) : undefined,
        series: ["vigilar", "actuar", "evacuar"].map(function (level) {
          return {
            name: levelWord(level),
            type: "bar",
            stack: "avisos",
            barMaxWidth: 28,
            data: byLevel[level] || [],
            itemStyle: { color: levelColor(level) },
            emphasis: { focus: "series" },
          };
        }),
      }),
      true
    );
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
    return alertBars(el, dias, data.series || {});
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
    const hours = (data.horas || []).map(function (h) { return String(h).padStart(2, "0") + ":00"; });
    chart.setOption(
      Object.assign(motion(), {
        aria: { enabled: true, decal: { show: false } },
        grid: { left: 24, right: 24, top: 16, bottom: 88, containLabel: true },
        tooltip: {
          position: "top",
          formatter: function (p) {
            const v = p.value[2];
            const text = v === "-" ? t("charts.no_readings") : t("charts.at_limit").replace("{pct}", fmtNum(Math.round(v * 100)));
            return data.zonas[p.value[1]] + ", " + hours[p.value[0]] + "<br><strong>" + text + "</strong>";
          },
        },
        xAxis: Object.assign({ type: "category", data: hours, splitArea: { show: true }, axisLabel: { hideOverlap: true } }, axisName(t("charts.axis_hour"), "x")),
        yAxis: { type: "category", data: data.zonas || [], splitArea: { show: true }, name: t("charts.axis_zone"), nameLocation: "end", nameGap: 4 },
        visualMap: {
          min: 0,
          max: 2,
          calculable: true,
          orient: "horizontal",
          left: "center",
          bottom: 4,
          text: [t("charts.over"), t("charts.far")],
          formatter: function (v) { return Math.round(v * 100) + " %"; },
          inRange: { color: [cssVar("--surface-2", "#EBF0ED"), cssVar("--st-vigilar", "#B08000"), cssVar("--st-evacuar", "#A3141E")] },
        },
        series: [
          {
            type: "heatmap",
            data: vals,
            itemStyle: { borderColor: cssVar("--surface", "#FFFFFF"), borderWidth: 2, borderRadius: 3 },
            emphasis: { itemStyle: { borderColor: cssVar("--text", "#132420"), borderWidth: 2 } },
          },
        ],
      }),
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
    return rankBars(
      el,
      items.map(function (i) { return i.nombre; }),
      items.map(function (i) { return i.valor; }),
      t(data.cuenta === "lecturas" ? "charts.axis_readings" : "charts.axis_alerts")
    );
  }

  function resumenTrend(el, data) {
    if (!window.echarts || !el) return null;
    clearMessage(el);
    const points = data.points || [];
    if (!points.length || data.empty) {
      showMessage(el, t("charts.empty_generic"));
      return null;
    }
    const byLevel = {};
    ["vigilar", "actuar", "evacuar"].forEach(function (k) {
      byLevel[k] = points.map(function (p) { return p[k] || 0; });
    });
    return alertBars(el, points.map(function (p) { return p.date; }), byLevel);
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
      /* El tablero pone la dirección de sus datos justo después. */
      if (el.hasAttribute("data-tablero-api") && !el.hasAttribute("data-url")) return;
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
