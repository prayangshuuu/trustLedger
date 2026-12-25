import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Json } from "../lib/api";
import { money, num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import BankPanel from "./BankPanel";
import TillPanel from "./TillPanel";
import FarmPanel from "./FarmPanel";
import StatementPanel from "./StatementPanel";
import { Icon, Spinner, TLScaffold, pickFile, useShowError } from "../ui";

/** Payments received on a khata page, when the page prints no total. */
const khataTotal = (fields: Json) =>
  ((fields.entries ?? []) as Json[]).filter((e) => e.direction === "in").reduce((sum, e) => sum + Number(e.amount_bdt), 0) || "";

const base = import.meta.env.BASE_URL;

export default function Connect() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [uploading, setUploading] = useState(false);
  const [paste, setPaste] = useState("");

  const [importing, setImporting] = useState(false);
  const demo = s.isDemoBorrower;
  const hasBillConsent = s.consents.has("ocr") || s.consents.has("bills");

  const upload = async (file: Blob, name: string, detect = false) => {
    if (uploading || !hasBillConsent) return;
    setUploading(true);
    try {
      const doc = await s.api.uploadDocument(s.userId!, file, name, detect ? null : "utility_bill");
      s.lastDocument = doc;
      if (doc.extracted_fields != null) s.extractedBills.push({ document_type: doc.document_type, ...doc.extracted_fields });
      s.notify();
    } catch (e) {
      showError(e);
    } finally {
      setUploading(false);
    }
  };

  const importSampleSms = async () => {
    // Demo: synthetic SMS bundled with the app. The phone app reads SMS on the device.
    try {
      const data = await (await fetch(`${base}demo/moon_sms.json`)).json();
      const lines = data.sms as string[];
      if (s.demoSession) return await importSms({ rawText: lines.join("\n") }); // read by the server, then reviewed
      s.sms = lines;
      s.notify();
    } catch (e) {
      showError(e);
    }
  };

  const importSms = async (source: { rawText: string } | { file: File; filename: string }) => {
    setImporting(true);
    try {
      let parsed: Json[] = [];
      if (s.personaKey === "real_user") {
        const res = await s.api.uploadSms(s.userId!, source);
        parsed = res.transactions;
        s.setTransactions("sms", parsed);
      }
      if ("rawText" in source || s.personaKey !== "real_user") {
        const text = "rawText" in source ? source.rawText : await source.file.text();
        s.sms = text.split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
      } else {
        s.sms = parsed.map((tx) => JSON.stringify(tx));
      }
      s.notify();
    } catch (e) {
      showError(e);
    } finally {
      setImporting(false);
    }
  };

  const pickSmsFile = async () => {
    const f = await pickFile(".txt,.csv,.xml,text/plain,text/csv,text/xml");
    if (f) await importSms({ file: f.file, filename: f.name });
  };

  const uploadSample = async () => {
    try {
      const blob = await (await fetch(`${base}demo/desco_bill.jpg`)).blob();
      await upload(blob, "desco_bill.jpg");
    } catch (e) {
      showError(e);
    }
  };

  const pickPhoto = async (camera: boolean) => {
    const f = await pickFile("image/jpeg,image/png,image/webp,application/pdf", camera);
    if (f) await upload(f.file, f.name, true);
  };

  const fields = s.lastDocument?.extracted_fields;
  const docLabel =
    fields == null
      ? null
      : `${s.t("bill_done")}: ${fields.provider ?? fields.merchant_or_platform ?? fields.shop_name ?? ""} · ${money(fields.amount_bdt ?? fields.page_total_bdt ?? khataTotal(fields), s.lang)}`;

  const toReview = s.personaKey === "real_user" && (s.extractedTransactions.length > 0 || s.extractedBills.length > 0);

  const hasFarmConsent = s.consents.has("farm");
  const hasBankConsent = s.consents.has("bank");
  const hasSmsConsent = s.consents.has("sms");

  return (
    <TLScaffold
      state={s}
      title={s.t("connect_title")}
      intro={s.t("connect_intro")}
      bottom={
        <button
          className="btn btn-filled"
          data-testid="get_score"
          disabled={uploading || importing}
          onClick={() => navigate(toReview ? "/review" : "/processing")}
        >
          {toReview ? s.t("review_title") : s.t("get_score")}
          <Icon name="arrow_forward" size={18} />
        </button>
      }
    >
      {hasSmsConsent && (
        <section className="source-panel">
          <div className="panel-heading">
            <span className="source-icon"><Icon name="sms" size={21} /></span>
            <h2>{s.t("src_sms")}</h2>
          </div>
          <p className="muted">{s.t("web_sms_note")}</p>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              if (paste.trim()) void importSms({ rawText: paste });
            }}
          >
            <label className="field">
              <span>{s.t("paste_sms_hint")}</span>
              <textarea data-testid="sms_paste" className="input" rows={3} value={paste} onChange={(e) => setPaste(e.target.value)} />
            </label>
            <div className="wrap">
              <button className="btn btn-outlined" data-testid="use_pasted" disabled={importing || !paste.trim()}>{s.t("use_pasted")}</button>
              <button className="btn btn-outlined" type="button" data-testid="sms_txt" disabled={importing} onClick={pickSmsFile}>
                <Icon name="upload_file" size={18} /> {s.t("upload_txt")}
              </button>
              {demo && <button className="text-btn" type="button" data-testid="import_sms" disabled={importing} onClick={importSampleSms}>{s.t("import_sms")}</button>}
            </div>
          </form>
          {importing && <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>}
          {!importing && s.sms.length > 0 && (
            <p className="inline-status success-text" role="status"><Icon name="check_circle" size={18} />{`${num2(s.sms.length, s.lang)} ${s.t("sms_loaded")}`}</p>
          )}
        </section>
      )}

      {hasSmsConsent && s.personaKey === "real_user" && <StatementPanel />}

      {hasBillConsent && (s.ocrAvailable ? (
        <section className="source-panel">
          <div className="panel-heading">
            <span className="source-icon"><Icon name="receipt" size={21} /></span>
            <h2>{s.t("upload_bill")}</h2>
          </div>
          <div
            className="dropzone"
            onDragOver={(event) => event.preventDefault()}
            onDrop={(event) => {
              event.preventDefault();
              const file = event.dataTransfer.files[0];
              if (file) void upload(file, file.name, true);
            }}
          >
            <Icon name="upload_file" size={25} />
            <p>{s.t("dropzone")}</p>
            <div className="wrap">
              <button className="btn btn-outlined" data-testid="pick_photo" disabled={uploading} onClick={() => pickPhoto(false)}>
                <Icon name="photo_library" size={18} /> {s.t("choose_photo")}
              </button>
              <button className="btn btn-outlined" data-testid="camera_photo" disabled={uploading} onClick={() => pickPhoto(true)}>
                <Icon name="camera" size={18} /> {s.t("take_photo")}
              </button>
            </div>
          </div>
          {demo && <button className="text-btn sample-link" data-testid="upload_bill" disabled={uploading} onClick={uploadSample}>{s.t("sample_bill")}</button>}
          {uploading && <p className="inline-status" role="status"><Spinner size={18} />{s.t("loading")}</p>}
          {!uploading && docLabel && <p className="inline-status success-text" role="status"><Icon name="check_circle" size={18} />{docLabel}</p>}
        </section>
      ) : <p className="notice">{s.t("ocr_unavailable")}</p>)}

      {hasBankConsent && (s.bankAvailable || s.demoSession || !s.tillAvailable) && <BankPanel />}

      {hasBankConsent && (s.tillAvailable || s.demoSession) && <TillPanel />}

      {hasFarmConsent && <FarmPanel />}

      {!hasSmsConsent && !hasBillConsent && !hasFarmConsent && !hasBankConsent && <p className="notice">{s.t("no_upload_sources")}</p>}
    </TLScaffold>
  );
}
