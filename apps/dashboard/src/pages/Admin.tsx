import { type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { API_BASE, ApiError, apiGet, getStaffToken, setStaffToken } from "../api/client";
import { dateTime } from "../lib/format";

type Staff = { id: string; username: string; role: string; active: boolean };
type Actor = Staff & { permissions: string[] };
type Application = { id: string; status: string; amount_bdt: number; score: number | null; created_at: string };
type Brief = { summary: string; strengths: string[]; concerns: string[]; questions: string[] };
type Event = { id: string; event: string; entity_id: string; created_at: string; details: { actor: string; note?: string; outcome?: string } };

const roles = ["reviewer", "analyst", "auditor"];
const labels: Record<string, string> = {
  admin: "Administrator", reviewer: "Reviewer", analyst: "Analyst", auditor: "Auditor", demo: "Loan officer (demo)",
  in_review: "In review", follow_up: "Follow-up needed", closed: "Closed",
  staff_created: "Staff account created", staff_updated: "Staff account updated",
  staff_deleted: "Staff account deleted", application_reviewed: "Application review recorded",
  ai_brief_generated: "AI brief generated",
};
const readableStatus = (status: string) => status[0].toUpperCase() + status.slice(1).replaceAll("_", " ");
const money = new Intl.NumberFormat("en-BD", { style: "currency", currency: "BDT", maximumFractionDigits: 0 });

async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const token = getStaffToken();
  const response = await fetch(`${API_BASE}/portal/staff${path}`, {
    method,
    headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new ApiError(response.status, error.detail || "The request could not be completed");
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

function StaffAccounts({ actor }: { actor: Actor }) {
  const [accounts, setAccounts] = useState<Staff[] | null>(null);
  const [edit, setEdit] = useState<Staff | null>(null);
  const [removing, setRemoving] = useState<Staff | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const load = () => request<Staff[]>("/accounts").then(setAccounts);
  useEffect(() => { load().catch((e) => setError(e.message)); }, []);

  const save = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const password = String(data.get("password") ?? "");
    setBusy(true);
    setError("");
    try {
      if (edit) {
        await request(`/accounts/${edit.id}`, "PUT", {
          role: data.get("role"), active: data.has("active"), ...(password ? { password } : {}),
        });
      } else {
        await request("/accounts", "POST", { username: data.get("username"), role: data.get("role"), password });
      }
      form.reset();
      setEdit(null);
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!removing) return;
    setBusy(true);
    setError("");
    try {
      await request(`/accounts/${removing.id}`, "DELETE");
      setRemoving(null);
      if (edit?.id === removing.id) setEdit(null);
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <section className="card portal-card">
        <h2>{edit ? `Edit ${edit.username}` : "Create staff account"}</h2>
        <form className="portal-form" onSubmit={save} key={edit?.id ?? "new"}>
          {!edit && <label>Username<input name="username" autoComplete="off" required minLength={3} maxLength={80} /></label>}
          <label>Role<select name="role" defaultValue={edit?.role ?? "reviewer"}>{roles.map((role) => <option key={role} value={role}>{labels[role]}</option>)}</select></label>
          <label>{edit ? "New password (optional)" : "Initial password"}<input name="password" type="password" autoComplete="new-password" required={!edit} minLength={12} maxLength={128} /></label>
          {edit && <label className="portal-check"><input name="active" type="checkbox" defaultChecked={edit.active} /> Active</label>}
          <button className="btn" disabled={busy}>{edit ? "Save changes" : "Create account"}</button>
          {edit && <button className="portal-secondary" type="button" onClick={() => setEdit(null)}>Cancel</button>}
        </form>
        <p className="subtitle">Reviewers manage case notes. Analysts view reports. Auditors read case activity, audit history, and reports.</p>
        {error && <p className="error" role="alert">{error}</p>}
      </section>
      <section className="card portal-card">
        <h2>Staff accounts</h2>
        {removing && <div className="portal-confirm">
          <p>Remove access for <strong>{removing.username}</strong>?</p>
          <button className="btn" disabled={busy} onClick={() => void remove()}>Remove account</button>
          <button className="portal-secondary" onClick={() => setRemoving(null)}>Cancel</button>
        </div>}
        {accounts == null ? <p role="status">{error ? "Staff records could not be loaded." : "Loading staff…"}</p> :
          <div className="table-wrap"><table className="portal-table">
            <thead><tr><th>Username</th><th>Role</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{accounts.map((account) => (
              <tr key={account.id}>
                <td>{account.username}</td><td>{labels[account.role]}</td><td>{account.active ? "Active" : "Disabled"}</td>
                <td>{account.id !== actor.id && account.role !== "admin" && <div className="portal-actions">
                  <button className="portal-secondary" onClick={() => setEdit(account)}>Edit</button>
                  <button className="portal-secondary" onClick={() => setRemoving(account)}>Remove</button>
                </div>}</td>
              </tr>
            ))}</tbody>
          </table></div>}
      </section>
    </>
  );
}

function AiBrief({ id }: { id: string }) {
  const [brief, setBrief] = useState<Brief | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const generate = async () => {
    setBusy(true);
    setError("");
    try {
      setBrief(await request<Brief>(`/ai/applications/${id}/brief`, "POST"));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return <div className="portal-event" data-testid="ai-brief" aria-live="polite">
    <button className="portal-secondary" disabled={busy} onClick={() => void generate()}>{busy ? "Reading the case…" : brief ? "Regenerate AI brief" : "Generate AI brief"}</button>
    {error && <p className="error" role="alert">{error}</p>}
    {brief && <>
      <p>{brief.summary}</p>
      {([["Strengths", brief.strengths], ["Concerns", brief.concerns], ["Questions to ask", brief.questions]] as const).map(([title, items]) =>
        items.length > 0 && <div key={title}><strong>{title}</strong><ul>{items.map((item) => <li key={item}>{item}</li>)}</ul></div>)}
      <p className="subtitle">AI-written from the stored case. Check it before acting. It does not change the decision.</p>
    </>}
  </div>;
}

interface Evidence {
  self_declared_income: boolean;
  borrower_asked?: boolean;
  debt?: { existing_monthly_bdt: number; share: number | null } | null;
  second_opinion: { p_repay: number; agrees: boolean; clear_disagreement: boolean } | null;
  business: {
    khata_pages: number; customers: number; monthly_collections_bdt: number; outstanding_bdt: number;
    collection_rate: number | null; largest_debtor_share: number | null; digital_sales_bdt: number; digital_sales_count: number;
  } | null;
  farm: {
    area_decimal: number; monthly_income_bdt: number; yearly_net_bdt: number; repay_after: string | null;
    seasons: { crop: string; season_year: number; status: string; yield_index: number | null }[];
  } | null;
}

const cropStatus: Record<string, string> = { seen: "crop seen", not_seen: "no crop seen", cloudy: "too cloudy to tell" };
const share = (value: number | null) => (value == null ? "Unknown" : `${Math.round(value * 100)}%`);

function EvidencePanel({ id }: { id: string }) {
  const [data, setData] = useState<Evidence | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    request<Evidence>(`/applications/${id}/evidence`).then((r) => { if (active) setData(r); }, (e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [id]);
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!data) return <p role="status">Loading evidence…</p>;
  const { business: shop, farm, second_opinion: second } = data;
  const rows: [string, string][] = [
    ...(data.debt ? [
      ["Payments on other loans (borrower’s own word)", money.format(data.debt.existing_monthly_bdt)],
      ["All repayments as a share of income", share(data.debt.share)],
    ] as [string, string][] : []),
    ...(data.borrower_asked ? [["Borrower asked for a check", "Yes"] as [string, string]] : []),
    ...(second ? [["Second model", second.clear_disagreement ? "Clearly disagrees with the main model" : second.agrees ? "Agrees" : "Differs slightly (borderline)"] as [string, string]] : []),
    ...(shop?.khata_pages ? [
      ["Khata pages", `${shop.khata_pages} (${shop.customers} customers)`],
      ["Khata collections per month", money.format(shop.monthly_collections_bdt)],
      ["Credit still owed to the shop", money.format(shop.outstanding_bdt)],
      ["Credit collected", share(shop.collection_rate)],
      ["Owed by the largest debtor", share(shop.largest_debtor_share)],
    ] as [string, string][] : []),
    ...(shop?.digital_sales_count ? [["Digital sales", `${money.format(shop.digital_sales_bdt)} in ${shop.digital_sales_count} payments`] as [string, string]] : []),
    ...(farm ? [
      ...farm.seasons.map((s) => [`${s.crop[0].toUpperCase()}${s.crop.slice(1)} rice ${s.season_year}`, `${cropStatus[s.status] ?? s.status}${s.yield_index ? `, ${share(s.yield_index)} of usual` : ""}`] as [string, string]),
      ["Farm size", `${farm.area_decimal} decimals`],
      ["Harvest value per month (yearly average)", money.format(farm.monthly_income_bdt)],
      ["Yearly farm income after costs", money.format(farm.yearly_net_bdt)],
      ["Next harvest", farm.repay_after ?? "Unknown"],
    ] as [string, string][] : []),
  ];
  if (!rows.length) return null;
  return <div className="portal-event" data-testid="evidence">
    <strong>Evidence</strong>
    <div className="table-wrap"><table className="portal-table"><tbody>
      {rows.map(([label, value]) => <tr key={label}><th scope="row">{label}</th><td>{value}</td></tr>)}
    </tbody></table></div>
    {data.self_declared_income && <p className="subtitle">The income used for this score comes from the borrower’s own khata or farm details, counted at half value. Check the khata or proof of land before lending.</p>}
  </div>;
}

function Queue({ canReview, aiOn }: { canReview: boolean; aiOn: boolean }) {
  const [rows, setRows] = useState<Application[] | null>(null);
  const [chosen, setChosen] = useState<Application | null>(null);
  const [events, setEvents] = useState<Event[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [offset, setOffset] = useState(0);
  const [waiting, setWaiting] = useState(false);
  const panel = useRef<HTMLHeadingElement>(null);

  // The case opens under a long table, so take the officer there
  useEffect(() => {
    panel.current?.focus({ preventScroll: true });
    panel.current?.scrollIntoView({ block: "start" });
  }, [chosen]);

  useEffect(() => {
    let active = true;
    setRows(null);
    setError("");
    request<Application[]>(`/applications?offset=${offset}${waiting ? "&status=needs_review" : ""}`).then((result) => { if (active) setRows(result); }, (e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [offset, waiting]);

  useEffect(() => {
    if (!chosen) return;
    let active = true;
    setEvents(null);
    setError("");
    request<Event[]>(`/applications/${chosen.id}/reviews`).then((result) => { if (active) setEvents(result); }, (e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [chosen]);

  const record = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!chosen) return;
    setBusy(true);
    setError("");
    const form = event.currentTarget;
    const values = new FormData(form);
    const endpoint = `/applications/${chosen.id}/reviews`;
    try {
      await request(endpoint, "POST", { outcome: values.get("outcome"), note: values.get("note") });
      form.reset();
      setEvents(await request<Event[]>(endpoint));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <section className="card portal-card">
        <h2>Borrower applications</h2>
        <label className="portal-check queue-filter"><input type="checkbox" data-testid="only_waiting" checked={waiting} onChange={(e) => { setChosen(null); setOffset(0); setWaiting(e.target.checked); }} /> Only cases that need review</label>
        {error && <p className="error" role="alert">{error}</p>}
        {rows == null ? <p role="status">{error ? "Applications could not be loaded." : "Loading applications…"}</p> : rows.length === 0 ? <p className="subtitle">No applications on this page.</p> :
          <div className="table-wrap"><table className="portal-table">
            <thead><tr><th className="wide-only">Received</th><th>Amount</th><th>Score</th><th>Status</th><th>Case</th></tr></thead>
            <tbody>{rows.map((row) => (
              <tr key={row.id}>
                <td className="wide-only">{dateTime(row.created_at)}</td><td>{money.format(row.amount_bdt)}</td><td>{row.score ?? "Pending"}</td>
                <td>{row.status === "needs_review" ? <span className="badge review">Needs review</span> : readableStatus(row.status)}</td>
                <td><button className="portal-secondary" disabled={busy} aria-label={`Case details, ${money.format(row.amount_bdt)}, ${dateTime(row.created_at)}`} aria-expanded={chosen?.id === row.id} onClick={() => setChosen(chosen?.id === row.id ? null : row)}>Open</button></td>
              </tr>
            ))}</tbody>
          </table></div>}
        <div className="portal-actions">
          <button className="portal-secondary" disabled={offset === 0} onClick={() => { setChosen(null); setOffset(offset - 50); }}>Previous</button>
          <button className="portal-secondary" disabled={rows?.length !== 50} onClick={() => { setChosen(null); setOffset(offset + 50); }}>Next</button>
        </div>
      </section>
      {chosen && <section className="card portal-card">
        <h2 ref={panel} tabIndex={-1}>Case review</h2>
        <button className="portal-secondary case-close" onClick={() => setChosen(null)}>Back to the list</button>
        <p className="subtitle">Received {dateTime(chosen.created_at)} · {money.format(chosen.amount_bdt)}<br /><small>{chosen.id}</small></p>
        {chosen.score != null && <EvidencePanel id={chosen.id} key={`evidence-${chosen.id}`} />}
        {canReview && aiOn && chosen.score != null && <AiBrief id={chosen.id} key={`brief-${chosen.id}`} />}
        {canReview && <form className="portal-form" onSubmit={record} key={chosen.id}>
          <label>Review status<select name="outcome"><option value="in_review">In review</option><option value="follow_up">Follow-up needed</option><option value="closed">Closed</option></select></label>
          <label className="portal-note">Internal note<textarea name="note" required maxLength={600} rows={3} placeholder="Record the next action without including personal data" /></label>
          <button className="btn" disabled={busy}>Record review</button>
        </form>}
        {events?.length === 0 && <p className="subtitle">No staff reviews have been recorded.</p>}
        {events?.map((event) => <article className="portal-event" key={event.id}>
          <strong>{labels[event.details.outcome ?? ""]}</strong>
          <p>{event.details.note}</p>
          <p className="subtitle">{event.details.actor} · {dateTime(event.created_at)}</p>
        </article>)}
      </section>}
    </>
  );
}

function Audit() {
  const [events, setEvents] = useState<Event[] | null>(null);
  const [error, setError] = useState("");
  const [offset, setOffset] = useState(0);
  useEffect(() => {
    let active = true;
    setEvents(null);
    setError("");
    request<Event[]>(`/audit?offset=${offset}`).then((result) => { if (active) setEvents(result); }, (e) => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [offset]);
  return <section className="card portal-card">
    <h2>Audit history</h2>
    {error && <p className="error" role="alert">{error}</p>}
    {events == null && !error && <p role="status">Loading events…</p>}
    {events?.length === 0 && <p className="subtitle">No activity on this page.</p>}
    {events?.map((event) => <article className="portal-event" key={event.id}><strong>{labels[event.event]}</strong><p className="subtitle">{event.details.actor} · {dateTime(event.created_at)}</p></article>)}
    <div className="portal-actions">
      <button className="portal-secondary" disabled={offset === 0} onClick={() => setOffset(offset - 50)}>Previous</button>
      <button className="portal-secondary" disabled={events?.length !== 50} onClick={() => setOffset(offset + 50)}>Next</button>
    </div>
  </section>;
}

export default function Admin({ themeButton }: { themeButton: ReactNode }) {
  const [actor, setActor] = useState<Actor | null>(null);
  const [checking, setChecking] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [view, setView] = useState("");
  const [params, setParams] = useSearchParams();
  const [config, setConfig] = useState({ demo_staff: false, ai_available: false });

  const enter = async (path: string, body?: unknown) => {
    setBusy(true);
    setError("");
    try {
      const response = await request<{ account: Actor; token: string }>(path, "POST", body);
      setStaffToken(response.token);
      setActor(response.account);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const open = async () => {
      if (getStaffToken()) {
        try {
          return setActor(await request<Actor>("/me"));
        } catch {
          setStaffToken(null);
        }
      }
      if (params.has("demo")) await enter("/demo-login");
    };
    void open().finally(() => {
      setChecking(false);
      if (params.has("demo")) setParams({}, { replace: true }); // so signing out stays signed out
    });
    apiGet<typeof config>("/portal/config", "").then(setConfig, () => {});
  }, []);

  const signIn = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    await enter("/login", { username: data.get("username"), password: data.get("password") });
  };

  const signOut = async () => {
    await request("/logout", "POST").catch(() => {});
    setStaffToken(null);
    setActor(null);
    setView("");
  };

  if (checking) return <main className="login"><p role="status">Checking staff session…</p></main>;
  if (!actor) return <main className="login">
    <form onSubmit={signIn}>
      <div className="brand">TrustLedger</div>
      <h1 className="portal-login-title">Staff sign-in</h1>
      <label className="portal-login-field">Username<input name="username" autoComplete="username" required maxLength={80} /></label>
      <label className="portal-login-field">Password<input name="password" type="password" autoComplete="current-password" required maxLength={128} /></label>
      {error && <div className="error" role="alert">{error}</div>}
      <button className="btn" disabled={busy}>Sign in</button>
      {config.demo_staff && <button className="btn secondary" type="button" data-testid="demo_officer" disabled={busy} onClick={() => void enter("/demo-login")}>Try as a demo loan officer</button>}
      <a href="/app/">Borrower site</a>
    </form>
  </main>;

  const allowed = (scope: string) => actor.permissions.includes(scope);
  const tabs = [
    { id: "applications", label: "Applications", permission: "applications:read" },
    { id: "staff", label: "Staff accounts", permission: "staff:manage" },
    { id: "audit", label: "Audit history", permission: "audit:read" },
  ].filter((tab) => allowed(tab.permission));
  const selected = tabs.some((tab) => tab.id === view) ? view : tabs[0]?.id;
  return <div className="layout">
    <aside className="sidebar">
      <div className="brand">TrustLedger</div>
      <nav className="nav" aria-label="Staff workspace">
        {tabs.map((tab) => <button className={selected === tab.id ? "active" : ""} key={tab.id} onClick={() => setView(tab.id)}>{tab.label}</button>)}
        {allowed("reports:read") && <Link to="/">Portfolio reports</Link>}
      </nav>
      <div className="spacer" />
      {themeButton}
      <button onClick={() => void signOut()}>Sign out</button>
    </aside>
    <main className="portal-main">
      <h1>Staff workspace</h1>
      <p className="subtitle">{actor.role === "demo" ? labels.demo : `${actor.username} · ${labels[actor.role]}`}</p>
      {actor.role === "demo" && <p className="demo-note" data-testid="demo_note">
        Sample data only. Notes you record are visible to other demo visitors. <a href="/app/">Switch to the borrower side</a>
      </p>}
      {selected === "applications" && <Queue canReview={allowed("applications:review")} aiOn={config.ai_available} />}
      {selected === "staff" && <StaffAccounts actor={actor} />}
      {selected === "audit" && <Audit />}
      {!selected && <section className="card portal-card"><h2>Portfolio reports</h2><p>Review portfolio performance and fairness reporting.</p><Link to="/">Open reports</Link></section>}
    </main>
  </div>;
}
