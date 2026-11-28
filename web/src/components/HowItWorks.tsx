import { useEffect, useState } from "react";
import { Trans, useTranslation } from "react-i18next";
import { api, type Meta, type Methodology } from "../api";
import { AXIS_COLORS } from "../colors";

// A row of tiny two-tone bars, one per broad axis, with a marker at the value.
function MiniAxes({ meta, broad }: { meta: Meta; broad: Record<string, number> }) {
  return (
    <div className="mini-axes" role="img"
      aria-label={meta.axes.map((a) => `${a.name} ${broad[a.key]?.toFixed(2)}`).join(", ")}>
      {meta.axes.map((a) => {
        const [neg, pos] = AXIS_COLORS[a.key];
        return (
          <div key={a.key} className="mini-axis" title={`${a.name}: ${broad[a.key]?.toFixed(2)}`}
            style={{ background: `linear-gradient(90deg, ${neg} 50%, ${pos} 50%)` }}>
            <span style={{ left: `${((broad[a.key] + 1) / 2) * 100}%` }} />
          </div>
        );
      })}
    </div>
  );
}

function AxisLegend({ meta }: { meta: Meta }) {
  const { t } = useTranslation();
  return (
    <p className="muted small">
      {t("how.legend", { list: meta.axes.map((a) => `${a.name} (${a.negative} ↔ ${a.positive})`).join(" · ") })}
    </p>
  );
}

