"use client";

function switchTheme() {
  const dark = document.documentElement.classList.toggle("dark");
  try {
    localStorage.setItem("theme", dark ? "dark" : "light");
  } catch {
    // Storage is blocked, so the choice lasts until the page is reloaded.
  }
}

/** Both labels are always in the page; the theme decides which one is shown. */
export function ThemeToggle() {
  return (
    <button
      type="button"
      onClick={switchTheme}
      className="cursor-pointer rounded-full border border-input px-4 py-1.5 text-[0.9375rem] outline-none transition-colors hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring"
    >
      <span className="dark:hidden">
        Dark<span className="sr-only"> mode</span>
      </span>
      <span className="hidden dark:inline">
        Light<span className="sr-only"> mode</span>
      </span>
    </button>
  );
}
