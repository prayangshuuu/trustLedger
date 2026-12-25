// HTTP client for the TrustLedger API with retries and exponential backoff (port of api_client.dart
// and trustledger_api.dart).

export type Json = any; // eslint-disable-line @typescript-eslint/no-explicit-any
export type Profile = { gender: string; region: string; division: string };
export type Credentials = { username: string; password: string; email?: string };
export type SignInStep = { step: "email" | "code" | "biometric"; ticket?: string; email?: string; web_create?: Json; web_get?: Json };
export type ApplicationRow = {
  id: string; amount_bdt: number; status: string; created_at: string; decision_id: string | null; score: number | null; existing_monthly_bdt?: number | null;
};
export type ChatTurn = { role: "user" | "assistant"; content: string };
export type AssistantReply = { answer: string; off_topic: boolean; sources: { title: string; url: string }[] };
export type Kind = "network" | "server" | "consent" | "client";

export class ApiException extends Error {
  constructor(public kind: Kind, message: string, public status?: number) {
    super(message);
  }
  get l10nKey(): string {
    return { network: "err_network", server: "err_server", consent: "err_consent", client: "err_generic" }[this.kind];
  }
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export class ApiClient {
  token: string | null = null;
  constructor(
    public baseUrl: string,
    public apiKey = "",
    public maxAttempts = 3,
    public baseDelay = 400,
    public timeout = 30_000,
    public writeTimeout = 240_000, // AI steps on a local model take a while
  ) {}

  private headers(json = true): Record<string, string> {
    const h: Record<string, string> = {};
    if (json) h["Content-Type"] = "application/json";
    if (this.apiKey) h["X-API-Key"] = this.apiKey;
    if (this.token) h["Authorization"] = `Bearer ${this.token}`;
    return h;
  }

  get(path: string) {
    return this.send(path, () => ({ method: "GET", headers: this.headers() }));
  }
  post(path: string, body?: unknown) {
    return this.send(path, () => ({ method: "POST", headers: this.headers(), body: JSON.stringify(body ?? {}) }));
  }
  put(path: string, body: unknown) {
    return this.send(path, () => ({ method: "PUT", headers: this.headers(), body: JSON.stringify(body) }));
  }
  delete(path: string) {
    return this.send(path, () => ({ method: "DELETE", headers: this.headers() }));
  }
  postFile(path: string, fields: Record<string, string | null | undefined>, file: Blob, filename: string) {
    return this.send(path, () => {
      const form = new FormData();
      for (const [k, v] of Object.entries(fields)) if (v != null) form.append(k, v);
      form.append("file", file, filename);
      return { method: "POST", headers: this.headers(false), body: form };
    });
  }

  private async send(path: string, init: () => RequestInit): Promise<Json> {
    let last: ApiException | null = null;
    const attempts = init().method === "GET" ? this.maxAttempts : 1;
    for (let attempt = 1; attempt <= attempts; attempt++) {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), attempts > 1 ? this.timeout : this.writeTimeout);
      try {
        const resp = await fetch(`${this.baseUrl}${path}`, { ...init(), signal: ctrl.signal });
        const text = await resp.text();
        let body: Json = null;
        if (text) {
          try {
            body = JSON.parse(text);
          } catch {
            throw new ApiException("server", "invalid JSON", resp.status);
          }
        }
        if (resp.status < 400) return body;
        const isMap = body && typeof body === "object" && !Array.isArray(body);
        const detail = isMap ? String(body.detail ?? body.error ?? "") : text;
        if (resp.status >= 500) {
          last = new ApiException("server", detail, resp.status);
        } else if (resp.status === 403 && isMap && body.error === "CONSENT_MISSING") {
          throw new ApiException("consent", detail, 403);
        } else {
          throw new ApiException("client", detail, resp.status);
        }
      } catch (e) {
        if (e instanceof ApiException) {
          if (e.kind !== "server") throw e;
          last = e;
        } else {
          last = new ApiException("network", String(e));
        }
      } finally {
        clearTimeout(timer);
      }
      if (attempt < attempts) await sleep(this.baseDelay * (1 << (attempt - 1)));
    }
    throw last!;
  }
}

