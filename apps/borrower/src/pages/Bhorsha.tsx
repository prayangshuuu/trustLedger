import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { num2 } from "../lib/l10n";
import { useAppState } from "../lib/state";
import { Icon, Spinner, TLScaffold, useShowError } from "../ui";

type Msg = { text: string; fromUser: boolean };

export default function Bhorsha() {
  const s = useAppState();
  const navigate = useNavigate();
  const showError = useShowError(s);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [busy, setBusy] = useState(true);
  const [startFailed, setStartFailed] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [turn, setTurn] = useState(0);
  const [total, setTotal] = useState(12);
  const askedAt = useRef(Date.now());
  const listRef = useRef<HTMLDivElement>(null);
  const bot = (text: string): Msg => ({ text, fromUser: false });

  const start = async () => {
    setStartFailed(false);
    setBusy(true);
    try {
      const q = await s.api.bhorshaStart(s.userId!);
      setSessionId(q.session_id);
      setTurn(q.turn);
      setTotal(q.total_turns);
      setMessages((m) => [...m, bot(s.t("bhorsha_intro")), bot(s.lang === "bn" ? q.question_text : q.english_translation)]);
      askedAt.current = Date.now();
      setBusy(false);
    } catch (e) {
      setStartFailed(true);
      setBusy(false);
      showError(e);
    }
  };

  const started = useRef(false);
  useEffect(() => {
    if (started.current || !s.consents.has("bhorsha") || !s.bhorshaAvailable) return;
    started.current = true;
    start();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, completed, busy]);

  const send = async () => {
    const text = input.trim();
    if (!text || sessionId == null || busy) return;
    const elapsed = (Date.now() - askedAt.current) / 1000;
    setMessages((m) => [...m, { text, fromUser: true }]);
    setInput("");
    setBusy(true);
    try {
      const r = await s.api.bhorshaAnswer(sessionId, text, elapsed, s.lang);
      const add: Msg[] = [];
      if (r.acknowledgement != null) add.push(bot(r.acknowledgement));
      if (r.completed === true) {
        setCompleted(true);
        add.push(bot(r.message ?? ""));
      } else {
        setTurn(r.turn);
        add.push(bot(s.lang === "bn" ? r.question_text : r.english_translation));
        askedAt.current = Date.now();
      }
      setMessages((m) => [...m, ...add]);
      setBusy(false);
    } catch (e) {
      setMessages((messages) => messages.slice(0, -1));
      setInput(text);
      setBusy(false);
      showError(e);
    }
  };

  const finish = async () => {
    setBusy(true);
    try {
      await s.api.bhorshaResult(sessionId!);
      navigate("/processing", { replace: true });
    } catch (e) {
      setBusy(false);
      showError(e, finish);
    }
  };

  if (!s.consents.has("bhorsha") || !s.bhorshaAvailable) {
    return (
      <TLScaffold state={s} title={s.t("bhorsha_title")}>
        <p className="notice">{s.t(s.bhorshaAvailable ? "bhorsha_consent_required" : "bhorsha_unavailable")}</p>
        <Link className="btn btn-outlined" to={s.bhorshaAvailable ? "/consent" : "/connect"}>{s.t("back")}</Link>
      </TLScaffold>
    );
  }

  return (
    <TLScaffold state={s} title={s.t("bhorsha_title")}>
      <div className="conversation">
        <div className="conversation-progress">
          <progress value={completed ? total : turn} max={total || 1} aria-label={s.t("bhorsha_title")} />
          <span>{num2(completed ? total : turn, s.lang)} / {num2(total, s.lang)}</span>
        </div>
        <div className="chat" ref={listRef} role="log" aria-label={s.t("bhorsha_title")}>
          {messages.map((m, i) => (
            <div key={i} className={`chat-message ${m.fromUser ? "user" : "bot"}`}>
              {!m.fromUser && <span className="source-icon"><Icon name="sms" size={17} /></span>}
              <div className="bubble">{m.text}</div>
            </div>
          ))}
          {startFailed && <button className="btn btn-outlined" onClick={start}>{s.t("retry")}</button>}
          {busy && !completed && <p className="inline-status muted"><Spinner size={17} />{s.t(sessionId ? "sending" : "loading")}</p>}
        </div>
        {completed ? (
          <div className="chat-input">
            <button className="btn btn-filled" data-testid="bhorsha_finish" disabled={busy} onClick={finish}>{s.t("bhorsha_done")}</button>
          </div>
        ) : (
          <form
            className="chat-input"
            onSubmit={(e) => {
              e.preventDefault();
              void send();
            }}
          >
            <textarea
              data-testid="bhorsha_input"
              className="input"
              rows={1}
              value={input}
              enterKeyHint="send"
              aria-label={s.t("type_answer")}
              placeholder={s.t("type_answer")}
              readOnly={busy || sessionId == null}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  void send();
                }
              }}
            />
            <button className="btn btn-filled" type="submit" data-testid="bhorsha_send" title={s.t("send")} aria-label={s.t("send")} disabled={busy || sessionId == null}>
              <Icon name="send" size={19} />
            </button>
          </form>
        )}
      </div>
    </TLScaffold>
  );
}
