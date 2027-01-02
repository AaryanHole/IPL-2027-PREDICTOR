import { AlertTriangle, Loader2 } from "lucide-react";

export function LoadingView({ label = "Loading analytics..." }: { label?: string }) {
  return (
    <div className="panel flex items-center justify-center gap-3 py-14 text-[#64748B]" role="status">
      <Loader2 className="h-5 w-5 animate-spin text-[#0F766E]" aria-hidden="true" />
      <span className="text-sm font-medium">{label}</span>
    </div>
  );
}

export function ErrorView({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-[#B91C1C]" role="alert">
      <div className="flex items-center gap-2 font-semibold">
        <AlertTriangle className="h-5 w-5 text-[#B91C1C]" aria-hidden="true" />
        Unable to load data
      </div>
      <p className="mt-1 text-sm text-red-800">{message}</p>
    </div>
  );
}

export function EmptyView({ message }: { message: string }) {
  return (
    <div className="panel py-12 text-center text-sm text-[#64748B]">
      {message}
    </div>
  );
}
