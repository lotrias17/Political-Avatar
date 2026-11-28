import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Icon } from "./Icon";

// Appearance settings, applied as CSS variables / data attributes on <html>
// and remembered in localStorage.
export interface Ui {
  scale: number;        // root font size multiplier
  hue: number;          // accent colour hue
  sat: number;          // accent colour saturation, %
  intensity: number;    // colour saturation multiplier (accent and charts)
  contrast: "normal" | "high";
  bg: string;           // background colour (hex)
  tint: number;         // how strongly the background colour shows, 0..1
  font: string;         // key of FONTS
  density: "comfortable" | "compact";
}

export const FONTS: Record<string, string> = {
  atkinson: '"Atkinson Hyperlegible", system-ui, sans-serif',
  inter: '"Inter", system-ui, sans-serif',
  nunito: '"Nunito", system-ui, sans-serif',
  lexend: '"Lexend", system-ui, sans-serif',
  serif: '"Source Serif 4", Georgia, serif',
  system: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
};
const FONT_NAMES: Record<string, string> = {
  atkinson: "Atkinson Hyperlegible", inter: "Inter", nunito: "Nunito", lexend: "Lexend", serif: "Source Serif", system: "System",
};

export const DEFAULT_UI: Ui = {
  scale: 1, hue: 201, sat: 94, intensity: 1, contrast: "normal", bg: "#4f8fd8", tint: 0.45, font: "atkinson", density: "comfortable",
};
const KEY = "political-avatar.ui";
const SCALES = [0.9, 1, 1.12, 1.25];
// [name, hue, saturation]
const HUES: [string, number, number][] = [
  ["sky", 201, 94], ["teal", 174, 80], ["violet", 262, 70], ["rose", 340, 75], ["amber", 32, 90], ["green", 142, 65],
  ["brown", 28, 42], ["indigo", 234, 58],
];
// Quick background choices; any colour can be picked too.
const BACKGROUNDS = ["#4f8fd8", "#3fb58f", "#8b6fd6", "#e07a9a", "#e8a15a", "#b89b72", "#7c8796"];

// ---- colour helpers ----
const hex = (c: string) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const toHex = (rgb: number[]) => "#" + rgb.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, "0")).join("");
// share of `a` mixed into `b`
const mix = (a: string, b: string, share: number) => toHex(hex(a).map((v, i) => v * share + hex(b)[i] * (1 - share)));
function hueSat(c: string): [number, number] {
  const [r, g, b] = hex(c).map((v) => v / 255);
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min, l = (max + min) / 2;
  if (!d) return [215, 20];
  const s = d / (1 - Math.abs(2 * l - 1));
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [Math.round((h * 60 + 360) % 360), Math.round(Math.min(95, Math.max(35, s * 100)))];
}

function isDark() {
  const theme = document.documentElement.dataset.theme;
  return theme === "dark" || (theme !== "light" && window.matchMedia("(prefers-color-scheme: dark)").matches);
}

// Page colours from the chosen background colour: it tints the page strongly
// and the cards lightly, in light or dark mode; high contrast darkens the page
// behind brighter cards.
function palette(ui: Ui, dark: boolean): Record<string, string> {
  const c = ui.bg, k = ui.tint, high = ui.contrast === "high";
  if (dark) {
    return {
      "--color-bg": mix(c, high ? "#000000" : "#0b0e14", k * (high ? 0.12 : 0.28)),
      "--color-bg-2": mix(c, high ? "#000000" : "#0b0e14", k * (high ? 0.2 : 0.45)),
      "--color-card": mix(c, high ? "#11151c" : "#151a23", k * 0.14),
      "--color-muted": mix(c, "#222935", k * 0.2),
      "--color-border": mix(c, high ? "#6b7585" : "#2d3542", k * 0.25),
      "--color-fg": "#e8eaee", "--color-muted-fg": high ? "#e8eaee" : "#a3abb8",
    };
  }
  return {
    "--color-bg": mix(c, high ? "#9aa3af" : "#eef0f3", k * (high ? 0.45 : 0.42)),
    "--color-bg-2": mix(c, high ? "#8d97a4" : "#e6e9ee", k * (high ? 0.55 : 0.6)),
    "--color-card": mix(c, high ? "#ffffff" : "#f9fafb", k * (high ? 0.05 : 0.1)),
    "--color-muted": mix(c, "#e4e7ec", k * 0.25),
    "--color-border": mix(c, high ? "#7d8796" : "#d2d7de", k * 0.3),
    "--color-fg": mix(c, "#1a2230", 0.08), "--color-muted-fg": high ? "#1a2230" : mix(c, "#4b5566", 0.1),
  };
}

export function loadUi(): Ui {
  try {
    return { ...DEFAULT_UI, ...JSON.parse(localStorage.getItem(KEY) ?? "{}") };
  } catch {
    return DEFAULT_UI;
  }
}

