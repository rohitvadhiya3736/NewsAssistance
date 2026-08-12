import type { ReactNode } from "react";

export function Panel({
  title,
  children,
  className = "",
  right,
}: {
  title?: string;
  children: ReactNode;
  className?: string;
  right?: ReactNode;
}) {
  return (
    <section className={`rounded-lg border border-panelBorder bg-panel p-4 ${className}`}>
      {title && (
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-muted">{title}</h2>
          {right}
        </div>
      )}
      {children}
    </section>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return <p className="text-sm text-bearish">{message}</p>;
}

export function LoadingNote({ label = "Loading…" }: { label?: string }) {
  return <p className="text-sm text-muted animate-pulse">{label}</p>;
}
