import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, setSessionToken } from "./api";
import type { ChatDetail, ChatSummary, DemoDoctor, Locale, Patient, Session, SourceReference, StartingPoint, Theme, UIConfig } from "./contracts";
import { Icon, type IconName } from "./Icon";
import { SourceViewer } from "./SourceViewer";
import { CaseReplyEditor } from "./CaseReplyEditor";
import { PatientRegistry } from "./PatientRegistry";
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
  const [session, setSession] = useState<Session | null>(null);
  const [config, setConfig] = useState<UIConfig | null>(null);
  const [configFailed, setConfigFailed] = useState(false);
  const [configRetry, setConfigRetry] = useState(0);
  const [sessionNotice, setSessionNotice] = useState<"expired" | "signout" | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    let retryTimer: ReturnType<typeof setTimeout> | undefined;
    setConfigFailed(false);
    api.config(locale, controller.signal).then((next) => {
      if (!controller.signal.aborted) setConfig(next);
    }).catch(() => {
      if (!controller.signal.aborted) {
        setConfigFailed(true);
        retryTimer = setTimeout(() => setConfigRetry((value) => value + 1), 3000);
      }
    });
    return () => { controller.abort(); clearTimeout(retryTimer); };
  }, [locale, configRetry]);
  useEffect(() => {
    if (config) document.title = config.labels.app_name;
  }, [config]);
  useEffect(() => {
    document.documentElement.dataset.theme = resolveTheme(theme, dark);
    document.documentElement.lang = locale;
    savePreference("clinical.theme", theme);
    savePreference("clinical.locale", locale);
  }, [theme, dark, locale]);
  useEffect(() => {
    const expire = () => {
      setSessionToken(null);
      setSession(null);
      setSessionNotice("expired");
    };
    window.addEventListener("clinical-session-expired", expire);
    return () => window.removeEventListener("clinical-session-expired", expire);
  }, []);
  async function signOut() {
    const revocation = api.signOut();
    setSessionToken(null);
    setSession(null);
    setSessionNotice(null);
    try { await revocation; } catch { setSessionNotice("signout"); }
  }
  if (!config) return <main className="signin-page" aria-busy="true">
    {configFailed ? <Icon name="close" size={24} /> : <progress aria-hidden="true" />}
  </main>;
  if (!session) return <SignIn labels={config.labels} notice={sessionNotice}
    {...{ locale, setLocale, theme, setTheme, config }} onSignIn={(next) => {
    setSessionToken(next.access_token);
    setSessionNotice(null);
    setSession({ doctor: next.doctor, workspace: next.workspace });
  }} />;
  return <Workspace initialConfig={config} {...{ locale, setLocale, theme, setTheme, session, signOut }} />;
}

function SignOutDialog({ labels, cancel, confirm }: {
  labels: UIConfig["labels"]; cancel: () => void; confirm: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const cancelButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    cancelButton.current?.focus();
    return () => { element?.close(); };
  }, []);
  return <dialog ref={dialog} className="signout-dialog" aria-labelledby="signout-title"
    aria-describedby="signout-message" onCancel={(event) => { event.preventDefault(); cancel(); }}>
    <h2 id="signout-title">{labels.signout_confirm_title}</h2>
    <p id="signout-message">{labels.signout_confirm_message}</p>
    <div className="dialog-actions">
      <button ref={cancelButton} type="button" onClick={cancel}>{labels.cancel}</button>
      <button type="button" className="new-chat" onClick={confirm}>{labels.signout_confirm_action}</button>
    </div>
  </dialog>;
}

