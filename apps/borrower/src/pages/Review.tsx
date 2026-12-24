import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Json } from "../lib/api";
import { money, num2, shortDate } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Modal, Spinner, TLScaffold, useShowError } from "../ui";

const txTypes = ["income", "bill", "recharge", "transfer", "savings", "remittance", "other"];
const txType = (type: unknown, t: (k: string) => string) => (txTypes.includes(String(type)) ? t(`tx_${type}`) : String(type ?? ""));

function EditSheet({ tx, onSave, onClose }: { tx: Json; onSave: (t: Json) => void; onClose: () => void }) {
  const s = useAppState();
  const [amt, setAmt] = useState(String(tx.amount_bdt ?? "0"));
  const [type, setType] = useState(String(tx.type ?? "other"));
  const [counter, setCounter] = useState(String(tx.counterparty ?? ""));
  const save = () => {
    const parsed = Number.parseFloat(amt);
    onSave({ amount_bdt: Number.isNaN(parsed) ? Number(tx.amount_bdt) : parsed, type, counterparty: counter.trim(), confidence: 1.0 });
  };
  return (
    <Modal title={s.t("edit")} onClose={onClose}>
      <form onSubmit={(event) => { event.preventDefault(); save(); }}>
        <label className="field">
          <span>{s.t("amount")}</span>
          <input className="input" inputMode="decimal" value={amt} onChange={(e) => setAmt(e.target.value)} autoFocus />
        </label>
        <label className="field">
          <span>{s.t("type")}</span>
          <select className="input" value={type} onChange={(e) => setType(e.target.value)}>
            {!txTypes.includes(type) && <option value={type}>{type}</option>}
            {txTypes.map((v) => <option key={v} value={v}>{s.t(`tx_${v}`)}</option>)}
          </select>
        </label>
        <label className="field">
          <span>{s.t("provider")}</span>
          <input className="input" value={counter} onChange={(e) => setCounter(e.target.value)} />
        </label>
        <div className="dialog-actions">
          <button type="button" className="btn btn-outlined" onClick={onClose}>{s.t("cancel")}</button>
          <button className="btn btn-filled">{s.t("save")}</button>
        </div>
      </form>
    </Modal>
  );
}

function EditBillSheet({ bill, onSave, onClose }: { bill: Json; onSave: (b: Json) => void; onClose: () => void }) {
  const s = useAppState();
  const nameKey = bill.document_type === "receipt" ? "merchant_or_platform" : "provider";
  const isBill = nameKey === "provider";
  const [amt, setAmt] = useState(String(bill.amount_bdt ?? ""));
  const [name, setName] = useState(String(bill[nameKey] ?? ""));
  const [due, setDue] = useState(/^\d{4}-\d{2}-\d{2}$/.test(bill.due_date ?? "") ? bill.due_date : "");
  const parsed = Number(amt);
  const valid = amt.trim() !== "" && parsed > 0;
  const save = () =>
    onSave({ amount_bdt: parsed, [nameKey]: name.trim(), ...(isBill ? { due_date: due || null } : {}), confidence: 1.0 });
  return (
    <Modal title={s.t("edit")} onClose={onClose}>
      <form onSubmit={(event) => { event.preventDefault(); if (valid) save(); }}>
        <label className="field">
          <span>{s.t("amount")}</span>
          <input className="input" inputMode="decimal" data-testid="bill_amount" value={amt} onChange={(e) => setAmt(e.target.value)} autoFocus />
        </label>
        <label className="field">
          <span>{s.t("provider")}</span>
          <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
        </label>
        {isBill && (
          <label className="field">
            <span>{s.t("due_date")}</span>
            <input className="input" type="date" value={due} onChange={(e) => setDue(e.target.value)} />
          </label>
        )}
        <div className="dialog-actions">
          <button type="button" className="btn btn-outlined" onClick={onClose}>{s.t("cancel")}</button>
          <button className="btn btn-filled" data-testid="save_bill" disabled={!valid}>{s.t("save")}</button>
        </div>
      </form>
    </Modal>
  );
}

