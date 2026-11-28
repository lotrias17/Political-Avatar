import { useEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

// Side-by-side panels that wrap around, like a character-selection screen:
// one panel in front, its neighbours peeking in faded at the edges, and the
// last panel's neighbour is the first. Move with the arrows, the tabs, the
// ←/→ keys, a swipe, or by clicking a faded neighbour. Panels are placed with
// transforms; pop-ups inside them render at page level (portals) so they
// still cover the screen.
export default function Carousel({ labels, children, storageKey }: { labels: string[]; children: ReactNode[]; storageKey?: string }) {
  const { t } = useTranslation();
  const n = children.length;
  const [active, setActive] = useState(() => {
    try { return Math.min(n - 1, Number(sessionStorage.getItem(storageKey ?? "") ?? 0) || 0); } catch { return 0; }
  });
  const go = (i: number) => {
    const next = ((i % n) + n) % n;
    setActive(next);
    try { if (storageKey) sessionStorage.setItem(storageKey, String(next)); } catch { /* storage unavailable */ }
  };

  // Each panel's offset from the front one, the short way round. A panel exactly
  // opposite keeps the side it was on, so it never sweeps across the screen.
  const previous = useRef<number[]>([]);
  const offsets = children.map((_, i) => {
    let d = ((i - active) % n + n) % n;
    if (d > n / 2) d -= n;
    if (d === n / 2 && (previous.current[i] ?? 0) < 0) d = -d;
    return d;
  });
  const animate = offsets.map((d, i) => Math.abs(d) <= 1 || Math.abs(previous.current[i] ?? 0) <= 1);
  useEffect(() => { previous.current = offsets; });

  // The stage is as tall as the panel in front.
  const slides = useRef<(HTMLDivElement | null)[]>([]);
  const [height, setHeight] = useState<number>();
  useEffect(() => {
    const el = slides.current[active];
    if (!el) return;
    const observer = new ResizeObserver(() => setHeight(el.offsetHeight));
    observer.observe(el);
    return () => observer.disconnect();
  }, [active]);

  // Swipe: a horizontal drag of 50px or more moves one panel.
  const start = useRef<{ x: number; y: number } | null>(null);

  return (
    <div className="carousel">
      <div className="carousel-nav">
        <button className="icon-btn" onClick={() => go(active - 1)} aria-label={t("carousel.previous")} title={t("carousel.previous")}>‹</button>
        <div className="carousel-tabs" role="tablist">
          {labels.map((label, i) => (
            <button key={label} role="tab" aria-selected={i === active} className="tab" onClick={() => go(i)}>{label}</button>
          ))}
        </div>
        <button className="icon-btn" onClick={() => go(active + 1)} aria-label={t("carousel.next")} title={t("carousel.next")}>›</button>
      </div>
      <div className="carousel-stage" tabIndex={-1} style={{ height }}
        onKeyDown={(e) => {
          if ((e.target as HTMLElement).closest("input, select, textarea")) return;
          if (e.key === "ArrowRight") { e.preventDefault(); go(active + 1); }
          if (e.key === "ArrowLeft") { e.preventDefault(); go(active - 1); }
        }}
        onPointerDown={(e) => { if (e.pointerType !== "mouse") start.current = { x: e.clientX, y: e.clientY }; }}
        onPointerUp={(e) => {
          const s = start.current;
          start.current = null;
          if (!s) return;
          const dx = e.clientX - s.x, dy = e.clientY - s.y;
          if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(active + (dx < 0 ? 1 : -1));
        }}>
        {children.map((child, i) => {
          const d = offsets[i];
          return (
            <div key={i} ref={(el) => { slides.current[i] = el; }}
              className={`carousel-slide${d === 0 ? " active" : ""}`} aria-hidden={d !== 0 || undefined}
              style={{
                transform: `translateX(calc(${d} * (100% + var(--carousel-gap))))`,
                opacity: d === 0 ? 1 : Math.abs(d) === 1 ? 0.35 : 0,
                visibility: Math.abs(d) > 1 ? "hidden" : undefined,
                transition: animate[i] ? undefined : "none",
              }}
              onClickCapture={(e) => { if (d !== 0) { e.preventDefault(); e.stopPropagation(); go(i); } }}>
              {child}
            </div>
          );
        })}
      </div>
    </div>
  );
}
