import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

// Explanatory text hidden behind a small "ⓘ More" toggle, so screens stay short.
export default function More({ children, label, inline = false }: { children: ReactNode; label?: string; inline?: boolean }) {
  const { t } = useTranslation();
  return (
    <details className={`more${inline ? " more-inline" : ""}`}>
      <summary>{label ?? t("common.more")}</summary>
      <div className="more-body small">{children}</div>
    </details>
  );
}
