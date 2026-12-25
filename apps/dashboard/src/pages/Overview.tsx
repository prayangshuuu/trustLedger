import { useState } from "react";
import { type Insights, api, getStaffToken, portfolioInsights } from "../api/client";
import { useApi } from "../api/hooks";
import { Gauge } from "../components/Gauge";
import { Card, ErrorBox, GateBadge, Kpi, Loading } from "../components/ui";
import { num, pct } from "../lib/format";

function AiInsights() {
  const [data, setData] = useState<Insights | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const run = async () => {
    setBusy(true);
    setError("");
    try {
      setData(await portfolioInsights());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div style={{ marginTop: 16 }} data-testid="ai-insights" aria-live="polite">
      <Card title="AI portfolio insights">
        {data && <>
          <p><strong>{data.headline}</strong></p>
          <ul>{data.findings.map((f) => <li key={f}>{f}</li>)}</ul>
          {data.actions.length > 0 && <><strong>Suggested checks</strong><ul>{data.actions.map((a) => <li key={a}>{a}</li>)}</ul></>}
        </>}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn secondary" disabled={busy} onClick={() => void run()}>{busy ? "Analysing…" : data ? "Refresh insights" : "Explain these numbers"}</button>
        <p className="subtitle" style={{ margin: "10px 0 0" }}>AI-written from the totals on this page. Check it before acting.</p>
      </Card>
    </div>
  );
}

export default function Overview() {
  const { data, error, loading, reload } = useApi(api.overview, [], 10000);
  if (error) return <ErrorBox error={error} onRetry={reload} />;
  if (loading && !data) return <Loading />;
  if (!data) return null;
  const lift = data.inclusion;
  return (
    <>
      <h1>Overview</h1>
      <p className="subtitle">Live numbers from stored decisions (refreshes every 10 s).</p>
      <div className="grid kpis">
        <Kpi testId="kpi-applications" label="Applications" value={num(data.applications)} hint={`${num(data.decisions)} decisions`} />
        <Kpi testId="kpi-approval" label="Approval rate" value={pct(data.approval_rate)} hint={`${data.needs_review} in review`} />
        <Kpi testId="kpi-repayment" label="On-time repayment rate" value={pct(data.repayment_rate)} hint={`${num(data.repayments)} repayments`} />
        <Kpi
          testId="kpi-lift"
          label="Inclusion Lift"
          value={`+${pct(lift.newly_included_rate)}`}
          hint={`${num(lift.newly_included_count)} people the bank rule would reject`}
        />
      </div>
      <div className="grid two" style={{ marginTop: 16 }}>
        <Card title="Approvals: bank rule vs TrustLedger">
          <div className="grid" style={{ gridTemplateColumns: "repeat(2, minmax(0, 1fr))" }}>
            <Gauge value={lift.bank_rule_approval_rate} color="#8B94B5" label="Bank rule" />
            <Gauge value={lift.trustledger_approval_rate} label="TrustLedger" />
          </div>
          <p className="subtitle" style={{ marginTop: 8 }}>Bank rule: {lift.rule_description}</p>
        </Card>
        <Card title="Fairness gate (approval-rate gap ≤ 0.05)">
          <div style={{ fontSize: 36, lineHeight: 1.1, fontWeight: 650 }}>
            {data.approval_rate_gap.toFixed(3)} <GateBadge ok={data.fairness_ok} />
          </div>
          <p className="subtitle">The difference between the most and least approved groups. Average score {Math.round(data.avg_score ?? 0)}.</p>
          <table>
            <thead><tr><th>Band</th><th>Decisions</th></tr></thead>
            <tbody>{["Excellent", "Good", "Fair", "Building"].filter((b) => b in data.by_band).map((b) => <tr key={b}><td>{b}</td><td>{num(data.by_band[b])}</td></tr>)}</tbody>
          </table>
        </Card>
      </div>
      {getStaffToken() && <AiInsights />}
    </>
  );
}
