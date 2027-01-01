import { useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { ErrorView, LoadingView } from "../components/StateViews";

export default function DataFreshnessPage() {
  const [fresh, setFresh] = useState<Record<string, unknown> | null>(null);
  const [verif, setVerif] = useState<Record<string, unknown> | null>(null);
  const [refreshMsg, setRefreshMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    Promise.all([
      fetch("/api/v1/data/freshness").then((r) => r.json()),
      fetch("/api/v1/squads/verification").then((r) => r.json()),
    ])
      .then(([f, v]) => {
        setFresh(f);
        setVerif(v);
      })
      .catch((e: Error) => setError(e.message));
  };

  useEffect(() => {
    load();
  }, []);

  const handleRefresh = async () => {
    const res = await fetch("/api/v1/data/refresh", { method: "POST" }).then((r) => r.json());
    setRefreshMsg(res.message);
    setFresh(res.freshness);
  };

  if (error) return <ErrorView message={error} />;
  if (!fresh || !verif) return <LoadingView label="Loading data freshness & verification..." />;

  const artifacts = fresh.artifacts as { name: string; status: string; sha256_short: string; size_bytes: number }[];
  const sources = fresh.external_sources as { source_name: string; url: string; coverage: string; status: string }[];
  const teams = verif.teams as { team_id: string; verified_count: number; overseas_count: number; overseas_cap_compliant: boolean; registry_match_pct: number; completeness_status: string }[];

  return (
    <div className="space-y-6">
      <div className="panel flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-white">Data Freshness, Sources &amp; Squad Verification</h2>
          <p className="text-xs text-slate-400">Safe monitoring policy: verified snapshots are never overwritten by failed or lower-confidence fetches.</p>
        </div>
        <button type="button" onClick={() => void handleRefresh()} className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-navy-950 hover:bg-emerald-400">
          <RefreshCw className="h-3.5 w-3.5" /> Check Refresh
        </button>
      </div>

      {refreshMsg && <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 px-4 py-2 text-xs text-emerald-300">{refreshMsg}</div>}

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3">External Sources Monitor</h3>
        <table className="w-full text-xs">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-1.5 text-left">Source</th>
              <th className="py-1.5 text-left">Coverage</th>
              <th className="py-1.5 text-left">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {sources.map((s) => (
              <tr key={s.source_name}>
                <td className="py-2 font-medium text-white">{s.source_name}</td>
                <td className="py-2 text-slate-400">{s.coverage}</td>
                <td className="py-2 text-sky-400">{s.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-1.5"><ShieldCheck className="h-4 w-4 text-emerald-400" /> IPL 2027 Squad Verification (Max 8 Overseas Cap)</h3>
        <table className="w-full text-xs">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-1.5 text-left">Team</th>
              <th className="py-1.5 text-right">Verified</th>
              <th className="py-1.5 text-right">Overseas</th>
              <th className="py-1.5 text-right">Registry %</th>
              <th className="py-1.5 text-left">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {teams.map((t) => (
              <tr key={t.team_id}>
                <td className="py-1.5 font-semibold text-white">{t.team_id}</td>
                <td className="py-1.5 text-right text-slate-300">{t.verified_count}</td>
                <td className="py-1.5 text-right text-sky-400">{t.overseas_count} / 8 {t.overseas_cap_compliant ? "✓" : "⚠"}</td>
                <td className="py-1.5 text-right text-slate-300">{t.registry_match_pct}%</td>
                <td className="py-1.5 text-slate-400">{t.completeness_status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3">Local Verified Artifacts (SHA-256)</h3>
        <table className="w-full text-xs">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-1.5 text-left">Artifact</th>
              <th className="py-1.5 text-left">Type</th>
              <th className="py-1.5 text-left">SHA-256</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {artifacts.map((a) => (
              <tr key={a.name}>
                <td className="py-1.5 text-white">{a.name}</td>
                <td className="py-1.5 text-slate-400">{a.status}</td>
                <td className="py-1.5 font-mono text-sky-400">{a.sha256_short || "MISSING"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
