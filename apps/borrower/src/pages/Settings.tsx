import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAppState } from "../lib/state";
import { Icon, Modal, Spinner, SwitchTile, TLScaffold, useShowError, useToast } from "../ui";
import { consentIcons, consentSources } from "./Consent";

export default function Settings() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);

  const toggle = async (source: string, on: boolean) => {
    setBusy(true);
    try {
      if (on) await s.api.grantConsent(s.userId!, source);
      else await s.api.revokeConsent(source);
      await s.refreshProfile();
    } catch (e) {
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  const download = async () => {
    setBusy(true);
    try {
      const url = URL.createObjectURL(new Blob([JSON.stringify(await s.api.exportMe(), null, 2)], { type: "application/json" }));
      const link = Object.assign(document.createElement("a"), { href: url, download: "trustledger-my-data.json" });
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) {
      showError(e, download);
    } finally {
      setBusy(false);
    }
  };

  const doDelete = async () => {
    setBusy(true);
    try {
      await s.deleteAll();
      setConfirming(false);
      navigate("/", { replace: true });
      toast({ text: s.t("deleted") });
    } catch (e) {
      setConfirming(false);
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <TLScaffold state={s} title={s.t("settings")} intro={s.t("settings_intro")}>
      <h2 className="list-heading">{s.t("active_consents")}</h2>
      <div className="preference-list">
        {consentSources(s).map((src) => (
          <SwitchTile
            key={src}
            testId={`settings_consent_${src}`}
            title={s.t(`src_${src}`)}
            checked={s.consents.has(src)}
            icon={consentIcons[src]}
            disabled={busy || s.userId == null}
            onChange={(on) => toggle(src, on)}
          />
        ))}
      </div>
      <section className="source-panel">
        <h2 className="section-header">{s.t("my_data")}</h2>
        <div className="wrap">
          <button className="btn btn-outlined" data-testid="download_data" disabled={busy || s.userId == null} onClick={() => void download()}>{s.t("download_data")}</button>
          <Link className="btn btn-outlined" to="/privacy">{s.t("notice_read")}</Link>
        </div>
      </section>
      <section className="delete-panel">
        <h2>{s.t("delete_data")}</h2>
        <p className="muted">{s.t("delete_description")}</p>
        <button className="btn btn-outlined danger" data-testid="delete_data" disabled={busy || s.userId == null} onClick={() => setConfirming(true)}>
          <Icon name="delete_forever" size={19} /> {s.t("delete_data")}
        </button>
      </section>
      {confirming && (
        <Modal title={s.t("delete_data")} onClose={() => { if (!busy) setConfirming(false); }}>
          <p>{s.t("delete_confirm")}</p>
          <div className="dialog-actions">
            <button className="btn btn-outlined" disabled={busy} onClick={() => setConfirming(false)}>{s.t("cancel")}</button>
            <button className="btn btn-danger" data-testid="confirm_delete" disabled={busy} onClick={doDelete}>
              {busy ? <Spinner size={18} light /> : s.t("confirm")}
            </button>
          </div>
        </Modal>
      )}
    </TLScaffold>
  );
}
