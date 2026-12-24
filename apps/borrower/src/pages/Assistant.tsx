import { useEffect, useRef, useState } from "react";
import { AssistantReply } from "../lib/api";
import { useAppState } from "../lib/state";
import { Icon, Spinner, TLScaffold, useShowError } from "../ui";

type Msg = { role: "user" | "assistant"; content: string; sources?: AssistantReply["sources"] };

export default function Assistant() {
  const s = useAppState();
  const showError = useShowError(s);
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, busy]);

  const ask = async (question: string) => {
    const text = question.trim();
    if (!text || busy) return;
    const history = messages.map(({ role, content }) => ({ role, content: content.slice(0, 1000) }));
    setMessages([...messages, { role: "user", content: text }]);
    setInput("");
    setBusy(true);
    try {
      const reply = await s.api.ask(text, history, s.lang);
      setMessages((m) => [...m, { role: "assistant", content: reply.answer, sources: reply.sources }]);
    } catch (e) {
      setMessages((m) => m.slice(0, -1));
      setInput(text);
      showError(e);
    } finally {
      setBusy(false);
    }
  };

  if (!s.aiAvailable) {
    return <TLScaffold state={s} title={s.t("assistant_title")}><p className="notice">{s.t("assistant_unavailable")}</p></TLScaffold>;
  }

  return (
    <TLScaffold state={s} title={s.t("assistant_title")} intro={s.t("assistant_intro")}>
      <div className="conversation">
        <div className="chat" ref={listRef} role="log" aria-label={s.t("assistant_title")}>
          <div className="chat-message bot">
            <span className="source-icon"><Icon name="sms" size={17} /></span>
            <div className="bubble">{s.t("assistant_hello")}</div>
          </div>
          {messages.length === 0 && (
            <div className="wrap">
              {["assistant_q1", "assistant_q2", "assistant_q3"].map((key) => (
                <button className="btn btn-outlined" key={key} data-testid={key} onClick={() => void ask(s.t(key))}>{s.t(key)}</button>
              ))}
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`chat-message ${m.role === "user" ? "user" : "bot"}`} data-testid={`msg_${m.role}`}>
              {m.role === "assistant" && <span className="source-icon"><Icon name="sms" size={17} /></span>}
              <div className="bubble">
                {m.content}
                {!!m.sources?.length && <div className="caption muted">{`${s.t("assistant_related")}: ${m.sources.map((x) => x.title).join(" · ")}`}</div>}
              </div>
            </div>
          ))}
          {busy && <p className="inline-status muted" role="status"><Spinner size={17} />{s.t("assistant_thinking")}</p>}
        </div>
        <form className="chat-input" onSubmit={(e) => { e.preventDefault(); void ask(input); }}>
          <textarea
            data-testid="assistant_input"
            className="input"
            rows={1}
            maxLength={600}
            value={input}
            enterKeyHint="send"
            aria-label={s.t("assistant_placeholder")}
            placeholder={s.t("assistant_placeholder")}
            readOnly={busy}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                void ask(input);
              }
            }}
          />
          <button className="btn btn-filled" type="submit" data-testid="assistant_send" aria-label={s.t("send")} disabled={busy || !input.trim()}>
            <Icon name="send" size={19} />
          </button>
        </form>
      </div>
      <p className="muted small">{s.t("assistant_note")}</p>
    </TLScaffold>
  );
}
