import { ReactNode, createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { num2, type Lang } from "./lib/l10n";
import { ApiException } from "./lib/api";
import { AppState } from "./lib/state";

// ------------------------------------------------------------------ icons (Material, 24px grid)
const paths = {
  globe: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm7.74 9h-3.25a16 16 0 0 0-1.46-5.93A8.04 8.04 0 0 1 19.74 11ZM12 4c.85 1.22 2.22 3.63 2.49 7H9.51C9.78 7.63 11.15 5.22 12 4ZM8.97 5.07A16 16 0 0 0 7.51 11H4.26a8.04 8.04 0 0 1 4.71-5.93ZM4.26 13h3.25a16 16 0 0 0 1.46 5.93A8.04 8.04 0 0 1 4.26 13ZM12 20c-.85-1.22-2.22-3.63-2.49-7h4.98c-.27 3.37-1.64 5.78-2.49 7Zm3.03-1.07A16 16 0 0 0 16.49 13h3.25a8.04 8.04 0 0 1-4.71 5.93Z",
  check: "m9 16.2-4.2-4.2-1.4 1.4L9 19l12-12-1.4-1.4z",
  beaker: "M9 3v2h1v5.24l-5.4 7.71A2 2 0 0 0 6.24 21h11.52a2 2 0 0 0 1.64-3.05L14 10.24V5h1V3H9Zm3 7.87L14.88 15H9.12L12 10.87ZM7.72 17h8.56l1.48 2H6.24l1.48-2Z",
  chart: "M3 3h2v16h16v2H3zm5 9h3v5H8zm5-4h3v9h-3zm5-4h3v13h-3z",
  verified_user: "M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm-2 16l-4-4 1.41-1.41L10 14.17l6.59-6.59L18 9l-8 8z",
  lock_open: "M12 17c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm6-9h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6h1.9c0-1.71 1.39-3.1 3.1-3.1 1.71 0 3.1 1.39 3.1 3.1v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm0 12H6V10h12v10z",
  lock: "M12 17c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm6-9h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zM8.9 6c0-1.71 1.39-3.1 3.1-3.1s3.1 1.39 3.1 3.1v2H8.9V6zM18 20H6V10h12v10z",
  wallet: "M21 18v1c0 1.1-.9 2-2 2H5c-1.11 0-2-.9-2-2V5c0-1.1.89-2 2-2h14c1.1 0 2 .9 2 2v1h-9c-1.11 0-2 .9-2 2v8c0 1.1.89 2 2 2h9zm-9-2h10V8H12v8zm4-2.5c-.83 0-1.5-.67-1.5-1.5s.67-1.5 1.5-1.5 1.5.67 1.5 1.5-.67 1.5-1.5 1.5z",
  arrow_forward: "M12 4l-1.41 1.41L16.17 11H4v2h12.17l-5.58 5.59L12 20l8-8z",
  arrow_back: "M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z",
  arrow_up: "M4 12l1.41 1.41L11 7.83V20h2V7.83l5.58 5.59L20 12l-8-8-8 8z",
  arrow_down: "M20 12l-1.41-1.41L13 16.17V4h-2v12.17l-5.58-5.59L4 12l8 8 8-8z",
  check_circle: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
  unchecked: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8z",
  sms: "M20 2H4c-1.1 0-1.99.9-1.99 2L2 22l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM9 11H7V9h2v2zm4 0h-2V9h2v2zm4 0h-2V9h2v2z",
  receipt: "M19.5 3.5L18 2l-1.5 1.5L15 2l-1.5 1.5L12 2l-1.5 1.5L9 2 7.5 3.5 6 2 4.5 3.5 3 2v20l1.5-1.5L6 22l1.5-1.5L9 22l1.5-1.5L12 22l1.5-1.5L15 22l1.5-1.5L18 22l1.5-1.5L21 22V2l-1.5 1.5zM19 19.09H5V4.91h14v14.18zM6 15h12v2H6zm0-4h12v2H6zm0-4h12v2H6z",
  upload_file: "M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm4 18H6V4h7v5h5v11zM8 15.01l1.41 1.41L11 14.84V19h2v-4.16l1.59 1.59L16 15.01 12.01 11z",
  photo_library: "M22 16V4c0-1.1-.9-2-2-2H8c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2zm-11-4l2.03 2.71L16 11l4 5H8l3-4zM2 6v14c0 1.1.9 2 2 2h14v-2H4V6H2z",
  camera: "M12 15.2a3.2 3.2 0 100-6.4 3.2 3.2 0 000 6.4zM9 2L7.17 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2h-3.17L15 2H9zm3 15c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5z",
  edit: "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a.996.996 0 000-1.41l-2.34-2.34a.996.996 0 00-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z",
  delete: "M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM8 9h8v10H8V9zm7.5-5l-1-1h-5l-1 1H5v2h14V4z",
  delete_forever: "M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zm2.46-7.12l1.41-1.41L12 12.59l2.12-2.12 1.41 1.41L13.41 14l2.12 2.12-1.41 1.41L12 15.41l-2.12 2.12-1.41-1.41L10.59 14l-2.13-2.12zM15.5 4l-1-1h-5l-1 1H5v2h14V4z",
  lightbulb: "M9 21c0 .55.45 1 1 1h4c.55 0 1-.45 1-1v-1H9v1zm3-19C8.14 2 5 5.14 5 9c0 2.38 1.19 4.47 3 5.74V17c0 .55.45 1 1 1h6c.55 0 1-.45 1-1v-2.26c1.81-1.27 3-3.36 3-5.74 0-3.86-3.14-7-7-7zm2.85 11.1l-.85.6V16h-4v-2.3l-.85-.6A4.997 4.997 0 017 9c0-2.76 2.24-5 5-5s5 2.24 5 5c0 1.63-.8 3.16-2.15 4.1z",
  shield: "M12 1L3 5v6c0 5.55 3.84 10.74 9 12 5.16-1.26 9-6.45 9-12V5l-9-4zm0 2.18l7 3.12v4.7c0 4.52-2.98 8.69-7 9.93-4.02-1.24-7-5.41-7-9.93V6.3l7-3.12z",
  warning: "M12 5.99L19.53 19H4.47L12 5.99M12 2L1 21h22L12 2zm1 14h-2v2h2v-2zm0-6h-2v4h2v-4z",
  send: "M2.01 21L23 12 2.01 3 2 10l15 2-15 2z",
  settings: "M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z",
} as const;

export type IconName = keyof typeof paths;

export function Icon({ name, size = 24, color, label }: { name: IconName; size?: number; color?: string; label?: string }) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      style={{ fill: color ?? "currentColor" }}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
    >
      <path d={paths[name]} />
    </svg>
  );
}

