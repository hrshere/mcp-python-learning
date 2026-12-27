import { useState, type FormEvent } from "react";
import type { ChatMessage, UILabels } from "./contracts";

type Reply = NonNullable<ChatMessage["case_reply"]>;

export function CaseReplyEditor({ reply, labels, busy, apply }: {
  reply: Reply;
  labels: UILabels;
  busy: boolean;
  apply: (answerId: string, customAnswer?: string) => void;
}) {
  const [selected, setSelected] = useState(reply.selected_id);
  const [custom, setCustom] = useState("");
  function submit(event: FormEvent) {
    event.preventDefault();
    if (busy || !selected || (selected === "custom" && !custom.trim())) return;
    apply(selected, selected === "custom" ? custom.trim() : undefined);
  }
  return <details className="case-reply-editor">
    <summary>{labels.case_change_answer}</summary>
    <form onSubmit={submit}>
      <label>{labels.case_answer_label}
        <select value={selected} onChange={(event) => setSelected(event.target.value)} disabled={busy}>
          {reply.options.map((option) => <option key={option.id} value={option.id}>{option.label}</option>)}
        </select>
      </label>
      {selected === "custom" && <label>{labels.case_custom_answer}
        <textarea value={custom} onChange={(event) => setCustom(event.target.value)} maxLength={2000} required disabled={busy} />
      </label>}
      <button type="submit" disabled={busy || (selected === "custom" && !custom.trim()) ||
        (selected === reply.selected_id && selected !== "custom")}>{labels.case_apply_answer}</button>
    </form>
  </details>;
}