export function applyUi(ui: Ui) {
  const root = document.documentElement;
  root.style.setProperty("--ui-scale", String(ui.scale));
  root.style.setProperty("--accent-h", String(ui.hue));
  root.style.setProperty("--accent-s", `${ui.sat}%`);
  root.style.setProperty("--intensity", String(ui.intensity));
  root.style.setProperty("--font", FONTS[ui.font] ?? FONTS.atkinson);
  for (const [name, value] of Object.entries(palette(ui, isDark()))) root.style.setProperty(name, value);
  root.dataset.contrast = ui.contrast;
  root.dataset.density = ui.density;
  try { localStorage.setItem(KEY, JSON.stringify(ui)); } catch { /* storage unavailable */ }
}

export default function UiSettings({ ui, onChange }: { ui: Ui; onChange: (ui: Ui) => void }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const set = (change: Partial<Ui>) => onChange({ ...ui, ...change });
  // A new background colour also sets the accent to its hue (still changeable).
  const setBg = (bg: string) => { const [hue, sat] = hueSat(bg); set({ bg, hue, sat }); };

  // Close when clicking outside or pressing Escape.
  useEffect(() => {
    if (!open) return;
    const click = (e: MouseEvent) => { if (!panel.current?.contains(e.target as Node)) setOpen(false); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", click);
    document.addEventListener("keydown", key);
    return () => { document.removeEventListener("mousedown", click); document.removeEventListener("keydown", key); };
  }, [open]);

  return (
    <div className="ui-settings" ref={panel}>
      <button className="icon-btn" aria-expanded={open} aria-label={t("ui.title")} title={t("ui.title")} onClick={() => setOpen(!open)}>
        <Icon name="settings" />
      </button>
      {open && (
        <div className="ui-panel card" role="dialog" aria-label={t("ui.title")}>
          <h3>{t("ui.title")}</h3>
          <div className="ui-row">
            <span>{t("ui.background")}</span>
            <div className="swatches">
              {BACKGROUNDS.map((c) => (
                <button key={c} className="swatch" aria-pressed={ui.bg === c} aria-label={c} title={c}
                  style={{ background: c }} onClick={() => setBg(c)} />
              ))}
              <label className="swatch swatch-picker" title={t("ui.customColour")}>
                <input type="color" value={ui.bg} onChange={(e) => setBg(e.target.value)} aria-label={t("ui.customColour")} />
              </label>
            </div>
          </div>
          <label className="ui-row">
            <span>{t("ui.tint")} <span className="muted">{Math.round(ui.tint * 100)}%</span></span>
            <input type="range" min={0} max={100} step={5} value={Math.round(ui.tint * 100)}
              onChange={(e) => set({ tint: +e.target.value / 100 })} />
          </label>
          <div className="ui-row">
            <span>{t("ui.accent")}</span>
            <div className="swatches">
              {HUES.map(([name, hue, sat]) => (
                <button key={name} className="swatch" aria-pressed={ui.hue === hue && ui.sat === sat} aria-label={t(`ui.hues.${name}`)}
                  title={t(`ui.hues.${name}`)} style={{ background: `hsl(${hue} ${sat}% 38%)` }} onClick={() => set({ hue, sat })} />
              ))}
            </div>
          </div>
          <label className="ui-row">
            <span>{t("ui.intensity")} <span className="muted">{Math.round(ui.intensity * 100)}%</span></span>
            <input type="range" min={40} max={150} step={10} value={Math.round(ui.intensity * 100)}
              onChange={(e) => set({ intensity: +e.target.value / 100 })} />
          </label>
          <label className="ui-row">
            <span>{t("ui.font")}</span>
            <select className="lang-select" value={ui.font} onChange={(e) => set({ font: e.target.value })}>
              {Object.keys(FONTS).map((f) => <option key={f} value={f} style={{ fontFamily: FONTS[f] }}>{FONT_NAMES[f]}</option>)}
            </select>
          </label>
          <div className="ui-row">
            <span>{t("ui.size")}</span>
            <div className="segmented">
              {SCALES.map((s, i) => (
                <button key={s} aria-pressed={ui.scale === s} onClick={() => set({ scale: s })}>{["S", "M", "L", "XL"][i]}</button>
              ))}
            </div>
          </div>
          <div className="ui-row ui-row-pair">
            <div>
              <span>{t("ui.contrast")}</span>
              <div className="segmented">
                {(["normal", "high"] as const).map((c) => (
                  <button key={c} aria-pressed={ui.contrast === c} onClick={() => set({ contrast: c })}>{t(`ui.contrasts.${c}`)}</button>
                ))}
              </div>
            </div>
            <div>
              <span>{t("ui.density")}</span>
              <div className="segmented">
                {(["comfortable", "compact"] as const).map((d) => (
                  <button key={d} aria-pressed={ui.density === d} onClick={() => set({ density: d })}>{t(`ui.densities.${d}`)}</button>
                ))}
              </div>
            </div>
          </div>
          <button className="btn btn-small" onClick={() => onChange(DEFAULT_UI)}>{t("ui.reset")}</button>
        </div>
      )}
    </div>
  );
}
