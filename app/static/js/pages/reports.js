(function () {
  const form = document.getElementById("report-form");
  if (!form) return;
  const start = document.getElementById("start");
  const end = document.getElementById("end");
  const periodFields = document.getElementById("period-fields");
  const pdfBtn = document.getElementById("report-pdf");
  const xlsxBtn = document.getElementById("report-xlsx");
  const preview = document.getElementById("report-preview");
  const msg = document.getElementById("report-msg");

  function todayISO() {
    return new Date().toISOString().slice(0, 10);
  }
  function shiftDays(n) {
    return new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);
  }
  if (end) end.value = todayISO();
  if (start) start.value = shiftDays(30);

  function rtype() {
    const picked = document.querySelector('input[name="rtype"]:checked');
    return picked ? picked.value : "alertas";
  }

  function syncType() {
    const needsPeriod = rtype() !== "confiabilidad";
    if (periodFields) periodFields.classList.toggle("hidden", !needsPeriod);
    if (start) start.required = needsPeriod;
    if (end) end.required = needsPeriod;
    if (xlsxBtn) xlsxBtn.classList.toggle("hidden", rtype() !== "ejecutivo");
  }

  document.querySelectorAll('input[name="rtype"]').forEach((el) => {
    el.addEventListener("change", () => {
      syncType();
      document.body.dispatchEvent(new Event("reports-refresh"));
    });
  });

  document.querySelectorAll("[data-period]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-period");
      if (key === "month") {
        const now = new Date();
        start.value = new Date(now.getFullYear(), now.getMonth(), 1).toISOString().slice(0, 10);
        end.value = todayISO();
      } else {
        start.value = shiftDays(parseInt(key, 10));
        end.value = todayISO();
      }
      document.body.dispatchEvent(new Event("reports-refresh"));
    });
  });

  function setDownloadEnabled(on) {
    if (pdfBtn) pdfBtn.disabled = !on;
    if (xlsxBtn) xlsxBtn.disabled = !on;
  }

  if (preview) {
    document.body.addEventListener("htmx:afterSwap", (ev) => {
      if (ev.target !== preview) return;
      const empty = preview.querySelector(".empty");
      setDownloadEnabled(!empty);
    });
    preview.addEventListener("htmx:responseError", () => {
      setDownloadEnabled(false);
      if (msg) msg.textContent = PG.t ? PG.t("errors.report_failed") : "";
    });
  }

  document.body.addEventListener("reports-refresh", () => {
    if (window.htmx) htmx.trigger(preview, "change");
  });
  start.addEventListener("change", () => document.body.dispatchEvent(new Event("reports-refresh")));
  end.addEventListener("change", () => document.body.dispatchEvent(new Event("reports-refresh")));

  syncType();

  async function generate(formato, btn) {
    if (msg) msg.textContent = PG.t ? PG.t("busy.preparing_report") : "";
    let url;
    let body = {};
    const type = rtype();
    if (type === "alertas") {
      url = "/api/reports/alertas";
      body = { start: start.value, end: end.value };
    } else if (type === "ejecutivo") {
      url = "/api/reports/ejecutivo";
      body = { start: start.value, end: end.value, formato: formato || "pdf" };
    } else {
      url = "/api/reports/confiabilidad";
    }
    const data = await PG.action(btn, () => PG.api(url, { method: "POST", body }));
    const dl = data.report && data.report.download_url;
    if (msg) msg.textContent = PG.t ? PG.t("reports.ready") || "Listo" : "";
    if (dl) window.location.href = dl;
    else location.reload();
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