export const pct = (v: number | null | undefined, digits = 1): string =>
  v === null || v === undefined ? "—" : `${(v * 100).toFixed(digits)}%`;

export const num = (v: number | null | undefined): string =>
  v === null || v === undefined ? "—" : v.toLocaleString("en-US");

export const GAP_LIMIT = 0.05;

export const BAND_COLORS: Record<string, string> = {
  Excellent: "var(--tl-color-band-excellent)",
  Good: "var(--tl-color-band-good)",
  Fair: "var(--tl-color-band-fair)",
  Building: "var(--tl-color-band-building)",
};

export const GROUP_LABELS: Record<string, string> = {
  F_rural: "Women · rural",
  F_urban: "Women · urban",
  M_rural: "Men · rural",
  M_urban: "Men · urban",
};

/** One date style everywhere: 25 Dec 2026, 01:11 */
export const dateTime = (iso: string): string =>
  new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });

/** What happened to a decision. A case waiting for an officer is not a refusal. */
export function outcome(d: { approved: boolean; status: string | null }): { label: string; tone: "pass" | "fail" | "review" } {
  if (d.status === "needs_review") return { label: "Needs review", tone: "review" };
  return d.approved ? { label: "Approved", tone: "pass" } : { label: "Declined", tone: "fail" };
}

export const FEATURE_LABELS: Record<string, string> = {
  monthly_inflow_bdt: "Money in per month (BDT)",
  income_volatility: "Income volatility",
  months_on_wallet: "Months on wallet",
  txn_per_month: "Transactions per month",
  bills_on_time: "Bills paid on time",
  recharge_regularity: "Recharge regularity",
  savings_ratio: "Savings ratio",
  sends_money_home: "Sends money home",
  bhorsha_score: "Bhorsha score",
  loan_to_income: "Loan to income ratio",
};

const SHARES = ["bills_on_time", "recharge_regularity", "savings_ratio"];
export function featureValue(name: string, value: number | null): string {
  if (value === null) return "Not available";
  if (name === "sends_money_home") return value ? "Yes" : "No";
  return SHARES.includes(name) ? pct(value) : Number(value).toLocaleString("en-US");
}

const NAMES: Record<string, string> = {
  threshold_present: "Group cut-off exists",
  no_sensitive_inputs: "No gender, region or division in the model",
  threshold_applied: "Group cut-off was applied",
  reasons_present: "Reasons were given",
  data_agent: "Data check",
  bhorsha_router: "Bhorsha needed?",
  scoring_agent: "Scoring",
  explainer_agent: "Explanation",
  fairness_agent: "Fairness check",
  finalize: "Final decision",
};
/** Readable name for a check or an agent step; unknown ones lose their underscores. */
export const readable = (key: string): string => NAMES[key] ?? key.replaceAll("_", " ");