export const Spinner = ({ size = 24, light = false }: { size?: number; light?: boolean }) => (
  <span className={`spinner${light ? " light" : ""}`} style={{ width: size, height: size }} aria-hidden="true" />
);

// ------------------------------------------------------------------ snackbar
type Toast = { id: number; text: string; action?: { label: string; onClick: () => void } };
const ToastCtx = createContext<(t: Omit<Toast, "id">) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<Toast | null>(null);
  const show = useCallback((t: Omit<Toast, "id">) => setToast({ ...t, id: Date.now() }), []);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 5000);
    return () => clearTimeout(timer);
  }, [toast]);
  return (
    <ToastCtx.Provider value={show}>
      {children}
      <div className="snackbar-host" role="status" aria-live="polite">
        {toast && (
          <div className="snackbar" key={toast.id}>
            <span>{toast.text}</span>
            {toast.action && (
              <button
                className="snackbar-action"
                onClick={() => {
                  setToast(null);
                  toast.action!.onClick();
                }}
              >
                {toast.action.label}
              </button>
            )}
          </div>
        )}
      </div>
    </ToastCtx.Provider>
  );
}

export const useToast = () => useContext(ToastCtx);

/** Show a Bangla-friendly error with an optional retry action. */
export function useShowError(state: AppState) {
  const toast = useToast();
  return useCallback(
    (error: unknown, onRetry?: () => void) => {
      const key = error instanceof ApiException ? error.l10nKey : "err_generic";
      toast({ text: state.t(key), action: onRetry ? { label: state.t("retry"), onClick: onRetry } : undefined });
    },
    [state, toast],
  );
}