/** Handwriting is hard to read, so the borrower can correct or drop every line. */
function EditKhataSheet({ page, onSave, onClose }: { page: Json; onSave: (b: Json) => void; onClose: () => void }) {
  const s = useAppState();
  const [rows, setRows] = useState<Json[]>(() => ((page.entries ?? []) as Json[]).map((e) => ({ ...e })));
  const change = (i: number, patch: Json) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  const valid = rows.length > 0 && rows.every((r) => Number(r.amount_bdt) > 0);
  const add = () => setRows([...rows, { customer_name: "", amount_bdt: "", direction: "in", date: null }]);
  const save = () => onSave({ entries: rows.map((r) => ({ ...r, amount_bdt: Number(r.amount_bdt) })), confidence: 1.0 });
  return (
    <Modal title={s.t("khata")} onClose={onClose}>
      <form onSubmit={(event) => { event.preventDefault(); if (valid) save(); }}>
        <p className="muted">{s.t("khata_check")}</p>
        {rows.map((r, i) => (
          <div className="khata-row" key={i}>
            <label className="field">
              <span>{s.t("khata_customer")}</span>
              <input className="input" value={r.customer_name ?? ""} onChange={(e) => change(i, { customer_name: e.target.value })} />
            </label>
            <label className="field">
              <span>{s.t("date")}</span>
              <input className="input" type="date" value={r.date ?? ""} onChange={(e) => change(i, { date: e.target.value || null })} />
            </label>
            <label className="field">
              <span>{s.t("amount")}</span>
              <input className="input" inputMode="decimal" value={r.amount_bdt} onChange={(e) => change(i, { amount_bdt: e.target.value, sure: 1 })} />
              {(r.sure ?? 1) < 0.97 && <small className="chip-warn">{s.t("khata_unsure")}</small>}
            </label>
            <label className="field">
              <span>{s.t("type")}</span>
              <select className="input" value={r.direction} onChange={(e) => change(i, { direction: e.target.value })}>
                <option value="in">{s.t("khata_in")}</option>
                <option value="out">{s.t("khata_out")}</option>
              </select>
            </label>
            <button type="button" className="icon-btn" aria-label={s.t("delete")} onClick={() => setRows(rows.filter((_, j) => j !== i))}>
              <Icon name="delete" size={20} color="var(--bad)" />
            </button>
          </div>
        ))}
        <button type="button" className="btn btn-outlined" data-testid="add_khata_row" onClick={add}>{s.t("khata_add")}</button>
        <div className="dialog-actions">
          <button type="button" className="btn btn-outlined" onClick={onClose}>{s.t("cancel")}</button>
          <button className="btn btn-filled" data-testid="save_khata" disabled={!valid}>{s.t("save")}</button>
        </div>
      </form>
    </Modal>
  );
}

const billTitle = (b: Json, lang: "bn" | "en", t: (k: string) => string) =>
  b.document_type === "khata_page"
    ? `${b.shop_name || t("khata")} · ${num2((b.entries ?? []).length, lang)} ${t("khata_entries")}`
    : `${b.provider ?? b.merchant_or_platform ?? t("src_bills")} · ${money(b.amount_bdt ?? 0, lang)}`;

