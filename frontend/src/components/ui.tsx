import type { ReactNode } from "react";

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-950">{title}</h1>
        {description && <p className="mt-1 text-sm text-slate-500">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-xl border border-slate-200 bg-white ${className}`}>{children}</section>;
}

export function StatusBadge({ value }: { value: string }) {
  const styles: Record<string, string> = {
    OPEN: "bg-blue-50 text-blue-700 ring-blue-600/20",
    IN_PROGRESS: "bg-violet-50 text-violet-700 ring-violet-600/20",
    WAITING_FOR_CUSTOMER: "bg-amber-50 text-amber-700 ring-amber-600/20",
    RESOLVED: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
    CLOSED: "bg-slate-100 text-slate-600 ring-slate-500/20",
  };
  return (
    <span className={`inline-flex rounded-md px-2 py-1 text-xs font-semibold ring-1 ring-inset ${styles[value] ?? "bg-slate-100 text-slate-600"}`}>
      {value.replaceAll("_", " ")}
    </span>
  );
}

export function PriorityBadge({ value }: { value: string }) {
  const styles: Record<string, string> = {
    LOW: "text-slate-600",
    MEDIUM: "text-blue-700",
    HIGH: "text-orange-700",
    URGENT: "text-red-700",
  };
  return <span className={`text-xs font-semibold ${styles[value] ?? "text-slate-600"}`}>{value}</span>;
}

export function LoadingBlock({ label = "Loading" }: { label?: string }) {
  return (
    <div className="flex min-h-48 items-center justify-center text-sm text-slate-500">
      <div className="mr-3 h-5 w-5 animate-spin rounded-full border-2 border-slate-200 border-t-blue-600" />
      {label}
    </div>
  );
}
