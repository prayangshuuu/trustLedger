// App-wide state (language, borrower identity, latest decision, loan). Port of state/app_state.dart.
//
// The borrower session is retained for this browser tab. Uploaded records stay in memory.
import { useEffect, useReducer } from "react";
import { ApiClient, ApiException, Json, TrustLedgerApi } from "./api";
import { Lang, tr } from "./l10n";

const apiBaseEnv = import.meta.env.VITE_API_BASE_URL ?? "";
export const apiKey = import.meta.env.VITE_API_KEY ?? "dev-key";

/** API origin. Empty means "same origin" (the API serves the web app). */
export const resolveApiBase = () => (apiBaseEnv ? apiBaseEnv : window.location.origin);

const kUser = "tl.user";
const kPersona = "tl.persona";
const kAmount = "tl.amount";
const kLang = "tl.lang";
const kToken = "tl.session";
const kDraft = "tl.draft";
const kDemo = "tl.demo";

export function sessionGet(key: string): string | null {
  try {
    return window.sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

export function sessionSet(key: string, value: string | null | undefined) {
  try {
    if (value == null) window.sessionStorage.removeItem(key);
    else window.sessionStorage.setItem(key, value);
  } catch {
    // storage disabled (private mode): the session simply does not survive a reload
  }
}

export type TransactionSource = "sms" | "statement" | "bank" | "till";

export class AppState {
  api: TrustLedgerApi;
  lang: Lang = "bn";
  userId: string | null = null;
  personaKey: string | null = null;
  group: string | null = null;
  consents = new Set<string>();
  sms: string[] = [];
  lastDocument: Json | null = null;
  extractedTransactions: Json[] = []; // all sources together, as reviewed
  private imported: Record<TransactionSource, Json[]> = { sms: [], statement: [], bank: [], till: [] };
  extractedBills: Json[] = [];
  farm: Json | null = null; // POST /farm/assess response
  lastDataQuality: Json | null = null;
  result: Json | null = null; // POST /apply response (or a restored equivalent)
  loan: Json | null = null;
  amount = 15000;
  draftId: string | null = null;
  demoEnabled = false;
  demoLogins = false;
  demoSession = false; // signed in as a sample borrower with DEMO_LOGINS
  aiAvailable = false;
  bankAvailable = false;
  tillAvailable = false;
  externalAi = false;
  hostedAbroad = false;
  privacyContact: string | null = null;
  bhorshaAvailable = false;
  ocrAvailable = false;
  androidAppMb: number | null = null; // size of the APK this server offers

  private listeners = new Set<() => void>();

  constructor(api?: TrustLedgerApi) {
    this.api = api ?? new TrustLedgerApi(new ApiClient(resolveApiBase()));
  }

  subscribe(fn: () => void) {
    this.listeners.add(fn);
    return () => void this.listeners.delete(fn);
  }
  notify() {
    this.listeners.forEach((fn) => fn());
  }

  t = (key: string) => tr(key, this.lang);

  get hasSession() {
    return this.userId != null && this.api.client.token != null;
  }

  get isDemoBorrower() {
    return this.hasSession && (this.demoSession || (this.demoEnabled && this.personaKey !== "real_user"));
  }

  toggleLanguage = () => {
    this.lang = this.lang === "bn" ? "en" : "bn";
    sessionSet(kLang, this.lang);
    document.documentElement.lang = this.lang;
    this.notify();
  };

  /** A new import replaces only its own source. A payment seen in two sources counts once. */
  setTransactions(source: TransactionSource, rows: Json[]) {
    this.imported[source] = rows;
    const { sms, statement, bank, till } = this.imported;
    const seen = new Set<string>();
    this.extractedTransactions = [...statement, ...sms, ...bank, ...till].filter((tx) => {
      if (!tx.txn_id) return true;
      if (seen.has(tx.txn_id)) return false;
      seen.add(tx.txn_id);
      return true;
    });
    this.notify();
  }

  /** Statements cover one period each, so several add up. */
  addStatement(rows: Json[]) {
    const known = new Set(this.imported.statement.map((tx) => tx.raw_hash));
    this.setTransactions("statement", [...this.imported.statement, ...rows.filter((tx) => !known.has(tx.raw_hash))]);
  }

  importedCount(source: TransactionSource) {
    return this.imported[source].length;
  }

  /** Shown when a bank or till server is set up, for one-click demo borrowers, or to withdraw consent. */
  get bankOffered() {
    return this.bankAvailable || this.tillAvailable || this.demoSession || this.consents.has("bank");
  }

  private resetData() {
    this.result = null;
    this.loan = null;
    this.draftId = null;
    this.sms = [];
    this.lastDocument = null;
    this.extractedTransactions = [];
    this.imported = { sms: [], statement: [], bank: [], till: [] };
    this.extractedBills = [];
    this.farm = null;
    this.lastDataQuality = null;
  }

  async selectPersona(persona: Json) {
    this.userId = persona.user_id;
    this.personaKey = persona.key;
    this.group = persona.group ?? null;
    this.amount = this.personaKey === "moon" ? 15000 : this.personaKey === "student" ? 5000 : 8000;
    this.resetData();
    await this.api.startSession(this.userId!);
    this.persist();
    await this.refreshProfile();
  }

  async finishSignIn(ticket: string, credential: Json) {
    await this.openSession(await this.api.finishSignIn(ticket, credential));
  }

  async enterDemo(persona: string) {
    await this.openSession(await this.api.demoLogin(persona), true);
  }

  private async openSession(userId: string, demo = false) {
    this.demoSession = demo;
    this.userId = userId;
    this.personaKey = "real_user";
    this.group = null;
    this.amount = 15000;
    this.resetData();
    this.persist();
    const me = await this.refreshProfile();
    if (me.latest_decision) await this.restoreDecision(me.latest_decision);
    this.notify();
  }

  startApplication(amount: number, id: string) {
    this.amount = amount;
    this.resetData();
    this.draftId = id;
    this.persist();
    this.notify();
  }

  async confirmAndExtract() {
    const res = await this.api.confirmUpload(this.userId!, this.extractedTransactions, this.extractedBills, this.amount);
    this.lastDataQuality = res.data_quality ?? null;
    this.notify();
    return res;
  }

  private persist() {
    sessionSet(kUser, this.userId);
    sessionSet(kPersona, this.personaKey);
    sessionSet(kDraft, this.draftId);
    sessionSet(kDemo, this.userId && this.demoSession ? "1" : null);
    sessionSet(kToken, this.userId ? this.api.client.token : null);
    sessionSet(kAmount, this.userId == null ? null : String(this.amount));
  }

  /** Restore the current tab and reload the borrower profile from the API. */
  async restore() {
    const lang = sessionGet(kLang);
    if (lang === "bn" || lang === "en") this.lang = lang;
    document.documentElement.lang = this.lang;
    const config = await this.api.config().catch(() => null);
    this.demoEnabled = config?.demo_mode ?? false;
    this.demoLogins = config?.demo_logins ?? false;
    this.tillAvailable = config?.till_available ?? false;
    this.bankAvailable = config?.bank_available ?? false;
    this.externalAi = config?.external_ai ?? false;
    this.hostedAbroad = config?.hosted_abroad ?? false;
    this.privacyContact = config?.privacy_contact ?? null;
    this.aiAvailable = config?.ai_available ?? false;
    this.bhorshaAvailable = config?.bhorsha_available ?? false;
    this.ocrAvailable = config?.ocr_available ?? false;
    this.androidAppMb = config?.android_app_mb ?? null;
    if (this.demoEnabled) this.api.client.apiKey = apiKey;
    const saved = sessionGet(kUser);
    if (saved == null) return;
    try {
      this.userId = saved;
      this.personaKey = sessionGet(kPersona);
      this.draftId = sessionGet(kDraft);
      this.demoSession = sessionGet(kDemo) != null;
      const amt = Number.parseFloat(sessionGet(kAmount) ?? "");
      if (!Number.isNaN(amt)) this.amount = amt;
      const token = sessionGet(kToken);
      if (token) this.api.client.token = token;
      else if (this.demoEnabled && this.personaKey !== "real_user") await this.api.startSession(saved);
      else {
        this.signOut();
        return;
      }
      const me = await this.refreshProfile();
      if (me.latest_decision && !this.draftId) await this.restoreDecision(me.latest_decision);
    } catch (error) {
      if (error instanceof ApiException && [401, 403, 404].includes(error.status ?? 0)) this.signOut();
    }
    this.notify();
  }

  async restoreDecision(latest: Json) {
    const explain = await this.api.explain(latest.decision_id);
    const status: string = latest.status ?? (latest.approved === true ? "approved" : "rejected");
    this.result = {
      status: status === "disbursed" || status === "repaid" ? "approved" : status,
      trace: [],
      summary_bn: explain.summary_bn ?? null,
      grounded_tips: explain.grounded_tips?.length ? explain.grounded_tips : (explain.tips as string[]).map((tip) => ({ feature: "", text: tip, source: null })),
      decision: { ...latest, band: explain.band, reasons: explain.reasons, good: explain.good, bad: explain.bad, tips: explain.tips },
    };
    this.loan = null;
    if (typeof latest.amount_bdt === "number") this.amount = latest.amount_bdt;
    if (latest.application_id != null && (status === "disbursed" || status === "repaid")) await this.refreshLoan();
  }

  async refreshProfile() {
    const me = await this.api.me();
    this.consents = new Set<string>(me.consents);
    this.group = me.group ?? this.group;
    this.notify();
    return me;
  }

  async saveConsents(wanted: Set<string>) {
    for (const source of wanted) if (!this.consents.has(source)) await this.api.grantConsent(this.userId!, source);
    for (const source of this.consents) if (!wanted.has(source)) await this.api.revokeConsent(source);
    await this.refreshProfile();
  }

  async runApply() {
    const demoSms = this.personaKey !== "real_user" && this.sms.length ? this.sms : null;
    this.result = await this.api.apply(this.userId!, this.amount, demoSms, this.draftId);
    if (this.decision) {
      this.draftId = null;
      this.persist();
    }
    this.notify();
    return this.result;
  }

  get decision(): Json | null {
    return this.result?.decision ?? null;
  }

  get applicationId(): string | null {
    return this.decision?.application_id ?? null;
  }

  async refreshLoan() {
    if (this.applicationId == null) return;
    this.loan = await this.api.loan(this.applicationId);
    this.notify();
  }

  signOut() {
    this.userId = null;
    this.personaKey = null;
    this.resetData();
    this.consents = new Set();
    this.api.client.token = null;
    this.persist();
    this.notify();
  }

  async deleteAll() {
    await this.api.deleteMe();
    this.signOut();
  }
}

export const appState = new AppState();

/** Re-render the calling component whenever the app state notifies. */
export function useAppState(): AppState {
  const [, force] = useReducer((n: number) => n + 1, 0);
  useEffect(() => appState.subscribe(force), []);
  return appState;
}

/** Duration that honours the "reduce motion" setting. */
export function motion(ms: number) {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? 0 : ms;
}
