import { lazy, Suspense, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  CalendarDays,
  Compass,
  Cpu,
  Database,
  Dices,
  History,
  LayoutDashboard,
  Layers,
  Menu,
  Microscope,
  PanelLeftClose,
  PanelLeftOpen,
  Scale,
  Shield,
  ShieldAlert,
  Sparkles,
  Swords,
  TrendingUp,
  Trophy,
  Users,
  X,
} from "lucide-react";
import { type DataSourceMode } from "./components/ExplanationSystem";
import { PageHeader } from "./components/PageHeader";
import { GlossaryDrawer } from "./components/GlossaryDrawer";
import { LoadingView } from "./components/StateViews";

// Route-level code splitting for faster initial load
const OverviewPage = lazy(() => import("./pages/OverviewPage"));
const UpdatedPredictionsPage = lazy(() => import("./pages/UpdatedPredictionsPage"));
const FixturesPage = lazy(() => import("./pages/FixturesPage"));
const TeamAnalyticsPage = lazy(() => import("./pages/TeamAnalyticsPage"));
const SquadsPage = lazy(() => import("./pages/SquadsPage"));
const PlayersPage = lazy(() => import("./pages/PlayersPage"));
const StrategyCentrePage = lazy(() => import("./pages/StrategyCentrePage"));
const MatchPredictorPage = lazy(() => import("./pages/MatchPredictorPage"));
const SimulatorPage = lazy(() => import("./pages/SimulatorPage"));
const ScenarioAnalysisPage = lazy(() => import("./pages/ScenarioAnalysisPage"));
const MatchIntelligencePage = lazy(() => import("./pages/MatchIntelligencePage"));
const HistoricalBacktestPage = lazy(() => import("./pages/HistoricalBacktestPage"));
const ModelInsightsPage = lazy(() => import("./pages/ModelInsightsPage"));
const ModelRobustnessPage = lazy(() => import("./pages/ModelRobustnessPage"));
const DriftIntelligencePage = lazy(() => import("./pages/DriftIntelligencePage"));
const ExplainabilityPage = lazy(() => import("./pages/ExplainabilityPage"));
const CalibrationIntelligencePage = lazy(() => import("./pages/CalibrationIntelligencePage"));
const DataFreshnessPage = lazy(() => import("./pages/DataFreshnessPage"));

type PageKey =
  | "overview"
  | "updated"
  | "fixtures"
  | "teams"
  | "squads"
  | "players"
  | "strategy"
  | "predictor"
  | "simulator"
  | "scenarios"
  | "match-intel"
  | "historical"
  | "models"
  | "robustness"
  | "drift"
  | "explainability"
  | "calibration"
  | "data";

interface NavItem {
  key: PageKey;
  label: string;
  description: string;
  icon: typeof LayoutDashboard;
  sourceMode: DataSourceMode;
}

