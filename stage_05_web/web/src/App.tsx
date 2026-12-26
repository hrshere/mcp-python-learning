import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "./api";
import type { ChatDetail, ChatSummary, Locale, SourceReference, StartingPoint, Theme, UIConfig } from "./contracts";
import { fallbackConfig } from "./fallback";
import { Icon, type IconName } from "./Icon";
import { SourceViewer } from "./SourceViewer";
import { isSendable, readPreference, resolveTheme, savePreference, validLocale, validTheme } from "./preferences";

const starterIcons: Record<StartingPoint["id"], IconName> = {
  explore_topic: "search",
  review_document: "document",
  draft_followups: "list",
};

function useSystemDark() {
  const [dark, setDark] = useState(() => window.matchMedia("(prefers-color-scheme: dark)").matches);
  useEffect(() => {
    const query = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => setDark(query.matches);
    query.addEventListener("change", update);
    update();
    return () => query.removeEventListener("change", update);
  }, []);
  return dark;
}

export function App() {
  const [locale, setLocale] = useState<Locale>(() => validLocale(readPreference("clinical.locale")));
  const [theme, setTheme] = useState<Theme>(() => validTheme(readPreference("clinical.theme")));
  const dark = useSystemDark();
  const [config, setConfig] = useState<UIConfig>(() => fallbackConfig(locale));
  const [online, setOnline] = useState(false);
  const [retry, setRetry] = useState(0);
  const [chats, setChats] = useState<ChatSummary[]>([]);
  const [chat, setChat] = useState<ChatDetail | null>(null);
  const [draft, setDraft] = useState("");
  const [drawer, setDrawer] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [atBottom, setAtBottom] = useState(true);
  const [notice, setNotice] = useState(false);
  const [source, setSource] = useState<SourceReference | null>(null);
  const splitRef = useRef<HTMLDivElement>(null);
  const sourceTrigger = useRef<HTMLButtonElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const historyRef = useRef<HTMLDivElement>(null);
  const followLatest = useRef(true);
  const operation = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    setOnline(false);
    setError(false);
    api.config(locale, controller.signal)
      .then(async (next) => {
        const list = await api.chats(controller.signal);
        if (controller.signal.aborted) return;
        setConfig(next);
        setChats(list.items);
        setOnline(true);
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setConfig(fallbackConfig(locale));
        setOnline(false);
        setError(true);
      });
    return () => controller.abort();
  }, [locale, retry]);

  useEffect(() => {
    document.documentElement.dataset.theme = resolveTheme(theme, dark);
    document.documentElement.lang = locale;
    savePreference("clinical.theme", theme);
    savePreference("clinical.locale", locale);
  }, [theme, dark, locale]);

  useEffect(() => {
    if (followLatest.current && historyRef.current) {
      historyRef.current.scrollTop = historyRef.current.scrollHeight;
    }
  }, [chat, busy]);

  useEffect(() => {
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawer(false);
    };
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, []);

  function newChat() {
    operation.current++;
    setChat(null);
    setSource(null);
    setDraft("");
    setBusy(false);
    setError(false);
    setNotice(false);
    setDrawer(false);
    followLatest.current = true;
    setAtBottom(true);
    requestAnimationFrame(() => inputRef.current?.focus());
  }

  async function openChat(id: string) {
    const token = ++operation.current;
    setDrawer(false);
    setSource(null);
    setBusy(true);
    setError(false);
    setNotice(false);
    try {
      const next = await api.chat(id);
      if (token !== operation.current) return;
      followLatest.current = true;
      setAtBottom(true);
      setChat(next);
      setDraft("");
    } catch {
      if (token === operation.current) setError(true);
    } finally {
      if (token === operation.current) setBusy(false);
    }
  }

  async function send(text = draft) {
    const value = text.trim();
    if (!isSendable(value) || busy || !online || !config.features.new_chat) return;
    const token = ++operation.current;
    setBusy(true);
    setError(false);
    setNotice(false);
    try {
      const next = chat ? await api.send(chat.id, value, locale) : await api.create(value, locale);
      if (token !== operation.current) return;
      followLatest.current = true;
      setAtBottom(true);
      setChat(next);
      setDraft("");
      setChats((old) => [next, ...old.filter((item) => item.id !== next.id)]);
    } catch {
      if (token === operation.current) {
        setError(true);
        setDraft(value);
      }
    } finally {
      if (token === operation.current) setBusy(false);
    }
  }

  function start(point: StartingPoint) {
    setDraft(point.prompt);
    setNotice(point.action === "select_file" && !config.features.attachments);
    requestAnimationFrame(() => {
      inputRef.current?.focus();
      inputRef.current?.setSelectionRange(point.prompt.length, point.prompt.length);
    });
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void send();
  }

  function closeSource() {
    setSource(null);
    requestAnimationFrame(() => sourceTrigger.current?.focus());
  }

  const labels = config.labels;
  const features = config.features;
  const displaySettings = features.theme_switcher || features.language_switcher;

  return (
    <div className="app-shell">
      {drawer && <button className="drawer-backdrop" aria-label={labels.close} onClick={() => setDrawer(false)} />}
      <aside className={`sidebar ${drawer ? "is-open" : ""}`} aria-label={labels.workspace}>
        <div className="brand">
          <span className="brand-mark"><Icon name="brand" size={23} /></span>
          <span>{labels.app_name}<small>{labels.workspace}</small></span>
          <button className="icon-button drawer-close" aria-label={labels.close} onClick={() => setDrawer(false)}><Icon name="close" /></button>
        </div>
        <button className="new-chat" data-testid="new-chat" disabled={!features.new_chat || busy} onClick={newChat}>
          <Icon name="document" size={19} /><span>{labels.new_chat}</span><Icon name="plus" size={18} />
        </button>
        <div className="sidebar-scroll">
          <section className="nav-section">
            <h2>{labels.recent_chats}</h2>
            {chats.length ? chats.map((item) => (
              <button key={item.id} className={`nav-item ${chat?.id === item.id ? "selected" : ""}`}
                data-testid={`chat-${item.id}`} onClick={() => void openChat(item.id)} disabled={busy}>
                <Icon name="chat" size={18} /><span>{item.title}</span>
              </button>
            )) : <p className="nav-empty">{labels.no_recent_chats}</p>}
          </section>
          <section className="nav-section patients">
            <h2>{labels.patients}</h2>
            <p className="nav-empty">{labels.no_patients}</p>
          </section>
        </div>
        <div className="account">
          <span className="avatar"><Icon name="brand" size={18} /></span>
          <span>{labels.doctor}<small>{labels.personal_workspace}</small></span>
        </div>
      </aside>

      <main className="workspace">
        <header className="workspace-header">
          <button className="icon-button mobile-menu" data-testid="mobile-menu" aria-label={labels.menu}
            aria-expanded={drawer} onClick={() => setDrawer(true)}><Icon name="menu" /></button>
          <div className="breadcrumbs">
            <span className="breadcrumb-root">{labels.workspace}</span>
            <span className="breadcrumb-separator"><Icon name="chevron" size={15} /></span>
            <span className="breadcrumb-current">{chat ? labels.draft_for_review : labels.new_chat}</span>
          </div>
          <div className="header-actions">
            <span className="context-badge"><span />{labels.general_chat}</span>
            {displaySettings && <details className="settings">
              <summary className="icon-button" aria-label={labels.appearance} title={labels.appearance}>
                <Icon name="sun" />
              </summary>
              <div className="settings-panel">
                {features.theme_switcher && <label>{labels.appearance}
                  <select data-testid="theme-select" value={theme} onChange={(e) => setTheme(validTheme(e.target.value))}>
                    {config.themes.map((value) => <option key={value} value={value}>{labels[value]}</option>)}
                  </select>
                </label>}
                {features.language_switcher && <label>{labels.language}
                  <select data-testid="language-select" value={locale} onChange={(e) => setLocale(validLocale(e.target.value))}>
                    {config.locales.map((value) => <option key={value.code} value={value.code}>{value.label}</option>)}
                  </select>
                </label>}
              </div>
            </details>}
          </div>
        </header>

        <div className="workspace-body">
          {!chat ? <div className="welcome" data-draft={Boolean(draft)}>
            <div className="welcome-content">
              <div className="welcome-mark"><Icon name="brand" size={37} /></div>
              <h1>{labels.heading}</h1>
              <p className="subtitle">{labels.subtitle}</p>
              <Composer {...{ labels, features, draft, setDraft, inputRef, busy, online, submit }} />
              {features.starting_points && <section className="starters" aria-label={labels.starting_points}>
                <h2>{labels.starting_points}</h2>
                {config.starting_points.map((point) => <button key={point.id} className="starter"
                  data-testid={`starting-point-${point.id}`} disabled={!online || busy}
                  onClick={() => start(point)}>
                  <span className={`starter-icon ${point.id === "review_document" ? "secondary" : ""}`}>
                    <Icon name={starterIcons[point.id]} size={19} />
                  </span>
                  <span>{point.label}</span><Icon name="chevron" size={17} />
                </button>)}
              </section>}
            </div>
          </div> : <div className={`split-view ${source ? "source-open" : ""}`} ref={splitRef}><div className="conversation">
            <div className="history" ref={historyRef} onScroll={() => {
              const el = historyRef.current;
              if (!el) return;
              const bottom = el.scrollHeight - el.scrollTop - el.clientHeight < 48;
              followLatest.current = bottom;
              setAtBottom(bottom);
            }}>
              <div className="history-content">
                <div className="conversation-title"><h1>{chat.title}</h1></div>
                {chat.messages.map((message, index) => <article key={message.id}
                  className={`message ${message.role}`} data-testid={`message-${message.role}`}>
                  <div className="message-label">
                    {message.role === "doctor" ? labels.doctor : labels.assistant}
                    {message.is_mock && <span> · {labels.draft_for_review}</span>}
                  </div>
                  <p>{message.text}</p>
                  {features.source_viewer && message.role === "assistant" && message.sources?.map((reference) =>
                    <button key={`${reference.source_id}-${reference.page_number}`} className="source-link"
                      onClick={(event) => {
                        sourceTrigger.current = event.currentTarget;
                        setSource(reference);
                      }}>
                      <Icon name="document" size={17} />{labels.view_source} · {reference.label}
                    </button>)}
                  {message.role === "assistant" && index === chat.messages.length - 1 &&
                    Boolean(message.suggested_questions?.length) &&
                    <div className="suggested-questions">
                      {message.suggested_questions?.slice(0, 3).map((question) =>
                        <button key={question} disabled={busy} onClick={() => void send(question)}>
                          <span>{question}</span><Icon name="send" size={16} />
                        </button>)}
                    </div>}
                </article>)}
              </div>
            </div>
            {!atBottom && <button className="jump" onClick={() => {
              const el = historyRef.current;
              if (el) el.scrollTop = el.scrollHeight;
              followLatest.current = true;
              setAtBottom(true);
            }}>{labels.jump_to_latest}</button>}
            <div className="composer-wrap">
              <Composer {...{ labels, features, draft, setDraft, inputRef, busy, online, submit }} />
            </div>
          </div>{source && <SourceViewer source={source} locale={locale} labels={labels}
            container={splitRef} close={closeSource} />}</div>}
          {(error || notice || busy) && <div className="feedback" role="status">
            {busy ? labels.loading : error ? labels.unavailable : labels.unavailable}
            {error && !online && <button onClick={() => setRetry((n) => n + 1)}>{labels.system} ↻</button>}
          </div>}
        </div>
        <footer className="demo-notice">{labels.demo_notice}</footer>
      </main>
    </div>
  );
}

