/**
 * Sets the theme before the page is drawn, so it doesn't flash in the wrong colors. Uses the
 * saved choice, or the computer's setting if none was made, and follows later changes to either.
 */
const script = `(() => {
  const system = matchMedia("(prefers-color-scheme: dark)");
  const apply = () => {
    let saved = null;
    try { saved = localStorage.getItem("theme"); } catch {}
    document.documentElement.classList.toggle("dark", saved ? saved === "dark" : system.matches);
  };
  apply();
  system.addEventListener("change", apply);
  addEventListener("storage", apply);
})()`;

export function ThemeScript() {
  return <script dangerouslySetInnerHTML={{ __html: script }} />;
}