interface NavGroup {
  title: string;
  items: NavItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    title: "Overview",
    items: [
      {
        key: "overview",
        label: "Dashboard",
        description: "Baseline IPL 2027 championship estimates, team ratings, and validation snapshot.",
        icon: LayoutDashboard,
        sourceMode: "SIMULATED DATA",
      },
      {
        key: "updated",
        label: "2027 Predictions",
        description: "Historical-only vs squad-aware championship projections and uncertainty bands.",
        icon: Sparkles,
        sourceMode: "SIMULATED DATA",
      },
      {
        key: "fixtures",
        label: "Match Centre",
        description: "Official IPL 2027 fixture status, pre-toss vs post-toss predictor, and history.",
        icon: CalendarDays,
        sourceMode: "HISTORICAL DATA",
      },
    ],
  },
  {
    title: "Team & Player Analytics",
    items: [
      {
        key: "teams",
        label: "Teams",
        description: "Historical franchise Elo trajectories, phase splits, and head-to-head records.",
        icon: BarChart3,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "squads",
        label: "Squads",
        description: "Verified IPL 2027 rosters, role coverage, overseas balance, and squad strength.",
        icon: Shield,
        sourceMode: "VERIFIED SQUAD",
      },
      {
        key: "players",
        label: "Players",
        description: "Individual batting, bowling, and phase profiles with minimum-sample guards.",
        icon: Users,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "strategy",
        label: "Strategy Centre",
        description: "Shrinkage-backed batting/bowling strategy, matchups, partnerships, and tactical simulator.",
        icon: Compass,
        sourceMode: "HISTORICAL DATA",
      },
    ],
  },
  {
    title: "Prediction & Simulation",
    items: [
      {
        key: "predictor",
        label: "Match Predictor",
        description: "Symmetric head-to-head win probability estimator using pre-match features.",
        icon: Swords,
        sourceMode: "SIMULATED DATA",
      },
      {
        key: "simulator",
        label: "Simulator",
        description: "Configurable Monte Carlo tournament simulation across league and playoffs.",
        icon: Dices,
        sourceMode: "SIMULATED DATA",
      },
      {
        key: "scenarios",
        label: "Scenario Analysis",
        description: "Sensitivity comparison across neutral, variance, and Elo strength assumptions.",
        icon: Layers,
        sourceMode: "SIMULATED DATA",
      },
      {
        key: "match-intel",
        label: "Live Replay",
        description: "Ball-by-ball replay, dynamic win probability, momentum, and free provider status.",
        icon: Activity,
        sourceMode: "HISTORICAL REPLAY",
      },
    ],
  },
  {
    title: "Research & Validation",
    items: [
      {
        key: "historical",
        label: "Historical Backtesting",
        description: "17-season pre-season backtests, champion rankings, and points-table reconstruction.",
        icon: History,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "models",
        label: "Model Insights",
        description: "Phase 3 model comparison, probability calibration, and strict anti-leakage design.",
        icon: Cpu,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "robustness",
        label: "Robustness & Uncertainty",
        description: "Bootstrap confidence intervals, feature drift, availability sensitivity, and diagnostics.",
        icon: ShieldAlert,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "drift",
        label: "Drift Intelligence",
        description: "PSI feature shifts, Page-Hinkley error monitoring, adaptive Elo comparison, and safe rollback.",
        icon: TrendingUp,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "explainability",
        label: "Explainability",
        description: "Exact logistic attributions, held-out permutation importance, and sensitivity explorer.",
        icon: Microscope,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "calibration",
        label: "Calibration",
        description: "Walk-forward probability calibration, reliability diagrams, and governance audit.",
        icon: Scale,
        sourceMode: "HISTORICAL DATA",
      },
      {
        key: "data",
        label: "Data & Sources",
        description: "Local canonical artifact SHA-256 hashes, squad verification, and source monitoring.",
        icon: Database,
        sourceMode: "HISTORICAL DATA",
      },
    ],
  },
];

const ALL_ITEMS = NAV_GROUPS.flatMap((g) => g.items.map((item) => ({ ...item, group: g.title })));

