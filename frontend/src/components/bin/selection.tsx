"use client";

import { Trash2, Undo2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { createContext, type ReactNode, use, useState } from "react";

import { ConfirmDialog } from "@/components/bin/confirm-dialog";
import { Button } from "@/components/ui/button";
import { changeMany, getIds } from "@/lib/bin-client";
import type { BinKind, BinTarget } from "@/types/api";

const keyOf = ({ kind, id }: BinTarget) => `${kind}-${id}`;

const SelectionContext = createContext<{
  selected: Map<string, BinTarget>;
  toggle: (items: BinTarget[], on: boolean) => void;
} | null>(null);

function useSelection() {
  const selection = use(SelectionContext);
  if (!selection) throw new Error("This needs a Selection around it.");
  return selection;
}

type SelectionProps = {
  /** The records on this page. */
  items: BinTarget[];
  /** What to call them, such as ["request", "requests"]. */
  nouns: [one: string, many: string];
  /** For lists with several pages: how many records there are, and where to get their IDs. */
  everything?: { total: number; kind: BinKind; path: string };
  /** For records that are already in the bin. */
  inBin?: boolean;
  children: ReactNode;
};

/**
 * Lets people select several records in a list, and delete or restore them together.
 * The selection starts again when the list changes, so nothing out of sight stays selected.
 */
export function Selection(props: SelectionProps) {
  const list = [props.everything?.path, props.everything?.total, ...props.items.map(keyOf)];
  return <SelectionList key={list.join()} {...props} />;
}

function SelectionList({ items, nouns, everything, inBin = false, children }: SelectionProps) {
  const router = useRouter();
  const [selected, setSelected] = useState<Map<string, BinTarget>>(new Map());
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const count = selected.size;
  const pageCount = items.filter((item) => selected.has(keyOf(item))).length;
  const total = everything?.total ?? items.length;
  const hasMore = total > items.length;
  const amount = (number: number) =>
    `${number.toLocaleString("en")} ${nouns[number === 1 ? 0 : 1]}`;
  const withImport = [...selected.values()].some(({ kind }) => kind === "import");

  function toggle(targets: BinTarget[], on: boolean) {
    setError(null);
    setSelected((current) => {
      const next = new Map(current);
      for (const { kind, id } of targets) {
        if (on) next.set(keyOf({ kind, id }), { kind, id });
        else next.delete(keyOf({ kind, id }));
      }
      return next;
    });
  }

  async function selectEverything({ kind, path }: NonNullable<typeof everything>) {
    setBusy(true);
    const ids = await getIds(path);
    setBusy(false);
    if (ids)
      toggle(
        ids.map((id) => ({ kind, id })),
        true,
      );
    else setError("They couldn't be selected. Try again.");
  }

  async function change(action: "delete" | "restore" | "delete_for_good") {
    const failure = await changeMany(action, [...selected.values()]);
    if (failure) return failure;
    setSelected(new Map());
    router.refresh();
    return null;
  }

  async function restore() {
    setBusy(true);
    const failure = await change("restore");
    setBusy(false);
    setError(failure);
  }

  return (
    <SelectionContext value={{ selected, toggle }}>
      <div
        role="group"
        aria-label="Selection"
        className="mb-2 flex min-h-8 flex-wrap items-center gap-2 px-2 text-sm"
      >
        <label className="mr-2 flex items-center gap-2 py-1">
          <input
            type="checkbox"
            className="size-4 accent-primary"
            ref={(box) => {
              if (box) box.indeterminate = pageCount > 0 && pageCount < items.length;
            }}
            checked={pageCount === items.length}
            onChange={(event) => {
              // Clearing it also clears what was selected on other pages.
              if (event.target.checked) toggle(items, true);
              else setSelected(new Map());
            }}
          />
          {hasMore ? "Select all on this page" : "Select all"}
        </label>
        <span role="status" className="text-muted-foreground tabular-nums">
          {count > 0 && `${count.toLocaleString("en")} selected`}
        </span>
        {count > 0 && (
          <>
            {everything && hasMore && count < total && (
              <Button
                variant="ghost"
                size="sm"
                disabled={busy}
                onClick={() => selectEverything(everything)}
              >
                Select all {amount(total)}
              </Button>
            )}
            {inBin && (
              <Button variant="outline" size="sm" disabled={busy} onClick={restore}>
                <Undo2 aria-hidden />
                Restore selected
              </Button>
            )}
            <ConfirmDialog
              trigger={<Button variant="outline" size="sm" disabled={busy} />}
              title={`Delete ${amount(count)}${inBin ? " for good" : ""}?`}
              description={
                <>
                  {withImport &&
                    "Deleting an import also removes all of its requests and reports. "}
                  {inBin
                    ? "This can't be undone."
                    : "You can restore deleted items from the bin for one day. After that, they are deleted for good."}
                </>
              }
              confirmText={inBin ? "Yes, delete for good" : "Yes, delete"}
              onConfirm={() => change(inBin ? "delete_for_good" : "delete")}
            >
              <Trash2 aria-hidden />
              {inBin ? "Delete selected for good" : "Delete selected"}
            </ConfirmDialog>
          </>
        )}
        {error && (
          <span role="alert" className="text-destructive">
            {error}
          </span>
        )}
      </div>
      {children}
    </SelectionContext>
  );
}

/** The checkbox of one record. */
export function SelectBox({ kind, id, name }: BinTarget & { name: string }) {
  const { selected, toggle } = useSelection();
  return (
    // Above the link that covers a whole row, with some room around the box.
    <label className="relative z-10 -m-2 flex w-fit p-2">
      <input
        type="checkbox"
        className="size-4 accent-primary"
        aria-label={`Select ${name}`}
        checked={selected.has(keyOf({ kind, id }))}
        onChange={(event) => toggle([{ kind, id }], event.target.checked)}
      />
    </label>
  );
}
