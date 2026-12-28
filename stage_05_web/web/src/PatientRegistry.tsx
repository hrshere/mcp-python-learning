import { useEffect, useState, type FormEvent } from "react";
import { api, ApiError } from "./api";
import type { Patient, UILabels } from "./contracts";

export function PatientRegistry({ labels, online, onReturn, returnLabel, limits, onSelect, initialPatient }: {
  labels: UILabels; online: boolean; onReturn: () => void; returnLabel: string;
  initialPatient?: Patient | null;
  onSelect: (patient: Patient) => void;
  limits: { display_name_max_length: number; local_patient_number_max_length: number };
}) {
  const [view, setView] = useState<"list" | "register" | "detail">(initialPatient ? "detail" : "list");
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<Patient[]>([]);
  const [patient, setPatient] = useState<Patient | null>(initialPatient || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<"duplicate" | "general" | null>(null);
  const [name, setName] = useState("");
  const [number, setNumber] = useState("");
  const [dob, setDob] = useState("");
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    if (view !== "list" || !online) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    const timer = setTimeout(() => {
      api.patients(query, controller.signal).then((result) => {
        if (!controller.signal.aborted) setItems(result.items);
      }).catch(() => {
        if (!controller.signal.aborted) { setItems([]); setError("general"); }
      }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    }, 200);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [query, view, online, revision]);

  useEffect(() => {
    if (view !== "detail" || !patient?.id || !online) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    api.patient(patient.id, controller.signal).then((result) => {
      if (!controller.signal.aborted) setPatient(result);
    }).catch(() => { if (!controller.signal.aborted) setError("general"); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
    // The ID selects the record. Updating its details does not require another request.
  }, [view, patient?.id, online, revision]);

  function open(next: Patient) { setPatient(next); setError(null); setView("detail"); }
  function back() { setError(null); setLoading(false); setView("list"); }
  async function register(event: FormEvent) {
    event.preventDefault();
    if (!online || loading || !name.trim() || !number.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const created = await api.registerPatient({ display_name: name.trim(), local_patient_number: number.trim(), date_of_birth: dob || null });
      setName(""); setNumber(""); setDob("");
      setQuery(""); setRevision((value) => value + 1);
      open(created);
    } catch (err) { setError(err instanceof ApiError && err.status === 409 ? "duplicate" : "general"); }
    finally { setLoading(false); }
  }
  return <section className="patient-registry">
    <button className="patient-back" disabled={view === "register" && loading} onClick={onReturn}>{returnLabel}</button>
    <h1>{labels.patient_registry_title}</h1>
    {view === "list" ? <>
      <div className="patient-toolbar">
        <label>{labels.patient_search}<input type="search" value={query} onChange={(e) => setQuery(e.target.value)} /></label>
        <button className="new-chat" disabled={!online} onClick={() => { setError(null); setLoading(false); setView("register"); }}>{labels.patient_register}</button>
      </div>
      {loading ? <p role="status">{labels.patient_loading}</p> : !error && !items.length ? <p>{query.trim() ? labels.patient_search_empty : labels.patient_empty}</p> :
        <div className="patient-list">{items.map((item) => <button key={item.id} onClick={() => open(item)}>
          <span>{item.display_name}</span><small>{item.local_patient_number}</small>
        </button>)}</div>}
    </> : <>
      <button className="patient-back" disabled={view === "register" && loading} onClick={back}>{view === "register" ? labels.cancel : labels.patient_back}</button>
      {view === "register" ? <form className="patient-form" onSubmit={register}>
        <h2>{labels.patient_register}</h2>
        <label>{labels.patient_name}<input value={name} onChange={(e) => setName(e.target.value)} required maxLength={limits.display_name_max_length} /></label>
        <label>{labels.patient_number}<input value={number} onChange={(e) => { setNumber(e.target.value); if (error === "duplicate") setError(null); }}
          aria-invalid={error === "duplicate"} aria-describedby={error === "duplicate" ? "patient-number-error" : undefined} required maxLength={limits.local_patient_number_max_length} /></label>
        {error === "duplicate" && <p id="patient-number-error" role="alert">{labels.patient_duplicate}</p>}
        <label>{labels.patient_dob}<input type="date" value={dob} onChange={(e) => setDob(e.target.value)} /></label>
        <button className="new-chat" type="submit" disabled={!online || loading}>{labels.patient_save}</button>
      </form> : patient && <div className="patient-details">
        <h2>{labels.patient_details}</h2>
        {loading ? <p role="status">{labels.patient_loading}</p> : error ? null : <dl>
          <dt>{labels.patient_name}</dt><dd>{patient.display_name}</dd>
          <dt>{labels.patient_number}</dt><dd>{patient.local_patient_number}</dd>
          {patient.date_of_birth && <><dt>{labels.patient_dob}</dt><dd>{patient.date_of_birth}</dd></>}
        </dl>}
        {!loading && !error && <button className="new-chat" onClick={() => onSelect(patient)}>{labels.patient_open}</button>}
      </div>}
    </>}
    {error === "general" && <div role="alert"><p>{labels.patient_error}</p>
      {view !== "register" && <button className="patient-back" disabled={!online} onClick={() => setRevision((value) => value + 1)}>{labels.retry}</button>}
    </div>}
  </section>;
}
