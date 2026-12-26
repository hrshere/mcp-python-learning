import { useEffect, useRef, useState, type RefObject } from "react";
import { api, ApiError } from "./api";
import type { Locale, SourcePreview, SourceReference, UILabels } from "./contracts";
import { Icon } from "./Icon";

interface Props {
  source: SourceReference;
  locale: Locale;
  labels: UILabels;
  container: RefObject<HTMLDivElement | null>;
  close: () => void;
}

export function SourceViewer({ source, locale, labels, container, close }: Props) {
  const [preview, setPreview] = useState<SourcePreview | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "missing" | "error">("loading");
  const [retry, setRetry] = useState(0);
  const [width, setWidth] = useState(40);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    const controller = new AbortController();
    setState("loading");
    setPreview(null);
    api.source(source.source_id, locale, controller.signal).then((result) => {
      if (controller.signal.aborted) return;
      if (!result.pages.some((page) => page.page_number === source.page_number)) {
        setState("missing");
        return;
      }
      setPreview(result);
      setState("ready");
    }).catch((error: unknown) => {
      if (!controller.signal.aborted) setState(error instanceof ApiError && error.status === 404 ? "missing" : "error");
    });
    return () => controller.abort();
  }, [source.source_id, source.page_number, locale, retry]);

  useEffect(() => { heading.current?.focus(); }, [source]);

  function resize(percent: number) {
    const size = container.current?.getBoundingClientRect().width ?? 0;
    if (size <= 0) return;
    const min = Math.max(25, 280 / size * 100);
    const max = Math.min(65, 100 - 320 / size * 100);
    setWidth(Math.min(max, Math.max(min, percent)));
  }

  const page = preview?.pages.find((item) => item.page_number === source.page_number);
  return <>
    <div className="source-divider" role="separator" tabIndex={0} aria-label={labels.source_resize}
      aria-orientation="vertical" aria-valuemin={25} aria-valuemax={65} aria-valuenow={Math.round(width)}
      onKeyDown={(event) => {
        if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
          event.preventDefault();
          resize(width + (event.key === "ArrowLeft" ? 3 : -3));
        }
        if (event.key === "Home" || event.key === "End") {
          event.preventDefault();
          resize(event.key === "Home" ? 65 : 25);
        }
      }}
      onPointerDown={(event) => event.currentTarget.setPointerCapture(event.pointerId)}
      onPointerMove={(event) => {
        if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
        const rect = container.current?.getBoundingClientRect();
        if (rect) resize((rect.right - event.clientX) / rect.width * 100);
      }}
      onPointerUp={(event) => {
        if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId);
      }} />
    <section className="source-panel" style={{ "--source-width": `${width}%` } as React.CSSProperties}
      aria-label={labels.source_title}>
      <header className="source-header">
        <h2 ref={heading} tabIndex={-1}>{preview?.title ?? labels.source_title}</h2>
        <button className="icon-button" onClick={close} aria-label={labels.source_close} title={labels.source_close}>
          <Icon name="close" />
        </button>
      </header>
      <div className="source-scroll">
        {state === "loading" && <p role="status">{labels.source_loading}</p>}
        {state === "missing" && <p role="alert">{labels.source_missing}</p>}
        {state === "error" && <div role="alert"><p>{labels.source_error}</p>
          <button className="source-retry" onClick={() => setRetry((n) => n + 1)}>{labels.retry}</button>
        </div>}
        {state === "ready" && page && <article className="source-paper">
          <h3>{labels.source_page} {page.page_number}</h3>
          <p>{page.text}</p>
        </article>}
      </div>
    </section>
  </>;
}
