import { useEffect, useState, type MouseEvent, type ReactNode } from "react";

// A click on a collapsed card expands it, unless it hit a control (button,
// link, field, clickable chart mark) or ended a text selection.
export function clickExpands(e: MouseEvent) {
  const target = e.target as Element;
  if (target.closest("button, a, input, select, textarea, label, summary, [role=button], [tabindex]:not([tabindex=\"-1\"])")) return false;
  return !window.getSelection()?.toString();
}
import { useTranslation } from "react-i18next";

// Lets a card open almost full screen: `button` goes in the card's header and
// `wrap(card)` renders it in place or, when expanded, in an overlay (Esc closes).
export function useExpandable() {
  const { t } = useTranslation();
  const [expanded, setExpanded] = useState(false);
  useEffect(() => {
    if (!expanded) return;
    const close = (e: KeyboardEvent) => e.key === "Escape" && setExpanded(false);
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [expanded]);
  const button = (
    <button className="btn btn-small" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>
      {expanded ? t("compare.collapse") : t("compare.expand")}
    </button>
  );
  const wrap = (card: ReactNode) => expanded
    ? <div className="modal-backdrop" onClick={() => setExpanded(false)}>
        <div className="expanded-shell" onClick={(e) => e.stopPropagation()}>{card}</div>
      </div>
    : card;
  return { expanded, button, wrap };
}
