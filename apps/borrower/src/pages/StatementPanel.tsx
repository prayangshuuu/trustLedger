import { useState } from "react";
import { ApiException } from "../lib/api";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner, pickFile } from "../ui";

const problems: Record<number, string> = { 423: "statement_locked", 422: "statement_unreadable", 413: "statement_unreadable" };

/** The PDF statement from the bKash app. The file and its password are used once and not kept. */
export default function StatementPanel() {
  const s = useAppState();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const count = s.importedCount("statement");

  const read = async (load: () => Promise<{ file: Blob; name: string; password: string } | null>) => {
    setProblem("");
    try {
      const chosen = await load();
      if (!chosen) return;
      setBusy(true);
      s.addStatement((await s.api.uploadStatement(s.userId!, chosen.file, chosen.name, chosen.password)).transactions);
      setPassword("");
    } catch (e) {
      setProblem(e instanceof ApiException ? problems[e.status ?? 0] ?? e.l10nKey : "err_generic");
    } finally {
      setBusy(false);
    }
  };

  const pick = async () => {
    const chosen = await pickFile("application/pdf");
    return chosen && { file: chosen.file, name: chosen.name, password };
  };
  const sample = async () => ({
    file: await (await fetch(`${import.meta.env.BASE_URL}demo/bkash_statement.pdf`)).blob(),
    name: "bkash_statement.pdf",
    password: "01000000000",
  });

  return (
    <section className="source-panel" data-testid="statement_panel">
      <div className="panel-heading"><h2>{s.t("statement_title")}</h2></div>
      <p className="muted">{s.t("statement_intro")}</p>
      <label className="field">
        <span>{s.t("statement_password")}</span>
        <input className="input" data-testid="statement_password" type="password" inputMode="numeric" autoComplete="off" value={password} onChange={(e) => setPassword(e.target.value)} />
      </label>
      <div className="wrap">
        <button className="btn btn-outlined" type="button" data-testid="statement_pick" disabled={busy} onClick={() => void read(pick)}>
          <Icon name="upload_file" size={18} /> {s.t("statement_pick")}
        </button>
        {s.isDemoBorrower && <button className="text-btn" type="button" data-testid="statement_sample" disabled={busy} onClick={() => void read(sample)}>{s.t("statement_sample")}</button>}
      </div>
      {busy && <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>}
      {!busy && problem && <p className="notice notice-warn" role="alert">{s.t(problem)}</p>}
      {!busy && !problem && count > 0 && (
        <p className="inline-status success-text" role="status"><Icon name="check_circle" size={18} />{`${num2(count, s.lang)} ${s.t("statement_done")}`}</p>
      )}
    </section>
  );
}
