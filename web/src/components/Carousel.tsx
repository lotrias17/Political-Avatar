import { useEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

// Side-scrolling panels, like a character-selection screen: one panel in
// front, its neighbours peeking in faded at the edges. Swipe or scroll
// sideways, use the arrows or the tabs, or click a faded neighbour to bring
// it forward. Faded panels use opacity only (no transforms), so pop-ups
// inside them (position: fixed) still cover the whole screen.
export default function Carousel({ labels, children, storageKey }: { labels: string[]; children: ReactNode[]; storageKey?: string }) {
  const { t } = useTranslation();
  const track = useRef<HTMLDivElement>(null);
  const [active, setActive] = useState(() => {
    try { return Math.min(children.length - 1, Number(sessionStorage.getItem(storageKey ?? "") ?? 0) || 0); } catch { return 0; }
  });

  const go = (i: number, smooth = true) => {
    const el = track.current?.children[i] as HTMLElement | undefined;
    if (!el || !track.current) return;
    const left = el.offsetLeft - (track.current.clientWidth - el.clientWidth) / 2;
    track.current.scrollTo({ left, behavior: smooth ? "smooth" : "auto" });
  };

  // The track is as tall as the panel in front (taller neighbours are cut off at the bottom).
  const [height, setHeight] = useState<number | undefined>();
  useEffect(() => {
    const slide = track.current?.children[active] as HTMLElement | undefined;
    if (!slide) return;
    const observer = new ResizeObserver(() => setHeight(slide.offsetHeight));
    observer.observe(slide);
    return () => observer.disconnect();
  }, [active]);

  // Start on the remembered panel; follow scrolling to know which one is in front.
  useEffect(() => { go(active, false); }, []);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const el = track.current;
    if (!el) return;
    const onScroll = () => {
      const centre = el.scrollLeft + el.clientWidth / 2;
      let best = 0, bestGap = Infinity;
      Array.from(el.children).forEach((c, i) => {
        const child = c as HTMLElement;
        const gap = Math.abs(child.offsetLeft + child.clientWidth / 2 - centre);
        if (gap < bestGap) { best = i; bestGap = gap; }
      });
      setActive(best);
      try { if (storageKey) sessionStorage.setItem(storageKey, String(best)); } catch { /* storage unavailable */ }
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => el.removeEventListener("scroll", onScroll);
  }, [storageKey]);

  return (
    <div className="carousel">
      <div className="carousel-nav">
        <button className="icon-btn" onClick={() => go(Math.max(0, active - 1))} disabled={active === 0}
          aria-label={t("carousel.previous")} title={t("carousel.previous")}>‹</button>
        <div className="carousel-tabs" role="tablist">
          {labels.map((label, i) => (
            <button key={label} role="tab" aria-selected={i === active} className="tab" onClick={() => go(i)}>{label}</button>
          ))}
        </div>
        <button className="icon-btn" onClick={() => go(Math.min(children.length - 1, active + 1))} disabled={active === children.length - 1}
          aria-label={t("carousel.next")} title={t("carousel.next")}>›</button>
      </div>
      <div className="carousel-track" ref={track} tabIndex={-1} style={{ height: height ? height + 16 : undefined }}
        onKeyDown={(e) => {
          const target = e.target as HTMLElement;
          if (target.closest("input, select, textarea")) return;
          if (e.key === "ArrowRight") { e.preventDefault(); go(Math.min(children.length - 1, active + 1)); }
          if (e.key === "ArrowLeft") { e.preventDefault(); go(Math.max(0, active - 1)); }
        }}>
        {children.map((child, i) => (
          <div key={i} className={`carousel-slide${i === active ? " active" : ""}`} aria-hidden={i !== active || undefined}
            onClickCapture={(e) => { if (i !== active) { e.preventDefault(); e.stopPropagation(); go(i); } }}>
            {child}
          </div>
        ))}
      </div>
    </div>
  );
}
