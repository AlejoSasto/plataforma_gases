(function () {
  /* Salir: lo maneja el delegado global [data-logout] en app.js */
  const ul = document.getElementById("sessions");
  const errBox = document.getElementById("sessions-error");
  if (!ul) return;

  function showSessionsError() {
    if (!errBox || !PG.t) return;
    errBox.classList.remove("hidden");
    errBox.innerHTML =
      "<strong>" +
      PG.t("errors.sessions_failed") +
      "</strong><p>" +
      PG.t("errors.sessions_failed_text") +
      '</p><button type="button" class="btn btn-primary btn-sm" data-retry-sessions>' +
      PG.t("errors.sessions_failed_action") +
      "</button>";
    const retry = errBox.querySelector("[data-retry-sessions]");
    if (retry) retry.addEventListener("click", () => loadSessions());
  }

  async function loadSessions() {
    if (errBox) errBox.classList.add("hidden");
    try {
      const data = await PG.api("/auth/sesiones");
      ul.innerHTML = "";
      const items = (data.items || []).filter((s) => !s.revoked);
      if (!items.length) {
        const li = document.createElement("li");
        li.textContent = PG.t ? PG.t("profile.sessions_empty") || "—" : "—";
        ul.appendChild(li);
      }
      items.forEach((s) => {
        const li = document.createElement("li");
        li.textContent =
          (s.user_agent || "Dispositivo") + " · " + (s.ip || "IP no disponible") + " · " + (s.last_used_at || "");
        const b = document.createElement("button");
        b.className = "btn btn-light border btn-sm";
        b.type = "button";
        b.textContent = PG.t ? PG.t("profile.sessions_close_one") : "Cerrar";
        b.addEventListener("click", async () => {
          await PG.action(b, () => PG.api(`/auth/sesiones/${s.id}/cerrar`, { method: "POST", body: {} }));
          loadSessions();
        });
        li.appendChild(b);
        ul.appendChild(li);
      });
    } catch (e) {
      showSessionsError();
    }
  }
  loadSessions();

  const start = document.getElementById("totp-start");
  let secret = "";
  if (start) {
    start.addEventListener("click", async () => {
      try {
        const data = await PG.action(start, () => PG.api("/auth/totp/iniciar", { method: "POST", body: {} }));
        secret = data.secret;
        document.getElementById("totp-uri").textContent =
          (PG.t ? PG.t("profile.totp_add") : "") + data.uri;
        document.getElementById("totp-box").classList.remove("hidden");
      } catch (_) { /* toast ya mostrado */ }
    });
    document.getElementById("totp-ok").addEventListener("click", async () => {
      const btn = document.getElementById("totp-ok");
      try {
        const data = await PG.action(btn, () =>
          PG.api("/auth/totp/activar", {
            method: "POST",
            body: { secret, code: document.getElementById("totp-code").value },
          })
        );
        document.getElementById("backup-codes").textContent = (data.backup_codes || []).join("\n");
        document.getElementById("backup-box").classList.remove("hidden");
        document.getElementById("totp-msg").textContent = PG.t ? PG.t("profile.totp_done") : "";
      } catch (err) {
        document.getElementById("totp-msg").textContent =
          (err.data && err.data.message) || (PG.t ? PG.t("profile.totp_bad") : "");
      }
    });
  }
  const closeAll = document.getElementById("close-all");
  if (closeAll) {
    closeAll.addEventListener("click", async () => {
      try {
        await PG.action(closeAll, () => PG.api("/auth/sesiones/cerrar-todas", { method: "POST", body: {} }));
        window.location.href = "/ingresar";
      } catch (_) { /* toast ya mostrado */ }
    });
  }

  function markPrefsSaved() {
    const msg = document.getElementById("prefs-msg");
    if (!msg) return;
    msg.hidden = false;
  }

  const theme = window.VigiaTheme ? window.VigiaTheme.current() : localStorage.getItem("vigia.theme") || "auto";
  const themeInput = document.querySelector(`input[name="theme"][value="${theme}"]`);
  if (themeInput) themeInput.checked = true;
  document.querySelectorAll('input[name="theme"]').forEach((el) => {
    el.addEventListener("change", () => {
      // Cambia data-theme y data-bs-theme a la vez: toda la vista, no solo una parte.
      if (window.VigiaTheme) window.VigiaTheme.set(el.value);
      else localStorage.setItem("vigia.theme", el.value);
      markPrefsSaved();
    });
  });

  const motion = document.getElementById("pref-motion");
  if (motion) {
    motion.checked = localStorage.getItem("vigia.motion") === "reduce";
    motion.addEventListener("change", () => {
      localStorage.setItem("vigia.motion", motion.checked ? "reduce" : "full");
      document.documentElement.dataset.motion = motion.checked ? "reduce" : "full";
      markPrefsSaved();
    });
  }

  const sound = document.getElementById("pref-sound");
  if (sound) {
    sound.checked = localStorage.getItem("vigia.sound") === "on";
    sound.addEventListener("change", () => {
      localStorage.setItem("vigia.sound", sound.checked ? "on" : "off");
      markPrefsSaved();
    });
  }
})();