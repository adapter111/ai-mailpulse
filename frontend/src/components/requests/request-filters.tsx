"use client";

import { useRouter } from "next/navigation";
import { useId, useState, useTransition } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { languageLabel } from "@/lib/labels";
import { filterKeys, filterOptions, views } from "@/lib/request-filters";
import type { RequestStatus, RequestView } from "@/types/api";

/** Filters live in the page address, so results can be bookmarked and the Back button works. */
export function RequestFilters({
  current,
  languages,
}: {
  current: string;
  /** Languages that occur in the requests. */
  languages: string[];
}) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const params = new URLSearchParams(current);
  const view = (params.get("view") ?? "new") as RequestView;
  const language = params.get("language") ?? "";
  // Keep the chosen language in the menu, even if none of the requests use it anymore.
  const languageOptions = [...new Set(language ? [...languages, language] : languages)];
  const active = [...params.keys()].filter(
    (key) => !["page", "view", "search"].includes(key),
  ).length;
  const [open, setOpen] = useState(active > 0);
  const panelId = useId();

  function apply(key: string, value: string) {
    const next = new URLSearchParams(current);
    if (value) next.set(key, value);
    else next.delete(key);
    next.delete("page");
    startTransition(() => router.push(`/requests?${next}`));
  }

  return (
    <div className="gutter flex flex-col gap-3 pb-4" aria-busy={pending}>
      <form
        role="search"
        className="flex gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          apply("search", String(new FormData(event.currentTarget).get("search")).trim());
        }}
      >
        <Input
          type="search"
          name="search"
          maxLength={200}
          defaultValue={params.get("search") ?? ""}
          placeholder="Search"
          aria-label="Search by message, summary or ID"
        />
        <Button type="submit" variant="outline">
          Search
        </Button>
        <Button
          type="button"
          variant="outline"
          aria-expanded={open}
          aria-controls={panelId}
          onClick={() => setOpen(!open)}
        >
          Filter{active > 0 && ` (${active})`}
        </Button>
      </form>
      <div id={panelId} hidden={!open} className="grid grid-cols-2 gap-3 [&[hidden]]:hidden">
        {filterKeys
          // A tab with a single status has nothing to choose from.
          .filter((key) => key !== "status" || views[view].statuses.length > 1)
          .map((key) => (
            <NativeSelect
              key={key}
              className="w-full"
              aria-label={filterOptions[key].label}
              value={params.get(key) ?? ""}
              onChange={(event) => apply(key, event.target.value)}
            >
              <NativeSelectOption value="">{filterOptions[key].any}</NativeSelectOption>
              {Object.entries(filterOptions[key].options)
                .filter(
                  ([value]) =>
                    key !== "status" || views[view].statuses.includes(value as RequestStatus),
                )
                .map(([value, label]) => (
                  <NativeSelectOption key={value} value={value}>
                    {label}
                  </NativeSelectOption>
                ))}
            </NativeSelect>
          ))}
        {(languages.length > 1 || language) && (
          <NativeSelect
            className="w-full"
            aria-label="Language"
            value={language}
            onChange={(event) => apply("language", event.target.value)}
          >
            <NativeSelectOption value="">All languages</NativeSelectOption>
            {languageOptions.map((code) => (
              <NativeSelectOption key={code} value={code}>
                {languageLabel(code)}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        )}
        <label className="flex min-h-11 items-center gap-3">
          <input
            type="checkbox"
            className="size-4 accent-brand"
            checked={params.has("needs_review")}
            onChange={(event) => apply("needs_review", event.target.checked ? "true" : "")}
          />
          Needs review
        </label>
      </div>
      {(active > 0 || params.has("search")) && (
        <Button
          variant="link"
          className="h-auto self-start px-0 underline"
          onClick={() => startTransition(() => router.push(`/requests?view=${view}`))}
        >
          Clear search and filters
        </Button>
      )}
    </div>
  );
}