// ------------------------------------------------------------------ web shell
export const staffUrl: string = import.meta.env.VITE_ADMIN_URL || "/admin";
export const officerDemoUrl = `${staffUrl}?demo=1`;

export function SiteHeader({ state }: { state: AppState }) {
  const { pathname } = useLocation();
  return (
    <header className="site-header">
      <div className="site-header-inner site-width">
        <Link to="/" className="brand" aria-label={`TrustLedger · ${state.t("home")}`}>
          <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
          <span lang="en">Trust<span className="brand-accent">Ledger</span></span>
        </Link>
        <nav className="header-actions" aria-label={state.t("site_navigation")}>
          {pathname === "/" && <>
            <a className="landing-nav-link" href="#how-it-works">{state.t("how_it_works")}</a>
            <a className="landing-nav-link" href="#about">{state.t("about_title")}</a>
          </>}
          {pathname === "/" && !state.hasSession && !state.demoEnabled && (
            <Link className="btn btn-outlined" to="/login">
              {state.t("sign_in")}
            </Link>
          )}
          <button
            className="btn btn-outlined language-button"
            data-testid="lang_toggle"
            onClick={state.toggleLanguage}
            aria-label={state.lang === "bn" ? "Switch to English" : "বাংলায় দেখুন"}
          >
            <Icon name="globe" size={17} />
            <span lang={state.lang === "bn" ? "en" : "bn"}>{state.lang === "bn" ? "English" : "বাংলা"}</span>
          </button>
          {state.hasSession && state.aiAvailable && pathname !== "/assistant" && (
            <Link className="btn btn-outlined settings-link" data-testid="open_assistant" to="/assistant" aria-label={state.t("assistant_title")}>
              <Icon name="sms" size={17} />
              <span>{state.t("assistant_nav")}</span>
            </Link>
          )}
          {state.hasSession && pathname !== "/settings" && (
            <Link className="btn btn-outlined settings-link" data-testid="open_settings" to="/settings" aria-label={state.t("settings")}>
              <Icon name="settings" size={17} />
              <span>{state.t("settings")}</span>
            </Link>
          )}
        </nav>
      </div>
      {state.isDemoBorrower && (
        <div className="demo-strip" data-testid="demo_strip">
          <div className="site-width">
            <span>{state.t("demo_you_are")}</span>
            <a href={officerDemoUrl} data-testid="demo_switch">{state.t("demo_switch")}</a>
          </div>
        </div>
      )}
    </header>
  );
}

const stages = [
  { label: "consent_title", routes: ["/consent"] },
  { label: "journey_data", routes: ["/connect", "/review", "/bhorsha", "/processing"] },
  { label: "journey_score", routes: ["/score", "/reasons"] },
  { label: "journey_loan", routes: ["/loan", "/repay"] },
];

export function TLScaffold({
  state,
  title,
  intro,
  children,
  bottom,
}: {
  state: AppState;
  title: string;
  intro?: string;
  children: ReactNode;
  bottom?: ReactNode;
}) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const active = stages.findIndex(({ routes }) => routes.includes(pathname));
  const canGoBack = ((window.history.state as { idx?: number } | null)?.idx ?? 0) > 0;
  const isDemo = state.personaKey != null && state.personaKey !== "real_user";
  return (
    <div className="workspace site-width">
      <aside className="workspace-rail">
        {active >= 0 && <h2>{state.t("journey")}</h2>}
        {active >= 0 && (
          <ol className="journey">
            {stages.map(({ label }, index) => (
              <li key={label} data-stage={index < active ? "done" : index === active ? "active" : "upcoming"} aria-current={index === active ? "step" : undefined}>
                <span className="stage-marker" aria-hidden="true">
                  {index < active ? <Icon name="check" size={15} /> : num2(index + 1, state.lang)}
                </span>
                <span className="stage-name">{state.t(label)}</span>
              </li>
            ))}
          </ol>
        )}
        <div className="rail-note">
          <Icon name={isDemo ? "beaker" : "lock"} size={18} />
          <div><strong>{state.t(isDemo ? "demo_label" : "privacy_label")}</strong><p>{state.t(isDemo ? "demo_note" : "privacy_note")}</p></div>
        </div>
      </aside>
      <main className="workspace-main">
        <header className="page-heading">
          {canGoBack ? (
            <button className="back-link" onClick={() => navigate(-1)}>
              <Icon name="arrow_back" size={16} /> {state.t("back")}
            </button>
          ) : pathname !== "/dashboard" && state.hasSession ? (
            <Link className="back-link" to="/dashboard"><Icon name="arrow_back" size={16} /> {state.t("my_dashboard")}</Link>
          ) : null}
          <h1 tabIndex={-1}>{title}</h1>
          {intro && <p>{intro}</p>}
        </header>
        <div className="page-content">{children}</div>
        {bottom && <footer className="page-actions">{bottom}</footer>}
      </main>
    </div>
  );
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      className="modal"
      ref={ref}
      aria-label={title}
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}
    >
      <div className="modal-inner">
        <h2>{title}</h2>
        {children}
      </div>
    </dialog>
  );
}

