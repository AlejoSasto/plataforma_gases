/* Aplica tema claro/noche antes de pintar (CSP: sin scripts en línea).
 *
 * Preferencia guardada en localStorage "vigia.theme": "light" | "dark" | "auto".
 * Se aplica siempre a los DOS atributos: data-theme (tokens Vigía) y
 * data-bs-theme (componentes Bootstrap). Si solo cambia uno, la vista queda
 * pintada a medias. En "auto" se sigue el tema del sistema, también en vivo.
 */
(function () {
  var root = document.documentElement;
  if (root.getAttribute("data-theme") === "sala") {
    root.setAttribute("data-bs-theme", "dark");
    return;
  }
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function normalize(pref) {
    if (pref === "noche" || pref === "dark") return "dark";
    if (pref === "light" || pref === "claro") return "light";
    return "auto";
  }

  function apply(pref) {
    var mode = normalize(pref);
    var dark = mode === "dark" || (mode === "auto" && media && media.matches);
    if (dark) {
      root.setAttribute("data-theme", "noche");
      root.setAttribute("data-bs-theme", "dark");
    } else {
      root.removeAttribute("data-theme");
      root.setAttribute("data-bs-theme", "light");
    }
    try {
      document.dispatchEvent(new CustomEvent("vigia:theme", { detail: { dark: !!dark } }));
    } catch (_) { /* navegadores sin CustomEvent: solo falta repintar gráficos */ }
    return mode;
  }

  function current() {
    return normalize(localStorage.getItem("vigia.theme"));
  }

  apply(current());

  if (media) {
    var onChange = function () { if (current() === "auto") apply("auto"); };
    if (media.addEventListener) media.addEventListener("change", onChange);
    else if (media.addListener) media.addListener(onChange);
  }
  /* Otra pestaña cambió la preferencia. */
  window.addEventListener("storage", function (ev) {
    if (ev.key === "vigia.theme") apply(current());
  });

  window.VigiaTheme = {
    apply: apply,
    current: current,
    set: function (pref) {
      var mode = normalize(pref);
      localStorage.setItem("vigia.theme", mode);
      return apply(mode);
    },
  };
})();
