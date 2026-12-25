import { FormEvent, useState } from "react";
import { ApiException, Json } from "../lib/api";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner } from "../ui";

/** Shopkeepers: customer payments to an M-Pesa till. The token lives in this form only. */
export default function TillPanel() {
  const s = useAppState();
  const [number, setNumber] = useState("");
  const [token, setToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const valid = /^\d{5,7}$/.test(number.trim()) && token.trim() !== "";

  const load = async (get: () => Promise<{ transactions: Json[] }>) => {
    setBusy(true);
    setProblem("");
    try {
      const rows = (await get()).transactions;
      s.setTransactions("till", rows);
      if (rows.length === 0) setProblem("till_empty");
      else setToken("");
    } catch (e) {
      const status = e instanceof ApiException ? e.status : null;
      setProblem(status === 403 || status === 422 ? "till_refused" : status === 503 ? "till_down" : "err_generic");
    } finally {
      setBusy(false);
    }
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void load(() => s.api.tillPayments(s.userId!, token.trim(), number.trim()));
  };

  return (
    <section className="source-panel" data-testid="till_panel">
      <div className="panel-heading">
        <span className="source-icon"><Icon name="receipt" size={21} /></span>
        <h2>{s.t("till_title")}</h2>
      </div>
      {s.tillAvailable && (
        <>
          <p className="muted">{s.t("till_intro")}</p>
          <form onSubmit={submit}>
            <label className="field">
              <span>{s.t("till_number")}</span>
              <input className="input" data-testid="till_number" inputMode="numeric" value={number} onChange={(e) => setNumber(e.target.value)} />
            </label>
            <label className="field">
              <span>{s.t("till_token")}</span>
              <input className="input" data-testid="till_token" type="password" autoComplete="off" value={token} onChange={(e) => setToken(e.target.value)} />
            </label>
            <button className="btn btn-outlined" data-testid="till_find" disabled={busy || !valid}>{s.t("till_find")}</button>
          </form>
        </>
      )}
      {s.demoSession && (
        <button className="text-btn sample-link" type="button" data-testid="till_sample" disabled={busy} onClick={() => void load(() => s.api.sampleTill(s.userId!))}>
          {s.t("till_sample")}
        </button>
      )}
      {busy && <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>}
      {!busy && problem && <p className="notice notice-warn" role="alert">{s.t(problem)}</p>}
      {!busy && !problem && s.importedCount("till") > 0 && (
        <p className="inline-status success-text" role="status">
          <Icon name="check_circle" size={18} />{`${num2(s.importedCount("till"), s.lang)} ${s.t("till_done")}`}
        </p>
      )}
    </section>
  );
}
