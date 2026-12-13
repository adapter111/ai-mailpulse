/** The title at the top of a page, with room for buttons or tabs beside it. */
export function PageHeader({
  title,
  description,
  children,
}: {
  title: React.ReactNode;
  description?: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-10 gap-y-6 pt-10 pb-6 md:pt-14 md:pb-8">
      <div className="flex min-w-0 max-w-3xl flex-col gap-3">
        <h1 className="font-heading text-4xl leading-[1.1] tracking-tight text-balance break-words md:text-5xl">
          {title}
        </h1>
        {description && <p className="text-lg text-pretty text-muted-foreground">{description}</p>}
      </div>
      {children}
    </header>
  );
}
