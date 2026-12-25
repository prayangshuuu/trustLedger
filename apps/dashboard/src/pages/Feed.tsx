import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useApi } from "../api/hooks";
import { Card, ErrorBox, Loading } from "../components/ui";
import { BAND_COLORS, GROUP_LABELS, dateTime, num, outcome, pct } from "../lib/format";

export default function Feed() {
  const { data, error, reload } = useApi(() => api.decisions(50), [], 5000);
  const navigate = useNavigate();
  if (error) return <ErrorBox error={error} onRetry={reload} />;
  if (!data) return <Loading />;
  return (
    <>
      <h1>Live decision feed</h1>
      <p className="subtitle">{num(data.total)} decisions, newest first. Updates every 5 seconds. Open a row to see the applicant.</p>
      <Card title="Latest 50">
        <table>
          <thead>
            <tr><th>Time</th><th>Score</th><th>Decision</th><th className="wide-only">Group</th><th className="wide-only">Top reasons</th></tr>
          </thead>
          <tbody>
            {data.items.map((d) => (
              <tr key={d.decision_id} className="clickable" onClick={() => navigate(`/applicant/${d.decision_id}`)}>
                <td><Link to={`/applicant/${d.decision_id}`} className="back-link" onClick={(e) => e.stopPropagation()}>{d.created_at ? dateTime(d.created_at) : "Open"}</Link></td>
                <td>
                  <strong className="score" style={{ color: BAND_COLORS[d.band] }}>{d.score}</strong> <small>{d.band}</small>
                </td>
                <td>
                  <span className={`badge ${outcome(d).tone}`}>{outcome(d).label}</span>
                  <br />
                  <small>{pct(d.p_repay)} likely to repay, cut-off {pct(d.threshold_used)}</small>
                </td>
                <td className="wide-only">{GROUP_LABELS[d.group] ?? d.group}</td>
                <td className="wide-only">
                  <div className="reasons">{d.reasons.slice(0, 3).map((r) => (
                    <div key={r.feature} className={r.kind === "good" ? "reason-good" : "reason-bad"}>
                      {r.kind === "good" ? "▲" : "▼"} {r.label}
                    </div>
                  ))}</div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </>
  );
}
