/* Jaay · choix du thème avant l'affichage (évite le flash blanc en mode sombre).
   Fichier séparé : la politique CSP interdit les scripts en ligne. */
(function () {
  var t = null;
  try { t = localStorage.getItem("jaay-theme"); } catch (e) {}
  if (t !== "dark" && t !== "light") t = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  document.documentElement.dataset.theme = t;
})();
