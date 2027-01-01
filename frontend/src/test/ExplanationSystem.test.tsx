import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  ConfidenceIndicator,
  DataSourceLabel,
  LimitationNotice,
  MethodologyPanel,
  MetricInfoTooltip,
  SampleSizeIndicator,
} from "../components/ExplanationSystem";
import { GlossaryDrawer } from "../components/GlossaryDrawer";

describe("Phase 13 Explanation System", () => {
  it("opens metric tooltip on click and displays plain-English explanation", () => {
    render(<MetricInfoTooltip metricKey="log_loss" />);
    const btn = screen.getByRole("button", { name: /Explain Chronological Validation Log Loss/i });
    fireEvent.click(btn);
    expect(screen.getByRole("tooltip")).toHaveTextContent(/Lower is better/i);
  });

  it("renders source label, confidence pill, sample size warning, and methodology panel", () => {
    render(
      <div>
        <DataSourceLabel mode="HISTORICAL REPLAY" />
        <ConfidenceIndicator level="low" />
        <SampleSizeIndicator count={24} unit="balls" minReliable={60} />
        <LimitationNotice>Small sample caution.</LimitationNotice>
        <MethodologyPanel title="How Elo works">Elo updates after each match.</MethodologyPanel>
      </div>
    );
    expect(screen.getByText("HISTORICAL REPLAY")).toBeInTheDocument();
    expect(screen.getByText("low")).toBeInTheDocument();
    expect(screen.getByText(/\(thin\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Small sample caution/i)).toBeInTheDocument();
    expect(screen.queryByText(/Elo updates after each match/i)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /How Elo works/i }));
    expect(screen.getByText(/Elo updates after each match/i)).toBeInTheDocument();
  });

  it("renders GlossaryDrawer entries when open", () => {
    render(<GlossaryDrawer open={true} onClose={() => {}} />);
    expect(screen.getByText("Metrics & Methodology Glossary")).toBeInTheDocument();
    expect(screen.getByText("Team Elo Rating")).toBeInTheDocument();
    expect(screen.getByText("Small-Sample Adjustment (Shrinkage)")).toBeInTheDocument();
  });
});
