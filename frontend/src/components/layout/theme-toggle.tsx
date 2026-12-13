"use client";

import { Moon, Sun } from "lucide-react";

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
  const textClass = "sr-only md:not-sr-only";
  return (
    <button
      type="button"
      onClick={switchTheme}
      className="cursor-pointer rounded-md px-3 py-2 text-sm outline-none hover:bg-sidebar-accent focus-visible:ring-3 focus-visible:ring-ring/50 md:w-full"
    >
      <span className="flex items-center gap-2.5 dark:hidden">
        <Moon className="size-4" aria-hidden />
        <span className={textClass}>Dark mode</span>
      </span>
      <span className="hidden items-center gap-2.5 dark:flex">
        <Sun className="size-4" aria-hidden />
        <span className={textClass}>Light mode</span>
      </span>
    </button>
  );
}
