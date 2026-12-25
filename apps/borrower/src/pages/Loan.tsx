import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Json } from "../lib/api";
import { money, num2, shortDate } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner, TLScaffold, useShowError } from "../ui";

export default function Loan() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [busy, setBusy] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const terms = s.loan?.terms as Json | undefined;
  const schedule = (s.loan?.schedule ?? []) as Json[];
  useEffect(() => {
    if (s.loan == null && s.applicationId) s.refreshLoan().catch(() => {}); // the page still works without the dates
  }, [s]);
  const demo = s.isDemoBorrower;

  const accept = async () => {
    setBusy(true);
    try {
      await s.api.disburse(s.applicationId!);
      await s.refreshLoan();
      navigate("/repay", { replace: true });
    } catch (e) {
      showError(e, accept);
    } finally {
      setBusy(false);
    }
  };

  return (
    <TLScaffold
      state={s}
      title={s.t(demo ? "offer_title" : "assessment_title")}
      bottom={demo && (
        <button className="btn btn-filled" data-testid="accept_offer" disabled={busy || !agreed} onClick={accept}>
          {busy ? <Spinner light /> : s.t("loan_accept")}
        </button>
      )}
    >
      {!demo && <p className="notice">{s.t("lender_only")}</p>}
      <section className="result-panel">
        <div className="panel-heading">
          <span className="source-icon"><Icon name="wallet" size={22} /></span>
          <h2>{s.t(demo ? "offer_amount" : "requested_amount")}</h2>
        </div>
        <p className="offer-amount" data-testid="offer_amount">{money(s.amount, s.lang)}</p>
        {demo && <dl className="detail-list">
          <div><dt>{s.t("installment_amount")}</dt><dd>{money(s.amount / 3, s.lang)}</dd></div>
          <div><dt>{s.t("repayment_schedule")}</dt><dd>{s.t("installments")}</dd></div>
          {schedule.map((i, n) => (
            <div key={i.due_date} data-testid={`due_${n}`}><dt>{shortDate(i.due_date, s.lang)}</dt><dd>{money(i.amount_bdt, s.lang)}</dd></div>
          ))}
        </dl>}
        {demo && s.loan?.after_harvest && <p className="muted">{s.t("after_harvest")}</p>}
      </section>
      {demo && <section className="source-panel" data-testid="loan_terms">
        <h2 className="section-header">{s.t("terms_title")}</h2>
        <dl className="detail-list">
          <div><dt>{s.t("terms_rate")}</dt><dd>{num2(terms?.annual_rate_pct ?? 0, s.lang)}%</dd></div>
          <div><dt>{s.t("terms_fees")}</dt><dd>{money(terms?.fees_bdt ?? 0, s.lang)}</dd></div>
          <div><dt>{s.t("terms_total")}</dt><dd>{money(terms?.total_bdt ?? s.amount, s.lang)}</dd></div>
        </dl>
        <p className="muted">{s.t("terms_sample")}</p>
        <label className="agree-row"><input type="checkbox" data-testid="agree_terms" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} /> {s.t("terms_agree")}</label>
      </section>}
    </TLScaffold>
  );
}
