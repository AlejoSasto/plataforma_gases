(function () {
  document.querySelectorAll("[data-report]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const data = await PG.action(btn, () =>
          PG.api(`/api/reports/modelo/${btn.dataset.report}`, { method: "POST", body: {} })
        );
        const dl = data.report && data.report.download_url;
        if (dl) window.location.href = dl;
      } catch (_) {}
    });
  });
  document.querySelectorAll("[data-promote]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await PG.action(btn, () =>
          PG.api(`/api/ml/models/${btn.dataset.promote}/promote`, { method: "POST", body: {} })
        );
        location.reload();
      } catch (_) {}
    });
  });
})();
