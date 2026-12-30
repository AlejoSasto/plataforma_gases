(function () {
  const form = document.getElementById("report-form");
  if (!form) return;
  const start = document.getElementById("desde");
  const end = document.getElementById("hasta");
  const periodFields = document.getElementById("period-fields");
  const pdfBtn = document.getElementById("report-pdf");
  const xlsxBtn = document.getElementById("report-xlsx");
  const preview = document.getElementById("report-preview");
  const msg = document.getElementById("report-msg");

  /* Los periodos se cuentan desde la última lectura, no desde hoy: con datos
     históricos, «últimos 30 días» desde hoy siempre salía vacío. */
  const dataMin = form.getAttribute("data-min") || "";
  const dataMax = form.getAttribute("data-max") || "";

  function lastDay() {
    if (dataMax) return dataMax;
    const now = new Date();
    return new Date(now.getTime() - now.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
  }
  function shiftDays(n) {
    return new Date(Date.parse(lastDay() + "T00:00:00Z") - n * 864e5).toISOString().slice(0, 10);
  }
  if (end) end.value = lastDay();
  if (start) start.value = shiftDays(30);

  function rtype() {
    const picked = document.querySelector('input[name="tipo"]:checked');
    return picked ? picked.value : "alertas";
  }

  function syncType() {
    const needsPeriod = rtype() !== "confiabilidad";
    if (periodFields) periodFields.classList.toggle("hidden", !needsPeriod);
    if (start) start.required = needsPeriod;
    if (end) end.required = needsPeriod;
    if (xlsxBtn) xlsxBtn.classList.toggle("hidden", rtype() === "confiabilidad");
  }

  function setPeriodActive(activeBtn) {
    document.querySelectorAll("[data-period]").forEach((btn) => {
      const on = btn === activeBtn;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function triggerPeriodo() {
    /* Mientras llega la vista previa del nuevo periodo no se descarga el anterior. */
    setDownloadEnabled(false);
    if (window.htmx) htmx.trigger(document.body, "vigia:periodo");
  }

  document.querySelectorAll('input[name="tipo"]').forEach((el) => {
    el.addEventListener("change", () => {
      syncType();
      triggerPeriodo();
    });
  });

  document.querySelectorAll("[data-period]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-period");
      if (key === "month") {
        start.value = lastDay().slice(0, 8) + "01";
        end.value = lastDay();
      } else if (key === "all") {
        start.value = dataMin || shiftDays(365);
        end.value = lastDay();
      } else {
        start.value = shiftDays(parseInt(key, 10));
        end.value = lastDay();
      }
      setPeriodActive(btn);
      triggerPeriodo();
    });
  });

  function setDownloadEnabled(on) {
    if (pdfBtn) pdfBtn.disabled = !on;
    if (xlsxBtn) xlsxBtn.disabled = !on;
  }

  if (preview) {
    document.body.addEventListener("htmx:afterSwap", (ev) => {
      if (ev.target !== preview) return;
      const empty = preview.querySelector(".empty, [data-preview-empty]");
      const hasContent = preview.textContent.trim().length > 0 && !empty;
      setDownloadEnabled(hasContent);
      if (empty && msg) {
        msg.textContent = (PG.t && PG.t("reports.preview_empty")) || "";
      } else if (msg) {
        msg.textContent = "";
      }
    });
    preview.addEventListener("htmx:responseError", () => {
      setDownloadEnabled(false);
      if (msg) msg.textContent = PG.t ? PG.t("errors.report_failed") : "";
    });
  }

  [start, end].forEach(function (input) {
    input.addEventListener("change", function () {
      setPeriodActive(null);
      triggerPeriodo();
    });
  });

  syncType();
  const defaultPeriod = document.querySelector('[data-period="30"]');
  if (defaultPeriod) setPeriodActive(defaultPeriod);
  /* htmx registra sus escuchas al cargar la página: el primer pedido va después. */
  if (document.readyState === "complete") triggerPeriodo();
  else window.addEventListener("load", triggerPeriodo);

  async function generate(formato, btn) {
    if (msg) msg.textContent = "";
    let url;
    let body = {};
    const type = rtype();
  const ext = formato === "xlsx" ? "xlsx" : "pdf";
    const nombre = "informe-" + type + "." + ext;
    if (type === "alertas") {
      url = "/api/reports/alertas";
      body = { start: start.value, end: end.value, formato: formato || "pdf" };
    } else if (type === "ejecutivo") {
      url = "/api/reports/ejecutivo";
      body = { start: start.value, end: end.value, formato: formato || "pdf" };
    } else {
      url = "/api/reports/confiabilidad";
    }
    await PG.download(url, { method: "POST", body: body, nombre: nombre, btn: btn, busy: "preparing_report" });
    if (msg) msg.textContent = PG.t ? PG.t("reports.ready") || "Listo" : "";
  }

  function fail(err) {
    if (!msg) return;
    const bits = [PG.t && PG.t("errors.report_failed"), PG.t && PG.t("errors.report_failed_text")].filter(Boolean);
    msg.textContent = bits.join(" ") || err.message || "";
  }

  if (pdfBtn) {
    pdfBtn.addEventListener("click", async () => {
      try {
        await generate("pdf", pdfBtn);
      } catch (err) {
        fail(err);
      }
    });
  }
  if (xlsxBtn) {
    xlsxBtn.addEventListener("click", async () => {
      try {
        await generate("xlsx", xlsxBtn);
      } catch (err) {
        fail(err);
      }
    });
  }
})();
