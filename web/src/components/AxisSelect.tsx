import { useTranslation } from "react-i18next";
import type { Meta } from "../api";

// A dropdown of the 5 main axes first, then every slider grouped under its axis.
export default function AxisSelect({ meta, value, onChange, label }: {
  meta: Meta; value: string; onChange: (key: string) => void; label: string;
}) {
  const { t } = useTranslation();
  return (
    <label className="small">{label}{" "}
      <select className="lang-select" value={value} onChange={(e) => onChange(e.target.value)}>
        <optgroup label={t("compare.mainAxes")}>
          {meta.axes.map((a) => <option key={a.key} value={a.key}>{a.name}</option>)}
        </optgroup>
        {meta.axes.map((a) => (
          <optgroup key={a.key} label={a.name}>
            {a.subAxes.map((s) => <option key={s.key} value={s.key}>{s.name}</option>)}
          </optgroup>
        ))}
      </select>
    </label>
  );
}

// Pole names and colours of an axis or slider.
export function dimension(meta: Meta, key: string) {
  for (const a of meta.axes) {
    if (a.key === key) return { key, name: a.name, negative: a.negative, positive: a.positive, axis: a.key };
    const s = a.subAxes.find((x) => x.key === key);
    if (s) return { key, name: s.name, negative: s.negative, positive: s.positive, axis: a.key };
  }
  throw new Error(`unknown axis ${key}`);
}
