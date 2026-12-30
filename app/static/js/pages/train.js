(function () {
  const form = document.getElementById("train-form");
  if (!form) return;
  const btn = document.getElementById("train-submit");
  const msg = document.getElementById("train-msg");
  const result = document.getElementById("train-result");

  function line(text) {
    const p = document.createElement("p");
    p.className = "mb-1";
    p.textContent = text;
    return p;
  }

  function showResult(data) {
    result.innerHTML = "";
    (data.models || []).forEach(function (m) {
      const mase = m.metrics && m.metrics.mase;
      const best = m.id === data.best_model_id ? " · mejor resultado" : "";
      const score = mase == null ? "sin métrica" : "MASE " + Number(mase).toLocaleString("es-CO", { maximumFractionDigits: 3 });
      result.appendChild(line(m.algorithm + ": " + score + best));
    });
    (data.skipped || []).forEach(function (s) {
      result.appendChild(line(s.algorithm + ": no se entrenó (" + s.reason + ")"));
    });
    const link = document.createElement("a");
    link.href = "/laboratorio";
    link.textContent = "Ver el catálogo";
    result.appendChild(link);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const algos = Array.from(document.querySelectorAll(".algo:checked")).map((x) => x.value);
    result.innerHTML = "";
    if (!algos.length) {
      msg.textContent = "Elige al menos un algoritmo.";
      return;
    }
    btn.disabled = true;
    msg.textContent = "Entrenando… puede tardar unos minutos. No cierres esta página.";
    try {
      const data = await PG.api("/api/ml/train", {
        method: "POST",
        body: {
          dataset_version: document.getElementById("dataset_version").value,
          scope: document.getElementById("scope").value,
          task: "forecast",
          algorithms: algos,
        },
      });
      msg.textContent = "Entrenamiento terminado.";
      showResult(data);
    } catch (err) {
      msg.textContent = err.message || "No se pudo entrenar.";
    } finally {
      btn.disabled = false;
    }
  });
})();
