import type { Metadata } from "next";
import { Onest, Source_Serif_4 } from "next/font/google";

import { SiteHeader } from "@/components/layout/site-header";
import { ThemeScript } from "@/components/layout/theme-script";

import "./globals.css";

// Messages can be in many languages.
const onest = Onest({ variable: "--font-onest", subsets: ["latin", "latin-ext", "cyrillic"] });

const sourceSerif = Source_Serif_4({
  variable: "--font-source-serif",
  subsets: ["latin", "latin-ext", "cyrillic"],
  axes: ["opsz"],
});

export const metadata: Metadata = {
  title: { default: "Ops Assistant", template: "%s · Ops Assistant" },
  description: "Turn raw customer messages into structured insights and recommended actions.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${onest.variable} ${sourceSerif.variable} antialiased`}
      // ThemeScript adds a class before React starts.
      suppressHydrationWarning
    >
      <head>
        <ThemeScript />
      </head>
      <body className="flex min-h-dvh flex-col">
        <SiteHeader />
        <main className="mx-auto flex w-full max-w-[88rem] min-w-0 flex-1 flex-col gap-4 px-4 pb-16 md:px-8">
          {children}
        </main>
      </body>
    </html>
  );
}