export default function HowItWorks({ meta, country }: { meta: Meta; country: string }) {
  const { t, i18n } = useTranslation();
  const [data, setData] = useState<Methodology | null>(null);
  useEffect(() => { api.methodology().then(setData); }, [i18n.language, country]);
  if (!data) return <p className="muted">{t("app.loading")}</p>;
  const limitations = t("how.limitations.items", { returnObjects: true }) as string[];
  const pct = (x: number) => `${Math.round(x * 100)}%`;

  return (
    <div className="stack method">
      <section>
        <h1>{t("how.title")}</h1>
        <p className="muted" style={{ maxWidth: "110ch" }}>
          <Trans i18nKey="how.intro" components={{
            a: <a href="https://augmenteddemocracy.com/" target="_blank" rel="noopener noreferrer" />,
          }} />
        </p>
      </section>

      <section className="card">
        <h2>{t("how.values.title", { axes: meta.axes.length, sliders: meta.axes.reduce((n, a) => n + a.subAxes.length, 0) })}</h2>
        <p>{t("how.values.text")}</p>
        <div className="table-wrap"><table>
          <thead><tr><th>{t("how.values.axis")}</th><th>{t("how.values.slider")}</th><th>{t("how.values.left")}</th><th>{t("how.values.right")}</th></tr></thead>
          <tbody>
            {meta.axes.flatMap((a) => a.subAxes.map((s, i) => (
              <tr key={s.key}>
                <td>{i === 0 && <strong>{a.name}</strong>}</td><td>{s.name}</td><td>{s.negative}</td><td>{s.positive}</td>
              </tr>
            )))}
          </tbody>
        </table></div>
        <h3>{t("how.values.labelsTitle")}</h3>
        <p>{t("how.values.labelsText")}</p>
        <div className="table-wrap"><table className="tier-table">
          <thead><tr>
            <th>{t("how.values.axis")}</th>
            {["85–100%", "70–85%", "55–70%", "45–55%", "55–70%", "70–85%", "85–100%"].map((band, i) => <th key={i}>{band}</th>)}
          </tr></thead>
          <tbody>
            {meta.axes.map((a) => (
              <tr key={a.key}>
                <td><strong>{a.name}</strong><div className="small muted">{a.negative} ↔ {a.positive}</div></td>
                {a.tiers.map((label, i) => (
                  <td key={i} style={i === 3 ? undefined : { color: `color-mix(in srgb, ${AXIS_COLORS[a.key][i < 3 ? 0 : 1]} 70%, var(--color-fg))` }}>{label}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table></div>
      </section>

      <section className="card">
        <h2>{t("how.scoring.title")}</h2>
        <p><Trans i18nKey="how.scoring.quick" components={{ b: <strong /> }} values={{ count: data.questionSets.core }} /></p>
        <p><Trans i18nKey="how.scoring.extended" components={{ b: <strong /> }} values={{
          count: data.questionSets.extended, slope: data.scoring.slope, levels: data.scoring.minLevelsForModel,
        }} /></p>
      </section>

      <section className="card">
        <h2>{t("how.positions.title")}</h2>
        <p>{t("how.positions.text")}</p>
        <p>{t("how.positions.votes", { country: data.country, threshold: data.matching.abstainThreshold })}</p>
      </section>

      <section className="card">
        <h2>{t("how.matching.title")}</h2>
        <p>{t("how.matching.text", { strength: pct(data.matching.strengthShare), floor: data.matching.convictionFloor })}</p>
      </section>

      <section className="card">
        <h2>{t("how.learning.title")}</h2>
        <p>{t("how.learning.text", { step: data.learning.driftStep })}</p>
      </section>

      <section className="card">
        <details>
          <summary>{t("how.parties.title", { country: data.country, count: data.parties.length })}</summary>
          <p className="muted small">{t("how.parties.note")}</p>
          <AxisLegend meta={meta} />
          <div className="table-wrap"><table>
            <thead><tr><th>{t("how.parties.party")}</th><th>{t("how.parties.seatsVotes")}</th><th>{t("how.parties.positions")}</th><th>{t("how.parties.cohesion")}</th><th>{t("how.parties.source")}</th></tr></thead>
            <tbody>
              {data.parties.map((p) => (
                <tr key={p.abbreviation}>
                  <td><strong>{p.abbreviation}</strong><div className="muted">{p.name}</div>
                    <div className="muted">{p.position} · {p.ideologies.join(", ")}</div></td>
                  <td>{p.seats} / {p.votes ? p.votes.toLocaleString(i18n.language) : "—"}</td>
                  <td><MiniAxes meta={meta} broad={p.broad} />
                    {Object.keys(p.laws).length > 0 && (
                      <div className="muted">{Object.entries(p.laws).map(([g, o]) => `${g}: ${o}`).join("; ")}</div>
                    )}</td>
                  <td>{p.cohesion === null ? "—" : p.cohesion.toFixed(2)}</td>
                  <td><span className="badge">{p.confidence === "low" ? t("how.parties.estimate") : t("how.parties.ches")}</span>
                    <div className="muted">{p.source}</div>
                    {p.unknown.length > 0 && <div className="muted">{t("how.parties.unknown", { list: p.unknown.join(", ") })}</div>}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </details>
      </section>

      <section className="card">
        <details>
          <summary>{t("how.ideologies.title", { count: data.ideologies.length })}</summary>
          <p className="muted small">{t("how.ideologies.note")}</p>
          <AxisLegend meta={meta} />
          <div className="table-wrap"><table>
            <thead><tr><th>{t("how.ideologies.ideology")}</th><th>{t("how.ideologies.family")}</th><th>{t("how.ideologies.positions")}</th><th>{t("how.ideologies.defining")}</th></tr></thead>
            <tbody>
              {data.ideologies.map((i) => (
                <tr key={i.name}>
                  <td><strong>{i.name}</strong>{i.aliases.length > 0 && <div className="muted">{t("how.ideologies.also", { list: i.aliases.join(", ") })}</div>}</td>
                  <td>{i.family}</td>
                  <td><MiniAxes meta={meta} broad={i.broad} /></td>
                  <td className="muted">{Object.entries(i.laws).map(([g, o]) => `${g}: ${o}`).join("; ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table></div>
        </details>
      </section>

      <section className="card">
        <details>
          <summary>{t("how.currentLaw.title", { country: data.country, count: Object.keys(data.currentLaws).length })}</summary>
          <p className="muted small">{t("how.currentLaw.note")}</p>
          <div className="table-wrap"><table>
            <tbody>
              {Object.entries(data.currentLaws).map(([g, o]) => <tr key={g}><td>{g}</td><td>{o}</td></tr>)}
            </tbody>
          </table></div>
        </details>
      </section>

      <section className="card">
        <h2>{t("how.limitations.title")}</h2>
        <ul>{limitations.map((item) => <li key={item}>{item}</li>)}</ul>
      </section>
    </div>
  );
}
