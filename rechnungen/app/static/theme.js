/* Theme vor dem ersten Rendern setzen – im <head> geladen, damit nichts aufblitzt (seit 1.13.1 als Datei: die CSP erlaubt keinen Inline-Code). */
(function () {
  var t = null;
  try { t = localStorage.getItem("theme"); } catch (e) {}
  if (t !== "light" && t !== "dark") t = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", t);
  var a = null;   /* seit 1.19.4: Akzentfarbe (Einstellungen → Über die App → Aussehen) */
  try { a = localStorage.getItem("akzent"); } catch (e) {}
  if (a === "gold" || a === "violett" || a === "blau") document.documentElement.setAttribute("data-akzent", a);
  var l = null;   /* seit 1.19.5: Menüleiste schmal/breit – gewählt per Knopf, sonst nach Fensterbreite */
  try { l = localStorage.getItem("leiste"); } catch (e) {}
  if (l === "schmal" || (l !== "breit" && matchMedia("(max-width: 1439px)").matches)) document.documentElement.classList.add("leiste-schmal");
})();