function SignIn({ labels, notice, locale, setLocale, theme, setTheme, config, onSignIn }: {
  labels: UIConfig["labels"]; notice: "expired" | "signout" | null;
  locale: Locale; setLocale: (value: Locale) => void;
  theme: Theme; setTheme: (value: Theme) => void; config: UIConfig;
  onSignIn: (session: import("./contracts").DemoSession) => void;
}) {
  const [doctors, setDoctors] = useState<DemoDoctor[]>([]);
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [failed, setFailed] = useState(false);
  const [retry, setRetry] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { heading.current?.focus(); }, []);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setFailed(false);
    api.doctors(controller.signal).then((result) => {
      if (!controller.signal.aborted) setDoctors(result.items);
    }).catch(() => {
      if (!controller.signal.aborted) setFailed(true);
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [retry]);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!selected || submitting) return;
    setSubmitting(true);
    setFailed(false);
    try { onSignIn(await api.signIn(selected)); }
    catch { setFailed(true); }
    finally { setSubmitting(false); }
  }
  return <main className="signin-page">
    <form className="signin-card" onSubmit={submit}>
      <div className="welcome-mark"><Icon name="brand" size={32} /></div>
      <h1 ref={heading} tabIndex={-1}>{labels.demo_sign_in}</h1>
      <p className="signin-notice">{labels.demo_identity_notice}</p>
      {notice && <p role="alert">{notice === "expired" ? labels.session_expired : labels.sign_out_error}</p>}
      {loading ? <p role="status">{labels.loading}</p> : <>
        <label>{labels.choose_doctor}
          <select value={selected} onChange={(event) => setSelected(event.target.value)} required>
            <option value="">{labels.choose_doctor}</option>
            {doctors.map((doctor) => <option key={doctor.id} value={doctor.id}>{doctor.display_name}</option>)}
          </select>
        </label>
        {!doctors.length && !failed && <p role="status">{labels.no_patients}</p>}
      </>}
      {failed && <div role="alert"><p>{labels.sign_in_error}</p>
        <button type="button" onClick={() => setRetry((n) => n + 1)}>{labels.retry}</button>
      </div>}
      <button className="new-chat" type="submit" disabled={!selected || loading || submitting}>
        {submitting ? labels.loading : labels.demo_sign_in}
      </button>
      <div className="signin-settings">
        {config.features.theme_switcher && <label>{labels.appearance}
          <select value={theme} onChange={(event) => setTheme(validTheme(event.target.value))}>
            {config.themes.map((value) => <option key={value} value={value}>{labels[value]}</option>)}
          </select>
        </label>}
        {config.features.language_switcher && <label>{labels.language}
          <select data-testid="language-select" value={locale} onChange={(event) => setLocale(validLocale(event.target.value))}>
            {config.locales.map((value) => <option key={value.code} value={value.code}>{value.label}</option>)}
          </select>
        </label>}
      </div>
    </form>
  </main>;
}

