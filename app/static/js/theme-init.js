/* Aplica tema claro/noche antes de pintar (CSP: sin scripts en línea). */
(function () {
  if (document.documentElement.getAttribute("data-theme") === "sala") {
    document.documentElement.setAttribute("data-bs-theme", "dark");
    return;
  }
  var saved = localStorage.getItem("vigia.theme");
  if (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches) saved = "noche";
  if (saved === "noche") {
    document.documentElement.setAttribute("data-theme", "noche");
    document.documentElement.setAttribute("data-bs-theme", "dark");
  } else {
    document.documentElement.setAttribute("data-bs-theme", "light");
  }
})();
