import { FormEvent, useState } from "react";
import { ApiException, BankAccount, Json } from "../lib/api";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner } from "../ui";

/** Reads bank transactions with the borrower's own token. The token lives in this form only. */
export default function BankPanel() {
  const s = useAppState();
  const [token, setToken] = useState("");
  const [accounts, setAccounts] = useState<BankAccount[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");

  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setProblem("");
    try {
      await work();
    } catch (e) {
      const status = e instanceof ApiException ? e.status : null;
      setProblem(status === 403 || status === 422 ? "bank_refused" : status === 503 ? "bank_down" : "err_generic");
    } finally {
      setBusy(false);
    }
  };

  const add = (rows: Json[]) => {
    s.setTransactions("bank", rows);
    if (rows.length === 0) return setProblem("bank_empty");
    setToken("");
    setAccounts(null);
  };

  const find = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      const found = (await s.api.bankAccounts(s.userId!, token.trim())).accounts;
      setAccounts(found);
      if (found.length === 0) setProblem("bank_none");
    });
  };

  return (
    <section className="source-panel" data-testid="bank_panel">
      <div className="panel-heading">
        <span className="source-icon"><Icon name="wallet" size={21} /></span>
        <h2>{s.t("bank_title")}</h2>
      </div>
      {s.bankAvailable && (
        <>
          <p className="muted">{s.t("bank_intro")}</p>
          <form onSubmit={find}>
            <label className="field">
              <span>{s.t("bank_token")}</span>
              <input
                className="input" data-testid="bank_token" type="password" autoComplete="off" value={token}
                onChange={(e) => { setToken(e.target.value); setAccounts(null); }}
              />
            </label>
            <button className="btn btn-outlined" data-testid="bank_find" disabled={busy || !token.trim()}>{s.t("bank_find")}</button>
          </form>
          {accounts && accounts.length > 0 && (
            <fieldset className="bank-accounts">
              <legend>{s.t("bank_pick")}</legend>
              <ul className="persona-list">
                {accounts.map((account) => (
                  <li key={`${account.bank_id}/${account.account_id}`}>
                    <button
                      className="persona-button" type="button" disabled={busy}
                      onClick={() => void run(async () => add((await s.api.bankTransactions(s.userId!, token.trim(), account)).transactions))}
                    >
                      <span className="tile-text">
                        <strong className="tile-title">{account.label}</strong>
                        <span className="tile-subtitle" lang="en">{account.bank_id}</span>
                      </span>
                      <Icon name="arrow_forward" size={17} />
                    </button>
                  </li>
                ))}
              </ul>
            </fieldset>
          )}
        </>
      )}
      {s.demoSession && (
        <button
          className="text-btn sample-link" type="button" data-testid="bank_sample" disabled={busy}
          onClick={() => void run(async () => add((await s.api.sampleBank(s.userId!)).transactions))}
        >
          {s.t("bank_sample")}
        </button>
      )}
      {!s.bankAvailable && !s.demoSession && <p className="notice">{s.t("bank_down")}</p>}
      {busy && <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>}
      {!busy && problem && <p className="notice notice-warn" role="alert">{s.t(problem)}</p>}
      {!busy && !problem && s.importedCount("bank") > 0 && (
        <p className="inline-status success-text" role="status">
          <Icon name="check_circle" size={18} />{`${num2(s.importedCount("bank"), s.lang)} ${s.t("bank_done")}`}
        </p>
      )}
    </section>
  );
}
