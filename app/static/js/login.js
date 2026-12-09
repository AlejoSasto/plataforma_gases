/* Ingresar: campos obligatorios bajo el campo y botón ocupado. El envío es POST nativo. */
(function () {
  const form = document.getElementById("login-form");
  if (!form) return;
  form.addEventListener("submit", (event) => {
    PG.clearErrors(form);
    const missing = Array.from(form.querySelectorAll("input[required]")).filter((el) => !el.value.trim());
    missing.forEach((el) => {
      const label = form.querySelector(`label[for="${el.id}"]`);
      PG.fieldError(el, PG.t("errors.form_required", { campo: label ? label.textContent.trim().toLowerCase() : "" }));
    });
    if (missing.length) {
      event.preventDefault();
      PG.focusFirstError(form);
      return;
    }
    const submit = form.querySelector("button[type=submit]");
    PG.busy(submit, submit.getAttribute("data-busy-label"));
  });
  window.addEventListener("pageshow", () => PG.idle(form.querySelector("button[type=submit]")));
})();