function Workspace({ locale, setLocale, theme, setTheme, session, signOut, initialConfig }: {
  locale: Locale; setLocale: (value: Locale) => void;
  theme: Theme; setTheme: (value: Theme) => void;
  session: Session; signOut: () => Promise<void>; initialConfig: UIConfig;
}) {
  const [config, setConfig] = useState(initialConfig);
  const [online, setOnline] = useState(false);
  const [retry, setRetry] = useState(0);
  const [chats, setChats] = useState<ChatSummary[]>([]);
  const [chat, setChat] = useState<ChatDetail | null>(null);
  const [draft, setDraft] = useState("");
  const [drawer, setDrawer] = useState(false);
  const [registry, setRegistry] = useState(false);
  const [registryPatient, setRegistryPatient] = useState<Patient | null>(null);
  const [patientMenu, setPatientMenu] = useState<string | null>(null);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [patient, setPatient] = useState<Patient | null>(null);
  const [patientChats, setPatientChats] = useState<ChatSummary[]>([]);
  const [expandedPatients, setExpandedPatients] = useState<Record<string, ChatSummary[] | null>>({});
  const expansionRequests = useRef<Record<string, number>>({});
  const [patientCompose, setPatientCompose] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [atBottom, setAtBottom] = useState(true);
  const [notice, setNotice] = useState(false);
  const [source, setSource] = useState<SourceReference | null>(null);
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const signOutTrigger = useRef<HTMLButtonElement>(null);
  const splitRef = useRef<HTMLDivElement>(null);
  const sourceTrigger = useRef<HTMLButtonElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const historyRef = useRef<HTMLDivElement>(null);
  const followLatest = useRef(true);
  const operation = useRef(0);
  const patientMenuRef = useRef<HTMLDivElement>(null);
  const patientMenuTrigger = useRef<HTMLButtonElement>(null);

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
        setOnline(false);
        setError(true);
      });
    return () => controller.abort();
  }, [locale, retry]);


  useEffect(() => {
    if (followLatest.current && historyRef.current) {
      historyRef.current.scrollTop = historyRef.current.scrollHeight;
    }
  }, [chat, busy]);

  useEffect(() => {
    if (!online || !config.features.patient_registry) return;
    const controller = new AbortController();
    api.patients("", controller.signal).then((result) => {
      if (!controller.signal.aborted) setPatients(result.items);
    }).catch(() => { if (!controller.signal.aborted) setPatients([]); });
    return () => controller.abort();
  }, [online, registry, config.features.patient_registry]);

  useEffect(() => {
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setDrawer(false);
    };
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, []);

  useEffect(() => {
    if (!patientMenu) return;
    const focusFrame = requestAnimationFrame(() => patientMenuRef.current?.querySelector<HTMLButtonElement>("[role=menuitem]")?.focus());
    const outside = (event: PointerEvent) => {
      if (!patientMenuRef.current?.contains(event.target as Node)) setPatientMenu(null);
    };
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setPatientMenu(null);
        patientMenuTrigger.current?.focus();
      }
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      cancelAnimationFrame(focusFrame);
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, [patientMenu]);

  function newChat() {
    setRegistry(false);
    setPatient(null);
    setPatientChats([]);
    setPatientCompose(false);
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

  async function selectPatient(selected: Patient, compose = false) {
    setPatientMenu(null);
    const token = ++operation.current;
    setBusy(true);
    setError(false);
    try {
      const [record, list] = await Promise.all([api.patient(selected.id), api.patientChats(selected.id)]);
      if (token !== operation.current) return;
      setPatient(record);
      setPatientChats(list.items);
      setExpandedPatients((old) => ({ ...old, [selected.id]: list.items }));
      setPatientCompose(compose);
      setChat(null);
      setDraft("");
      setSource(null);
      setRegistry(false);
      setDrawer(false);
      if (compose) requestAnimationFrame(() => inputRef.current?.focus());
    } catch { if (token === operation.current) setError(true); }
    finally { if (token === operation.current) setBusy(false); }
  }

  async function togglePatient(id: string) {
    const request = (expansionRequests.current[id] || 0) + 1;
    expansionRequests.current[id] = request;
    if (Object.prototype.hasOwnProperty.call(expandedPatients, id)) {
      setExpandedPatients((old) => { const next = { ...old }; delete next[id]; return next; });
      return;
    }
    setExpandedPatients((old) => ({ ...old, [id]: null }));
    try {
      const list = await api.patientChats(id);
      if (expansionRequests.current[id] !== request) return;
      setExpandedPatients((old) => ({ ...old, [id]: list.items }));
    } catch {
      if (expansionRequests.current[id] === request) {
        setExpandedPatients((old) => { const next = { ...old }; delete next[id]; return next; });
        setError(true);
      }
    }
  }

  function newPatientChat() {
    if (!patient) return;
    operation.current++;
    setRegistry(false);
    setPatientCompose(true);
    setChat(null);
    setDraft("");
    setSource(null);
    setError(false);
    setNotice(false);
    setBusy(false);
    setDrawer(false);
    requestAnimationFrame(() => inputRef.current?.focus());
  }

  async function openChat(id: string) {
    setRegistry(false);
    const token = ++operation.current;
    setDrawer(false);
    setSource(null);
    setBusy(true);
    setError(false);
    setNotice(false);
    try {
      const next = await api.chat(id);
      const list = next.patient_id ? await api.patientChats(next.patient_id) : null;
      if (token !== operation.current) return;
      followLatest.current = true;
      setAtBottom(true);
      setChat(next);
      setPatient(next.patient || null);
      setPatientChats(list?.items || []);
      if (next.patient_id && list) setExpandedPatients((old) => ({ ...old, [next.patient_id!]: list.items }));
      setPatientCompose(false);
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
      const next = chat ? await api.send(chat.id, value, locale) : patientCompose && patient
        ? await api.create(value, locale, patient.id) : await api.create(value, locale);
      if (token !== operation.current) return;
      followLatest.current = true;
      setAtBottom(true);
      setChat(next);
      setPatientCompose(false);
      setDraft("");
      if (next.patient_id) {
        setPatientChats((old) => [next, ...old.filter((item) => item.id !== next.id)]);
        setExpandedPatients((old) => ({ ...old, [next.patient_id!]: [next, ...(old[next.patient_id!] || []).filter((item) => item.id !== next.id)] }));
      }
      else setChats((old) => [next, ...old.filter((item) => item.id !== next.id)]);
    } catch {
      if (token === operation.current) {
        setError(true);
        setDraft(value);
      }
    } finally {
      if (token === operation.current) setBusy(false);
    }
  }

  async function reviseCaseReply(answerId: string, customAnswer?: string) {
    if (!chat || busy || !online) return;
    const token = ++operation.current;
    setBusy(true);
    setError(false);
    try {
      const next = await api.reviseCaseReply(chat.id, answerId, customAnswer, locale);
      if (token !== operation.current) return;
      setChat(next);
      if (next.patient_id) {
        setPatientChats((old) => [next, ...old.filter((item) => item.id !== next.id)]);
        setExpandedPatients((old) => ({ ...old, [next.patient_id!]: [next, ...(old[next.patient_id!] || []).filter((item) => item.id !== next.id)] }));
      }
      else setChats((old) => [next, ...old.filter((item) => item.id !== next.id)]);
    } catch {
      if (token === operation.current) setError(true);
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
            {features.patient_registry ? <button className={`nav-item ${registry ? "selected" : ""}`}
              onClick={() => { setRegistryPatient(null); setRegistry(true); setDrawer(false); setPatientMenu(null); }}>
              <Icon name="list" size={18} /><span>{labels.patients}</span>
            </button> : <><h2>{labels.patients}</h2><p className="nav-empty">{labels.no_patients}</p></>}
            {features.patient_registry && patients.map((item) => <div className="patient-nav-group" key={item.id}>
              <div className={`patient-nav-row ${patient?.id === item.id && !registry ? "selected" : ""}`}>
                <button className="patient-nav-name" disabled={busy || !online} onClick={() => void togglePatient(item.id)}
                  aria-expanded={Object.prototype.hasOwnProperty.call(expandedPatients, item.id)}>
                  <Icon name="list" size={16} /><span>{item.display_name}</span>
                </button>
                <div className="patient-row-menu" ref={patientMenu === item.id ? patientMenuRef : undefined}>
                  <button className="patient-row-action" disabled={busy} aria-haspopup="menu"
                    aria-expanded={patientMenu === item.id} aria-label={`${labels.menu} · ${item.display_name}`}
                    ref={patientMenu === item.id ? patientMenuTrigger : undefined}
                    onClick={() => setPatientMenu(patientMenu === item.id ? null : item.id)}><Icon name="more" size={18} /></button>
                  {patientMenu === item.id && <div className="patient-menu-popover" role="menu" aria-label={labels.patient_context}
                    onKeyDown={(event) => {
                      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                        event.preventDefault();
                        const buttons = [...event.currentTarget.querySelectorAll<HTMLButtonElement>("button")];
                        const index = buttons.indexOf(document.activeElement as HTMLButtonElement);
                        buttons[(index + (event.key === "ArrowDown" ? 1 : -1) + buttons.length) % buttons.length]?.focus();
                      }
                    }}>
                    <button role="menuitem" onClick={() => void selectPatient(item)}>{labels.patient_open}</button>
                    <button role="menuitem" onClick={() => {
                      setRegistryPatient(item); setRegistry(true); setDrawer(false); setPatientMenu(null);
                    }}>{labels.patient_details}</button>
                  </div>}
                </div>
                <button className="patient-row-action" disabled={busy || !online}
                  aria-label={`${labels.patient_new_chat} · ${item.display_name}`} title={labels.patient_new_chat}
                  onClick={() => void selectPatient(item, true)}><Icon name="compose" size={18} /></button>
              </div>
              {Object.prototype.hasOwnProperty.call(expandedPatients, item.id) && <div className="patient-nav-chats">
                {expandedPatients[item.id] === null && <p className="nav-empty" role="status">{labels.loading}</p>}
                {expandedPatients[item.id]?.map((entry) => <button key={entry.id} disabled={busy}
                  className={`nav-item ${chat?.id === entry.id ? "selected" : ""}`}
                  onClick={() => void openChat(entry.id)}><Icon name="chat" size={16} /><span>{entry.title}</span></button>)}
              </div>}
            </div>)}
          </section>
        </div>
        <div className="account">
          <span className="avatar"><Icon name="brand" size={18} /></span>
          <span>{session.doctor.display_name}<small>{session.workspace.name}</small></span>
        </div>
        <button ref={signOutTrigger} className="signout-button" onClick={() => setConfirmSignOut(true)}>{labels.demo_sign_out}</button>
        {confirmSignOut && <SignOutDialog labels={labels} cancel={() => {
          setConfirmSignOut(false);
          requestAnimationFrame(() => signOutTrigger.current?.focus());
        }} confirm={() => {
          setConfirmSignOut(false);
          void signOut();
        }} />}
      </aside>

      <main className="workspace">
        <header className="workspace-header">
          <button className="icon-button mobile-menu" data-testid="mobile-menu" aria-label={labels.menu}
            aria-expanded={drawer} onClick={() => setDrawer(true)}><Icon name="menu" /></button>
          <div className="breadcrumbs">
            <span className="breadcrumb-root">{labels.workspace}</span>
            <span className="breadcrumb-separator"><Icon name="chevron" size={15} /></span>
            <span className="breadcrumb-current">{registry ? labels.patients : patient ? patient.display_name : chat ? labels.draft_for_review : labels.new_chat}</span>
          </div>
          <div className="header-actions">
            <span className="context-badge"><span />{registry ? labels.patients : patient ? labels.patient_linked : labels.general_chat}</span>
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
          {registry ? <PatientRegistry key={registryPatient?.id || "list"} initialPatient={registryPatient}
            labels={labels} online={online} limits={config.patient_constraints}
            onSelect={(selected) => void selectPatient(selected)} onReturn={() => setRegistry(false)}
            returnLabel={chat?.title || patient?.display_name || labels.new_chat} />
            : patient && !chat && !patientCompose ? <section className="patient-registry">
              <h1>{patient.display_name}</h1>
              <p>{labels.patient_number} · {patient.local_patient_number}</p>
              <button className="new-chat" disabled={!online || busy} onClick={newPatientChat}>
                <Icon name="plus" size={18} />{labels.patient_new_chat}
              </button>
              <h2>{labels.patient_chats}</h2>
              {patientChats.length ? <div className="patient-list">{patientChats.map((entry) =>
                <button key={entry.id} disabled={busy} onClick={() => void openChat(entry.id)}>{entry.title}</button>)}</div>
                : <p>{labels.patient_no_chats}</p>}
            </section> : !chat ? <div className="welcome" data-draft={Boolean(draft)}>
            <div className="welcome-content">
              {patientCompose && patient && <p className="patient-context">{labels.patient_context} · {patient.display_name}</p>}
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
                {patient && <p className="patient-context">{labels.patient_context} · {patient.display_name}</p>}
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
                      {message.suggested_questions?.map((question) =>
                        <button key={question} disabled={busy} onClick={() => void send(question)}>
                          <span>{question}</span><Icon name="send" size={16} />
                        </button>)}
                    </div>}
                  {message.role === "assistant" && index === chat.messages.length - 1 && message.case_reply &&
                    <CaseReplyEditor key={`${message.id}-${message.case_reply.selected_id}`}
                      reply={message.case_reply} labels={labels} busy={busy}
                      apply={(answerId, custom) => void reviseCaseReply(answerId, custom)} />}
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
