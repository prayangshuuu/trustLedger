import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppState, useAppState } from "../lib/state";
import { Spinner, SwitchTile, TLScaffold, useShowError } from "../ui";

const allSources = ["sms", "bills", "recharge", "ocr", "bank", "bhorsha", "farm"] as const;
export const consentSources = (s: AppState) => allSources.filter((src) => src !== "bank" || s.bankOffered);
export const consentIcons = {
  sms: "sms", bills: "receipt", recharge: "wallet", ocr: "camera", bank: "wallet", bhorsha: "sms", farm: "chart",
} as const;

export default function Consent() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [selected, setSelected] = useState(() => new Set(s.consents));
  const [busy, setBusy] = useState(false);

  const toggle = (src: string, on: boolean) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (on) next.add(src);
      else next.delete(src);
      return next;
    });

  const cont = async () => {
    setBusy(true);
    try {
      await s.saveConsents(selected);
      const hasData = selected.has("sms") || selected.has("ocr") || selected.has("bills") || selected.has("bank") || selected.has("farm");
      navigate(hasData ? "/connect" : "/processing");
    } catch (e) {
      showError(e, cont);
    } finally {
      setBusy(false);
    }
  };

  return (
    <TLScaffold
      state={s}
      title={s.t("consent_title")}
      intro={s.t("consent_intro")}
      bottom={
        <button className="btn btn-filled" data-testid="consent_continue" disabled={busy || selected.size === 0} onClick={cont}>
          {busy ? <Spinner light /> : s.t("continue")}
        </button>
      }
    >
      <div className="preference-list">
        {consentSources(s).map((src) => (
          <SwitchTile
            key={src}
            testId={`consent_${src}`}
            title={s.t(`src_${src}`)}
            subtitle={s.t(src === "ocr" && !s.ocrAvailable ? "ocr_unavailable" : src === "bhorsha" && !s.bhorshaAvailable ? "bhorsha_unavailable" : `src_${src}_d`)}
            checked={selected.has(src)}
            disabled={busy || (src === "ocr" && !s.ocrAvailable) || (src === "bhorsha" && !s.bhorshaAvailable)}
            icon={consentIcons[src]}
            onChange={(on) => toggle(src, on)}
          />
        ))}
      </div>
      <p className="muted">{s.hostedAbroad && `${s.t("notice_abroad")} `}<Link to="/privacy">{s.t("notice_read")}</Link></p>
    </TLScaffold>
  );
}