interface ComposerProps {
  labels: UIConfig["labels"];
  features: UIConfig["features"];
  draft: string;
  setDraft: (value: string) => void;
  inputRef: React.RefObject<HTMLTextAreaElement | null>;
  busy: boolean;
  online: boolean;
  submit: (event: FormEvent) => void;
}

function Composer({ labels, features, draft, setDraft, inputRef, busy, online, submit }: ComposerProps) {
  return <form className="composer" onSubmit={submit}>
    <textarea ref={inputRef} data-testid="message-input" aria-label={labels.input_placeholder}
      placeholder={labels.input_placeholder} value={draft} maxLength={8000} rows={2}
      onChange={(event) => setDraft(event.target.value)}
      onKeyDown={(event) => {
        if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
          event.preventDefault();
          if (online && !busy && isSendable(draft)) submit(event);
        }
      }} />
    <div className="composer-tools">
      <button type="button" className="tool-button" disabled={!features.attachments}
        title={labels.unavailable}><Icon name="attach" size={19} />{labels.attach}</button>
      <button type="button" className="icon-button tool-button" disabled={!features.dictation}
        aria-label={labels.dictate} title={labels.unavailable}><Icon name="mic" size={19} /></button>
      <button type="button" className="icon-button tool-button" disabled={!features.live_voice}
        aria-label={labels.live_voice} title={labels.unavailable}><Icon name="voice" size={20} /></button>
      <button type="submit" className="send-button" data-testid="send-message" aria-label={labels.send}
        title={labels.send} disabled={!online || busy || !isSendable(draft)}><Icon name="send" size={20} /></button>
    </div>
  </form>;
}
