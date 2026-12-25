import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ApplicationRow, Profile } from "../lib/api";
import { money, shortDate } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Modal, ScoreMeter, TLScaffold, bandColor, bandOf, useShowError, useToast } from "../ui";
import { ProfileFields } from "./Account";

export default function Dashboard() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const toast = useToast();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [rows, setRows] = useState<ApplicationRow[] | null>(null);
  const [offset, setOffset] = useState(0);
  const [failed, setFailed] = useState(false);
  const [reload, setReload] = useState(0);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<ApplicationRow | null>(null);
  const [removing, setRemoving] = useState<ApplicationRow | null>(null);

  useEffect(() => {
    let active = true;
    setFailed(false);
    setRows(null);
    Promise.all([s.api.profile(), s.api.applications(offset)]).then(([savedProfile, applications]) => {
      if (active) {
        setProfile(savedProfile);
        setRows(applications);
      }
    }, () => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [s, offset, reload]);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (!profile) return;
    setBusy(true);
    try {
      setProfile(await s.api.saveProfile(profile));
      toast({ text: s.t("profile_saved") });
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const open = async (row: ApplicationRow) => {
    setBusy(true);
    try {
      await s.restoreDecision({
        decision_id: row.decision_id, application_id: row.id, score: row.score, status: row.status, amount_bdt: row.amount_bdt,
        approved: row.status === "approved",
      });
      navigate("/score");
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const start = (draft: { id: string; amount_bdt: number }) => {
    s.startApplication(draft.amount_bdt, draft.id);
    navigate("/consent");
  };

  const saveDraft = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const [amount, existing] = [Number(form.get("amount")), Number(form.get("existing"))];
    setBusy(true);
    try {
      if (editing) {
        await s.api.updateDraft(editing.id, amount, existing);
        setEditing(null);
        setReload(reload + 1);
      } else {
        start(await s.api.createDraft(amount, existing));
      }
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const removeDraft = async () => {
    if (!removing) return;
    setBusy(true);
    try {
      await s.api.deleteDraft(removing.id);
      if (editing?.id === removing.id) setEditing(null);
      setReload(reload + 1);
    } catch (e) {
      showError(e);
    } finally {
      setRemoving(null);
      setBusy(false);
    }
  };

  const latest = offset === 0 ? rows?.find((row) => row.score != null && row.decision_id) : undefined;

  return (
    <TLScaffold state={s} title={s.t("my_dashboard")} intro={s.t("dashboard_intro")}>
      {latest && <section className="latest-score">
        <h2 className="section-header">{s.t("latest_score")}</h2>
        <ScoreMeter score={latest.score!} label={s.t(`band_${bandOf(latest.score!)}`)} color={bandColor(bandOf(latest.score!))} lang={s.lang} preview />
        <button className="btn btn-outlined" disabled={busy} onClick={() => void open(latest)}>{s.t("why")}</button>
      </section>}

      <section className="source-panel">
        <h2 className="section-header">{s.t(editing ? "edit_draft" : "new_application")}</h2>
        <form className="new-application-form" onSubmit={saveDraft} key={editing?.id ?? "new"}>
          <label className="field">{s.t("amount")}
            <input className="input" name="amount" type="number" min="1" max="50000" step="1" defaultValue={editing?.amount_bdt ?? s.amount} required />
            <span className="muted">{s.t("amount_limit")}</span>
          </label>
          <label className="field">{s.t("existing_loans")}
            <input className="input" name="existing" data-testid="existing_loans" type="number" min="0" max="1000000" step="1" defaultValue={editing?.existing_monthly_bdt ?? 0} required />
            <span className="muted">{s.t("existing_hint")}</span>
          </label>
          <button className="btn btn-filled" disabled={busy}>
            {s.t(editing ? "save" : "continue")} <Icon name="arrow_forward" size={17} />
          </button>
          {editing && <button className="btn btn-outlined" type="button" onClick={() => setEditing(null)}>{s.t("cancel")}</button>}
        </form>
      </section>

      <section className="source-panel">
        <h2 className="section-header">{s.t("applications")}</h2>
        {failed ? <div role="alert"><p>{s.t("err_generic")}</p><button className="text-btn" onClick={() => setReload(reload + 1)}>{s.t("retry")}</button></div>
          : rows == null ? <p role="status">{s.t("loading")}</p>
          : rows.length === 0 ? <p className="muted">{s.t("no_applications")}</p>
          : <ul className="record-list">{rows.map((row) => (
            <li className="tile draft-row" key={row.id}>
              <div className="tile-text">
                <strong className="entry-amount">{money(row.amount_bdt, s.lang)}</strong>
                <p className="tile-subtitle">{shortDate(row.created_at, s.lang)} <span className={`status status-${row.status}`}>{s.t(row.status === "approved" && !s.isDemoBorrower ? "assessment_eligible" : `status_${row.status}`)}</span></p>
              </div>
              {row.status === "draft" && <div className="row-actions">
                <button className="btn btn-outlined" disabled={busy} onClick={() => start(row)}>{s.t("resume")}</button>
                <button className="icon-btn" aria-label={s.t("edit")} title={s.t("edit")} disabled={busy} onClick={() => { setEditing(row); document.querySelector<HTMLInputElement>(".new-application-form input")?.focus(); }}><Icon name="edit" size={20} color="var(--muted)" /></button>
                <button className="icon-btn" aria-label={s.t("delete")} title={s.t("delete")} disabled={busy} onClick={() => setRemoving(row)}><Icon name="delete" size={20} color="var(--muted)" /></button>
              </div>}
              {row.decision_id && <button className="btn btn-outlined" disabled={busy} onClick={() => void open(row)}>{s.t("view_score")}</button>}
            </li>
          ))}</ul>}
        {(offset > 0 || rows?.length === 50) && <div className="wrap">
          <button className="btn btn-outlined" disabled={offset === 0} onClick={() => setOffset(offset - 50)}>{s.t("back")}</button>
          <button className="btn btn-outlined" disabled={rows?.length !== 50} onClick={() => setOffset(offset + 50)}>{s.t("next_page")}</button>
        </div>}
      </section>

      {profile && <section className="source-panel">
        <h2 className="section-header">{s.t("profile_title")}</h2>
        <form onSubmit={save}>
          <ProfileFields profile={profile} onChange={setProfile} />
          <button className="btn btn-filled" disabled={busy}>{s.t("save")}</button>
        </form>
      </section>}
      {removing && <Modal title={s.t("delete_draft")} onClose={() => { if (!busy) setRemoving(null); }}>
        <p>{s.t("delete_draft_note")}</p>
        <div className="dialog-actions">
          <button className="btn btn-outlined" disabled={busy} onClick={() => setRemoving(null)}>{s.t("cancel")}</button>
          <button className="btn btn-danger" disabled={busy} onClick={() => void removeDraft()}>{s.t("delete")}</button>
        </div>
      </Modal>}
      <div className="wrap">
        <Link className="btn btn-outlined" to="/settings">{s.t("settings")}</Link>
        <button className="btn btn-outlined" onClick={() => { s.signOut(); navigate("/"); }}>{s.t("sign_out")}</button>
      </div>
    </TLScaffold>
  );
}