export interface BankAccount {
  bank_id: string;
  account_id: string;
  label: string;
}

/** Typed wrappers around the TrustLedger REST API. */
export class TrustLedgerApi {
  constructor(public client: ApiClient) {}

  config(): Promise<{ demo_mode: boolean; demo_logins: boolean; android_app_mb: number | null; bank_available: boolean; till_available: boolean; external_ai?: boolean; hosted_abroad?: boolean; privacy_contact?: string | null; ai_available: boolean; bhorsha_available: boolean; ocr_available: boolean }> {
    return this.client.get("/portal/config");
  }
  startSignIn(mode: "login" | "register", values: Credentials | (Credentials & Profile), lang: string): Promise<SignInStep> {
    return this.client.post(`/portal/borrower/${mode === "login" ? "sign-in" : "sign-up"}`, { ...values, lang });
  }
  checkCode(ticket: string, code: string): Promise<SignInStep> {
    return this.client.post("/portal/borrower/code", { ticket, code });
  }
  resendCode(ticket: string) {
    return this.client.post("/portal/borrower/code/resend", { ticket });
  }
  async finishSignIn(ticket: string, web: Json) {
    const session = await this.client.post("/portal/borrower/biometric", { ticket, web });
    this.client.token = session.token;
    return session.user_id as string;
  }
  async demoLogin(persona: string) {
    const session = await this.client.post("/portal/borrower/demo-login", { persona });
    this.client.token = session.token;
    return session.user_id as string;
  }
  profile(): Promise<Profile> {
    return this.client.get("/portal/borrower/profile");
  }
  saveProfile(profile: Profile): Promise<Profile> {
    return this.client.put("/portal/borrower/profile", profile);
  }
  createDraft(amount: number, existing: number): Promise<{ id: string; amount_bdt: number }> {
    return this.client.post("/portal/borrower/applications", { amount_bdt: amount, existing_monthly_bdt: existing });
  }
  updateDraft(id: string, amount: number, existing: number) {
    return this.client.put(`/portal/borrower/applications/${id}`, { amount_bdt: amount, existing_monthly_bdt: existing });
  }
  deleteDraft(id: string) {
    return this.client.delete(`/portal/borrower/applications/${id}`);
  }
  applications(offset: number): Promise<ApplicationRow[]> {
    return this.client.get(`/portal/borrower/applications?offset=${offset}`);
  }
  personas(): Promise<Json[]> {
    return this.client.get("/demo/personas");
  }
  async startSession(userId: string) {
    const resp = await this.client.post("/auth/session", { user_id: userId });
    this.client.token = resp.token;
  }
  grantConsent(userId: string, source: string) {
    return this.client.post("/consent", { user_id: userId, source });
  }
  revokeConsent(source: string) {
    return this.client.delete(`/consent/${source}`);
  }
  me() {
    return this.client.get("/me");
  }
  apply(userId: string, amount: number, sms: string[] | null, draft: string | null) {
    return this.client.post("/apply", {
      user_id: userId, amount_bdt: amount, ...(sms ? { sms } : {}), ...(draft ? { application_id: draft } : {}),
    });
  }
  /** documentType null lets the server detect the type (bill, receipt or khata page). */
  uploadDocument(userId: string, file: Blob, filename: string, documentType: string | null = "utility_bill") {
    return this.client.postFile("/documents", { user_id: userId, document_type: documentType }, file, filename);
  }
  bhorshaStart(userId: string) {
    return this.client.post("/bhorsha/start", { user_id: userId });
  }
  bhorshaAnswer(sessionId: string, answer: string, elapsed: number, lang: string) {
    return this.client.post(`/bhorsha/${sessionId}/answer`, { answer, elapsed_seconds: elapsed, lang });
  }
  bhorshaResult(sessionId: string) {
    return this.client.get(`/bhorsha/${sessionId}/result`);
  }
  explain(decisionId: string) {
    return this.client.get(`/explain/${decisionId}`);
  }
  loan(applicationId: string) {
    return this.client.get(`/loans/${applicationId}`);
  }
  disburse(applicationId: string) {
    return this.client.post(`/loans/${applicationId}/disburse`, { accepted_terms: true });
  }
  repay(applicationId: string, amount: number, key: string) {
    return this.client.post(`/loans/${applicationId}/repayments`, { amount_bdt: amount, on_time: true, idempotency_key: key });
  }
  upgradeLimit(applicationId: string) {
    return this.client.post(`/loans/${applicationId}/limit-upgrade`);
  }
  async registerUser(opts: { phone?: string; gender?: string; region?: string; division?: string } = {}) {
    const { phone, gender = "F", region = "urban", division = "Dhaka" } = opts;
    const resp = await this.client.post("/auth/register", { ...(phone ? { phone } : {}), gender, region, division });
    this.client.token = resp.token;
    return resp;
  }
  uploadSms(userId: string, opts: { file?: Blob; filename?: string; rawText?: string }) {
    if (opts.file && opts.filename) return this.client.postFile("/upload/sms", { user_id: userId }, opts.file, opts.filename);
    return this.client.post("/upload/sms", { user_id: userId, ...(opts.rawText != null ? { raw_text: opts.rawText } : {}) });
  }
  uploadStatement(userId: string, file: Blob, filename: string, password: string): Promise<{ transactions: Json[] }> {
    return this.client.postFile("/upload/statement", { user_id: userId, password }, file, filename);
  }
  confirmUpload(userId: string, transactions: Json[], billRecords: Json[] = [], requestedAmount = 15000) {
    return this.client.post("/upload/confirm", {
      user_id: userId,
      transactions,
      bill_records: billRecords,
      requested_amount_bdt: requestedAmount,
    });
  }
  bankAccounts(userId: string, token: string): Promise<{ accounts: BankAccount[] }> {
    return this.client.post("/connect/open-bank/accounts", { user_id: userId, access_token: token });
  }
  bankTransactions(userId: string, token: string, account: BankAccount): Promise<{ transactions: Json[] }> {
    return this.client.post("/connect/open-bank", { user_id: userId, access_token: token, bank_id: account.bank_id, account_id: account.account_id });
  }
  tillPayments(userId: string, token: string, shortCode: string): Promise<{ transactions: Json[] }> {
    return this.client.post("/connect/mpesa-till", { user_id: userId, access_token: token, short_code: shortCode });
  }
  sampleTill(userId: string): Promise<{ transactions: Json[] }> {
    return this.client.post("/connect/mpesa-till/sample", { user_id: userId });
  }
  sampleBank(userId: string): Promise<{ transactions: Json[] }> {
    return this.client.post("/connect/open-bank/sample", { user_id: userId });
  }
  assessFarm(userId: string, latitude: number, longitude: number, areaDecimal: number, crops: string[]) {
    return this.client.post("/farm/assess", { user_id: userId, latitude, longitude, area_decimal: areaDecimal, crops });
  }
  ask(message: string, history: ChatTurn[], lang: string): Promise<AssistantReply> {
    return this.client.post("/assistant/chat", { message, history: history.slice(-6), lang });
  }
  aiHealth() {
    return this.client.get("/health/ai");
  }
  exportMe(): Promise<Json> {
    return this.client.get("/me/export");
  }
  requestReview(applicationId: string): Promise<{ status: string }> {
    return this.client.post(`/portal/borrower/applications/${applicationId}/review-request`);
  }
  deleteMe() {
    return this.client.delete("/me");
  }
}
