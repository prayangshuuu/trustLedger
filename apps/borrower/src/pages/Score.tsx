import { useNavigate } from "react-router-dom";
import { money } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { ScoreMeter, TLScaffold, bandColor } from "../ui";

export default function Score() {
  const s = useAppState();
  const navigate = useNavigate();
  const d = s.decision;
  if (d == null) return null;
  const band = d.band as string;
  return (
    <TLScaffold
      state={s}
      title={s.t("your_score")}
      intro={s.t("score_intro")}
      bottom={
        <button className="btn btn-filled" data-testid="see_reasons" onClick={() => navigate("/reasons")}>
          {s.t("why")}
        </button>
      }
    >
      <div className="score-hero" data-testid="band_chip">
        <ScoreMeter score={d.score as number} label={s.t(`band_${band}`)} lang={s.lang} color={bandColor(band)} />
      </div>
      <dl className="detail-list score-facts">
        <div><dt>{s.t("decision")}</dt><dd className={`status status-${s.result?.status}`}>{s.t(s.result?.status === "approved" && !(s.demoEnabled && s.personaKey !== "real_user") ? "assessment_eligible" : `status_${s.result?.status}`)}</dd></div>
        <div><dt>{s.t("requested_amount")}</dt><dd>{money(s.amount, s.lang)}</dd></div>
      </dl>
    </TLScaffold>
  );
}
