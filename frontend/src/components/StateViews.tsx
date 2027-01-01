import { AlertTriangle, Loader2 } from "lucide-react";

export function LoadingView({ label = "Loading analytics..." }: { label?: string }) {
  return (
    <div className="panel flex items-center justify-center gap-3 py-14 text-slate-300" role="status">
      <Loader2 className="h-5 w-5 animate-spin text-sky-400" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}

export function ErrorView({ message }: { message: string }) {
  return (
    <div className="rounded-2xl border border-rose-500/40 bg-rose-950/30 p-5 text-rose-200" role="alert">
      <div className="flex items-center gap-2 font-semibold">
        <AlertTriangle className="h-5 w-5 text-rose-400" />
        Unable to load data
      </div>
      <p className="mt-1 text-sm text-rose-200/90">{message}</p>
    </div>
  );
}

export function EmptyView({ message }: { message: string }) {
  return (
    <div className="panel py-12 text-center text-sm text-slate-400">
      {message}
    </div>
  );
}