export default function Review() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<number | null>(null);
  const [editingBill, setEditingBill] = useState<number | null>(null);
  const txs = s.extractedTransactions;
  const bills = s.extractedBills;

  const confirm = async () => {
    setBusy(true);
    try {
      const res = await s.confirmAndExtract();
      navigate(res.needs_bhorsha === true ? "/bhorsha" : "/processing", { replace: true });
    } catch (e) {
      showError(e, confirm);
    } finally {
      setBusy(false);
    }
  };

  const saveBill = (patch: Json) => {
    Object.assign(bills[editingBill!], patch);
    setEditingBill(null);
    s.notify();
  };

  const removeAt = (list: Json[], i: number) => {
    list.splice(i, 1);
    s.notify();
  };

  return (
    <TLScaffold
      state={s}
      title={s.t("review_title")}
      intro={s.t("review_intro")}
      bottom={
        <button className="btn btn-filled" data-testid="confirm_review" disabled={busy} onClick={confirm}>
          {busy ? <Spinner size={20} light /> : s.t("confirm_data")}
        </button>
      }
    >
      {bills.length > 0 && (
        <>
          <h2 className="list-heading">{`${s.t("src_bills")} (${num2(bills.length, s.lang)})`}</h2>
          {bills.map((b, i) => (
            <div className="card tile list-tile" key={i}>
              <Icon name="receipt" color="var(--teal)" />
              <div className="tile-text">
                <div className="tile-title semibold">{billTitle(b, s.lang, s.t.bind(s))}</div>
                <div className="tile-subtitle small">
                  {`${b.due_date ?? b.bill_month ?? ""} `}
                  {(b.confidence ?? 1.0) < 0.8 && <span className="chip-warn">{s.t(b.document_type === "khata_page" ? "khata_unchecked" : "low_confidence")}</span>}
                </div>
              </div>
              <button className="icon-btn" aria-label={s.t("edit")} data-testid={`edit_bill_${i}`} onClick={() => setEditingBill(i)}>
                <Icon name="edit" size={20} />
              </button>
              <button className="icon-btn" aria-label={s.t("delete")} onClick={() => removeAt(bills, i)}>
                <Icon name="delete" color="var(--bad)" />
              </button>
            </div>
          ))}
        </>
      )}
      <h2 className="list-heading">{`${s.t("transactions")} (${num2(txs.length, s.lang)})`}</h2>
      {txs.length === 0 ? (
        <div className="notice muted">{s.t("no_transactions")}</div>
      ) : (
        txs.map((tx, i) => (
          <div className="card tile list-tile tight" key={i} data-testid={`tx_item_${i}`}>
            <Icon
              name={tx.direction === "in" ? "arrow_down" : "arrow_up"}
              size={20}
              color={tx.direction === "in" ? "var(--good)" : "var(--navy)"}
            />
            <div className="tile-text">
              <div className="tile-title row">
                <strong>{money(tx.amount_bdt ?? 0, s.lang)}</strong>
                <span className="muted small">{txType(tx.type, s.t.bind(s))}</span>
                <span className="spacer" />
                {(tx.confidence ?? 1.0) < 0.7 && <span className="chip-warn">{s.t("low_confidence")}</span>}
              </div>
              <div className="tile-subtitle small ellipsis">{[tx.date && shortDate(String(tx.date), s.lang), tx.counterparty ?? tx.txn_id].filter(Boolean).join(" · ")}</div>
            </div>
            <button className="icon-btn" aria-label={s.t("edit")} onClick={() => setEditing(i)}>
              <Icon name="edit" size={20} />
            </button>
            <button className="icon-btn" aria-label={s.t("delete")} onClick={() => removeAt(txs, i)}>
              <Icon name="delete" size={20} color="var(--bad)" />
            </button>
          </div>
        ))
      )}
      {editingBill != null && bills[editingBill] && (
        bills[editingBill].document_type === "khata_page"
          ? <EditKhataSheet page={bills[editingBill]} onClose={() => setEditingBill(null)} onSave={saveBill} />
          : <EditBillSheet bill={bills[editingBill]} onClose={() => setEditingBill(null)} onSave={saveBill} />
      )}
      {editing != null && txs[editing] && (
        <EditSheet
          tx={txs[editing]}
          onClose={() => setEditing(null)}
          onSave={(patch) => {
            Object.assign(txs[editing], patch);
            setEditing(null);
            s.notify();
          }}
        />
      )}
    </TLScaffold>
  );
}
