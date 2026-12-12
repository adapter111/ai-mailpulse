"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { filterKeys, filterOptions } from "@/lib/request-filters";

/** Filters live in the page address, so results can be bookmarked and the Back button works. */
export function RequestFilters({ current }: { current: string }) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const params = new URLSearchParams(current);
  const active = [...params.keys()].some((key) => key !== "page");

  function apply(key: string, value: string) {
    const next = new URLSearchParams(current);
    if (value) next.set(key, value);
    else next.delete(key);
    next.delete("page");
    startTransition(() => router.push(`/requests?${next}`));
  }

  return (
    <div className="flex flex-wrap items-center gap-2" aria-busy={pending}>
      <form
        role="search"
        className="flex w-full gap-2 sm:w-auto"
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
          placeholder="Message, summary or ID"
          aria-label="Search requests"
          className="sm:w-60"
        />
        <Button type="submit" variant="outline">
          Search
        </Button>
      </form>
      {filterKeys.map((key) => (
        <NativeSelect
          key={key}
          aria-label={filterOptions[key].label}
          value={params.get(key) ?? ""}
          onChange={(event) => apply(key, event.target.value)}
        >
          <NativeSelectOption value="">{filterOptions[key].any}</NativeSelectOption>
          {Object.entries(filterOptions[key].options).map(([value, label]) => (
            <NativeSelectOption key={value} value={value}>
              {label}
            </NativeSelectOption>
          ))}
        </NativeSelect>
      ))}
      <label className="flex items-center gap-2 px-1 text-sm">
        <input
          type="checkbox"
          className="size-4 accent-primary"
          checked={params.has("needs_review")}
          onChange={(event) => apply("needs_review", event.target.checked ? "true" : "")}
        />
        Needs review
      </label>
      {active && (
        <Button
          variant="ghost"
          onClick={() => startTransition(() => router.push("/requests"))}
        >
          Clear
        </Button>
      )}
    </div>
  );
}
