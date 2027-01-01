import { useState } from "react";
import {
  Activity,
  BarChart3,
  CalendarDays,
  Compass,
  Cpu,
  Database,
  Dices,
  History,
  LayoutDashboard,
  Layers,
  Shield,
  ShieldAlert,
  Sparkles,
  Swords,
  Trophy,
  Users,
} from "lucide-react";
import OverviewPage from "./pages/OverviewPage";
import TeamAnalyticsPage from "./pages/TeamAnalyticsPage";
import MatchPredictorPage from "./pages/MatchPredictorPage";
import SimulatorPage from "./pages/SimulatorPage";
import ScenarioAnalysisPage from "./pages/ScenarioAnalysisPage";
import HistoricalBacktestPage from "./pages/HistoricalBacktestPage";
import ModelInsightsPage from "./pages/ModelInsightsPage";
import SquadsPage from "./pages/SquadsPage";
import PlayersPage from "./pages/PlayersPage";
import UpdatedPredictionsPage from "./pages/UpdatedPredictionsPage";
import ModelRobustnessPage from "./pages/ModelRobustnessPage";
import FixturesPage from "./pages/FixturesPage";
import DataFreshnessPage from "./pages/DataFreshnessPage";
import MatchIntelligencePage from "./pages/MatchIntelligencePage";
import StrategyCentrePage from "./pages/StrategyCentrePage";

type PageKey =
  | "overview"
  | "strategy"
  | "match-intel"
  | "fixtures"
  | "data"
  | "squads"
  | "players"
  | "updated"
  | "robustness"
  | "teams"
  | "predictor"
  | "simulator"
  | "scenarios"
  | "historical"
  | "models";

const NAV_ITEMS: { key: PageKey; label: string; icon: typeof LayoutDashboard }[] = [
  { key: "overview", label: "Overview", icon: LayoutDashboard },
  { key: "strategy", label: "Strategy Centre", icon: Compass },
  { key: "match-intel", label: "Live Replay", icon: Activity },
  { key: "fixtures", label: "Match Centre", icon: CalendarDays },
  { key: "updated", label: "2027 Estimates", icon: Sparkles },
  { key: "robustness", label: "Robustness", icon: ShieldAlert },
  { key: "squads", label: "IPL 2027 Squads", icon: Shield },
  { key: "players", label: "Players", icon: Users },
  { key: "data", label: "Data & Sources", icon: Database },
  { key: "teams", label: "Team Analytics", icon: BarChart3 },
  { key: "predictor", label: "Match Predictor", icon: Swords },
  { key: "simulator", label: "Simulator", icon: Dices },
  { key: "scenarios", label: "Scenarios", icon: Layers },
  { key: "historical", label: "Backtesting", icon: History },
  { key: "models", label: "Model Insights", icon: Cpu },
];

export default function App() {
  const [page, setPage] = useState<PageKey>("overview");

  const renderPage = () => {
    switch (page) {
      case "overview": return <OverviewPage />;
      case "strategy": return <StrategyCentrePage />;
      case "match-intel": return <MatchIntelligencePage />;
      case "fixtures": return <FixturesPage />;
      case "data": return <DataFreshnessPage />;
      case "updated": return <UpdatedPredictionsPage />;
      case "robustness": return <ModelRobustnessPage />;
      case "squads": return <SquadsPage />;
      case "players": return <PlayersPage />;
      case "teams": return <TeamAnalyticsPage />;
      case "predictor": return <MatchPredictorPage />;
      case "simulator": return <SimulatorPage />;
      case "scenarios": return <ScenarioAnalysisPage />;
      case "historical": return <HistoricalBacktestPage />;
      case "models": return <ModelInsightsPage />;
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <aside className="border-b border-slate-800/80 bg-navy-900/90 lg:w-64 lg:border-b-0 lg:border-r lg:min-h-screen flex flex-col">
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-slate-800/80">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-violet-600 text-white">
            <Trophy className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white">IPL 2027 Predictor</h1>
            <p className="text-[11px] text-slate-400">Academic Analytics Suite</p>
          </div>
        </div>
        <nav className="flex flex-wrap lg:flex-col gap-1 p-3">
          {NAV_ITEMS.map(({ key, label, icon: Icon }) => {
            const active = page === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setPage(key)}
                className={`flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                  active
                    ? "bg-sky-500/15 text-sky-400 border border-sky-500/30"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-100 border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      <main className="flex-1 p-5 lg:p-8 max-w-7xl mx-auto w-full">
        {renderPage()}
      </main>
    </div>
  );
}