export const SectionHeader = ({ children }: { children: ReactNode }) => <h2 className="section-header">{children}</h2>;

export function Switch({ checked, onChange, disabled, testId, label }: {
  checked: boolean;
  onChange: (v: boolean) => void;
  disabled?: boolean;
  testId?: string;
  label?: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      data-testid={testId}
      disabled={disabled}
      className={`switch${checked ? " on" : ""}`}
      onClick={() => onChange(!checked)}
    >
      <span className="switch-thumb" />
    </button>
  );
}

/** A labelled consent control with a roomier click target. */
export function SwitchTile({ title, subtitle, checked, onChange, disabled, testId, icon }: {
  title: string;
  subtitle?: string;
  checked: boolean;
  onChange: (v: boolean) => void;
  disabled?: boolean;
  testId: string;
  icon?: IconName;
}) {
  return (
    <label className="preference-row">
      {icon && <span className="source-icon"><Icon name={icon} size={20} /></span>}
      <span className="tile-text">
        <strong className="tile-title" id={`${testId}-label`}>{title}</strong>
        {subtitle && <span className="tile-subtitle" id={`${testId}-description`}>{subtitle}</span>}
      </span>
      <input
        type="checkbox"
        role="switch"
        aria-checked={checked}
        aria-labelledby={`${testId}-label`}
        aria-describedby={subtitle ? `${testId}-description` : undefined}
        data-testid={testId}
        className="native-switch"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="switch-track" aria-hidden="true" />
    </label>
  );
}

// ------------------------------------------------------------------ score meter
export function bandColor(band: string) {
  return (
    { Excellent: "var(--band-excellent)", Good: "var(--band-good)", Fair: "var(--band-fair)" }[band] ?? "var(--band-building)"
  );
}

export function ScoreMeter({ score, label, color, lang, preview = false }: {
  score: number;
  label: string;
  color: string;
  lang: Lang;
  preview?: boolean;
}) {
  const value = Math.min(900, Math.max(300, score));
  const ticks = [300, 550, 650, 750, 900];
  return (
    <div className="meter">
      <div className="meter-readout">
        <span><strong className="meter-score" data-testid={preview ? undefined : "score_value"}>{num2(score, lang)}</strong><span className="meter-max"> / {num2(900, lang)}</span></span>
        <span className="meter-label" style={{ color }}><i aria-hidden="true" />{label}</span>
      </div>
      <div className="meter-scale" aria-hidden="true">
        <div className="meter-track" />
        <div className="meter-marker" style={{ left: `${((value - 300) / 600) * 100}%` }} />
        {ticks.map((tick) => (
          <span className="meter-tick" key={tick} style={{ left: `${((tick - 300) / 600) * 100}%` }}>{num2(tick, lang)}</span>
        ))}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ files
export type PickedFile = { name: string; file: File };

/** Opens the browser file picker (camera capture on phones when camera is true). */
export function pickFile(accept: string, camera = false): Promise<PickedFile | null> {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = accept;
    if (camera) input.setAttribute("capture", "environment");
    input.onchange = () => {
      const f = input.files?.[0];
      resolve(f ? { name: f.name, file: f } : null);
    };
    input.oncancel = () => resolve(null);
    input.click();
  });
}