export default function App() {
  const [page, setPage] = useState<PageKey>("overview");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [glossaryOpen, setGlossaryOpen] = useState(false);

  const activeMeta = ALL_ITEMS.find((i) => i.key === page) ?? ALL_ITEMS[0];

  const handleSelect = (key: PageKey) => {
    setPage(key);
    setMobileOpen(false);
  };

  const renderPage = () => {
    switch (page) {
      case "overview": return <OverviewPage />;
      case "updated": return <UpdatedPredictionsPage />;
      case "fixtures": return <FixturesPage />;
      case "teams": return <TeamAnalyticsPage />;
      case "squads": return <SquadsPage />;
      case "players": return <PlayersPage />;
      case "strategy": return <StrategyCentrePage />;
      case "predictor": return <MatchPredictorPage />;
      case "simulator": return <SimulatorPage />;
      case "scenarios": return <ScenarioAnalysisPage />;
      case "match-intel": return <MatchIntelligencePage />;
      case "historical": return <HistoricalBacktestPage />;
      case "models": return <ModelInsightsPage />;
      case "robustness": return <ModelRobustnessPage />;
      case "drift": return <DriftIntelligencePage />;
      case "explainability": return <ExplainabilityPage />;
      case "calibration": return <CalibrationIntelligencePage />;
      case "data": return <DataFreshnessPage />;
    }
  };

  const navBody = (isMobile: boolean) => (
    <div className="flex h-full flex-col sidebar-pastel">
      <div className="flex items-center justify-between border-b border-indigo-200/50 px-4 py-4">
        <div className="flex items-center gap-2.5 overflow-hidden">
          <div
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-indigo-200/70 text-[#0F766E]"
            style={{ background: "linear-gradient(135deg, #DBEAFE 0%, #EDE9FE 55%, #CCFBF1 100%)" }}
          >
            <Trophy className="h-4 w-4" aria-hidden="true" />
          </div>
          {(!collapsed || isMobile) && (
            <div className="truncate">
              <h1 className="text-sm font-semibold tracking-tight text-[#1E293B]">IPL 2027 Predictor</h1>
              <p className="text-[11px] text-[#64748B]">Cricket Analytics Platform</p>
            </div>
          )}
        </div>
        {isMobile ? (
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
            className="rounded-lg p-1.5 text-[#64748B] hover:bg-white/60 hover:text-[#1E293B]"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setCollapsed((v) => !v)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="rounded-lg p-1 text-[#64748B] hover:bg-white/60 hover:text-[#1E293B]"
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </button>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4" aria-label="Main navigation">
        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            {(!collapsed || isMobile) && (
              <div className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-wider text-[#64748B]">
                {group.title}
              </div>
            )}
            <div className="space-y-0.5">
              {group.items.map(({ key, label, icon: Icon }) => {
                const active = page === key;
                return (
                  <button
                    key={key}
                    type="button"
                    onClick={() => handleSelect(key)}
                    title={collapsed && !isMobile ? label : undefined}
                    aria-current={active ? "page" : undefined}
                    className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-xs font-medium transition-colors ${
                      active
                        ? "nav-item-active font-semibold"
                        : "text-[#475569] hover:bg-white/55 hover:text-[#1E293B] border border-transparent"
                    } ${collapsed && !isMobile ? "justify-center" : ""}`}
                  >
                    <Icon
                      className={`h-4 w-4 shrink-0 ${active ? "text-[#0F766E]" : "text-[#64748B]"}`}
                      aria-hidden="true"
                    />
                    {(!collapsed || isMobile) && <span className="truncate">{label}</span>}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-indigo-200/50 p-2.5">
        <button
          type="button"
          onClick={() => setGlossaryOpen(true)}
          aria-label="Open metrics glossary"
          className={`flex w-full items-center gap-2 rounded-xl border border-indigo-200/60 bg-white/65 px-2.5 py-2 text-xs font-medium text-[#1E293B] hover:bg-white ${
            collapsed && !isMobile ? "justify-center" : ""
          }`}
        >
          <BookOpen className="h-4 w-4 shrink-0 text-[#7C3AED]" aria-hidden="true" />
          {(!collapsed || isMobile) && <span>Metrics Glossary</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex flex-col lg:flex-row text-[#1E293B]">
      {/* Mobile top bar */}
      <div className="flex items-center justify-between border-b border-indigo-200/50 sidebar-pastel px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2">
          <Trophy className="h-4 w-4 text-[#0F766E]" aria-hidden="true" />
          <span className="text-sm font-semibold text-[#1E293B]">IPL 2027 Predictor</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-label="Open navigation menu"
          className="rounded-lg border border-indigo-200/60 bg-white/60 p-1.5 text-[#475569] hover:bg-white"
        >
          <Menu className="h-4 w-4" />
        </button>
      </div>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-[#1E293B]/30" onClick={() => setMobileOpen(false)} aria-hidden="true" />
          <aside className="relative z-10 h-full w-64 border-r border-indigo-200/50 sidebar-pastel shadow-xl">
            {navBody(true)}
          </aside>
        </div>
      )}

      {/* Desktop collapsible sidebar */}
      <aside
        className={`hidden lg:flex lg:flex-col shrink-0 border-r border-indigo-200/50 sidebar-pastel transition-all duration-150 ${
          collapsed ? "lg:w-16" : "lg:w-64"
        }`}
      >
        <div className="sticky top-0 h-screen">{navBody(false)}</div>
      </aside>

      {/* Main content area */}
      <main className="flex-1 min-w-0 px-4 py-6 sm:px-6 lg:px-8 max-w-7xl mx-auto w-full">
        <PageHeader
          group={activeMeta.group}
          title={activeMeta.label}
          description={activeMeta.description}
          sourceMode={activeMeta.sourceMode}
        />
        <Suspense fallback={<LoadingView label={`Loading ${activeMeta.label}...`} />}>
          {renderPage()}
        </Suspense>
      </main>

      <GlossaryDrawer open={glossaryOpen} onClose={() => setGlossaryOpen(false)} />
    </div>
  );
}
