import { useEffect, useState } from "react";
import { num2, shortDate } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner, TLScaffold, useShowError } from "../ui";

export default function Repay() {
  const s = useAppState();
  const showError = useShowError(s);
  const [busy, setBusy] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);

  const loadLoan = () => {
    setLoadFailed(false);
    s.refreshLoan().catch(() => setLoadFailed(true));
  };

  useEffect(() => {
    if (s.loan == null) s.refreshLoan().catch(() => setLoadFailed(true));
  }, [s]);

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await action();
      await s.refreshLoan();
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const loan = s.loan ?? {};
  const onTime: number = loan.on_time_repayments ?? 0;
  const limit: number = loan.credit_limit_bdt != null ? Number(loan.credit_limit_bdt) : s.amount;
  const upgraded = limit > s.amount + 1;
  const ladder = [s.amount, s.amount * 1.2, s.amount * 1.44];

  const showUnlock = onTime >= 3 && !upgraded;
  const actions = !s.demoEnabled || s.personaKey === "real_user" || s.loan == null || (onTime >= 3 && upgraded) ? null : (
    <button
      className="btn btn-filled"
      data-testid={showUnlock ? "unlock_limit" : "pay_installment"}
      disabled={busy}
      onClick={() => run(() => showUnlock
        ? s.api.upgradeLimit(s.applicationId!)
        : s.api.repay(s.applicationId!, s.amount / 3, `app-${onTime + 1}`))}
    >
      {busy ? <Spinner size={18} light /> : s.t(showUnlock ? "unlock_limit" : "pay_installment")}
    </button>
  );

  return (
    <TLScaffold state={s} title={s.t("repay_title")} bottom={actions}>
      {s.loan == null ? (
        loadFailed ? (
          <div className="notice notice-warn" role="alert">
            <p>{s.t("err_generic")}</p>
            <button className="text-btn" onClick={loadLoan}>{s.t("retry")}</button>
          </div>
        ) : <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>
      ) : (
        <div className="repayment-grid">
          <section className="result-panel">
            <div className="panel-heading">
              <span className="source-icon"><Icon name="wallet" size={21} /></span>
              <h2>{s.t("current_limit")}</h2>
            </div>
            <p className="limit-amount" data-testid="current_limit">{`৳ ${num2(limit, s.lang)}`}</p>
            <div className="repayment-progress" aria-hidden="true">
              {[0, 1, 2].map((i) => <span key={i} className={i < onTime ? "paid" : ""} />)}
            </div>
            <p className="muted" data-testid="paid_count">{`${num2(onTime, s.lang)}/${num2(3, s.lang)} ${s.t("paid_on_time")}`}</p>
            {loan.schedule?.[onTime] && <p data-testid="next_due">{`${s.t("next_due")} ${shortDate(loan.schedule[onTime].due_date, s.lang)}`}</p>}
            {loan.after_harvest && <p className="muted">{s.t("after_harvest")}</p>}
          </section>
          <section className="source-panel ladder">
            <h2>{s.t("limit_ladder")}</h2>
            <p className="muted">{s.t("ladder_hint")}</p>
            <ol className="ladder-list">
              {ladder.map((step) => {
                const reached = limit >= step - 1;
                return (
                  <li key={step}>
                    <Icon name={reached ? "check_circle" : "lock"} color={reached ? "var(--good)" : "var(--muted)"} size={18} />
                    <strong>{`৳ ${num2(step, s.lang)}`}</strong>
                  </li>
                );
              })}
            </ol>
          </section>
        </div>
      )}
    </TLScaffold>
  );
}
