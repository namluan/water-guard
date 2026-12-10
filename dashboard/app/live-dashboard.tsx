"use client";

// Dashboard v0 (WG-27) : courbes des capteurs en direct.
// 1. Au chargement, lit l'historique de chaque capteur affiché : GET /sensors/{id}/measurements
// 2. Ouvre le WebSocket /ws/measurements et ajoute chaque nouvelle mesure à sa courbe.
// Le dashboard ne parle qu'à l'API FastAPI, jamais au broker MQTT ni à la base.

import { useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { API_URL } from "./config";
import Header from "./header";

const WS_URL = API_URL.replace(/^http/, "ws");
const MAX_POINTS = 289; // points gardés par courbe : 24 h simulées au pas de 5 min

// Réglages d'échelle proposés au-dessus des courbes
// tickHours : écart entre deux graduations de l'axe du temps, calées sur les heures rondes
const WINDOWS = [
  { label: "1 h", hours: 1, tickHours: 0.25 },
  { label: "6 h", hours: 6, tickHours: 1 },
  { label: "12 h", hours: 12, tickHours: 2 },
  { label: "24 h", hours: 24, tickHours: 4 },
];
type YScale = "zoom" | "zero";

// Les 11 capteurs du réseau WG-20, groupés par grandeur (emplacements : simulation/config/sensors.json).
// Branche A : T1 → J0 → J1 → J2 ; branche B : J0 → J3 → J4.
const GROUPS = [
  {
    title: "Pression",
    color: "#1f6fb2",
    sensors: [
      { id: "PRES-01", label: "J0 : départ des deux branches" },
      { id: "PRES-02", label: "J1 : branche A" },
      { id: "PRES-03", label: "J2 : bout de la branche A" },
      { id: "PRES-04", label: "J3 : branche B" },
      { id: "PRES-05", label: "J4 : bout de la branche B" },
    ],
  },
  {
    title: "Débit",
    color: "#2e8b57",
    sensors: [
      { id: "FLOW-01", label: "P0 : sortie du réservoir (T1 → J0)" },
      { id: "FLOW-02", label: "P1 : branche A (J0 → J1)" },
      { id: "FLOW-03", label: "P2 : branche A (J1 → J2)" },
      { id: "FLOW-04", label: "P3 : branche B (J0 → J3)" },
      { id: "FLOW-05", label: "P4 : branche B (J3 → J4)" },
    ],
  },
  {
    title: "Niveau",
    color: "#c77c0e",
    sensors: [{ id: "LEVEL-01", label: "T1 : niveau du réservoir" }],
  },
];

const SENSORS = GROUPS.flatMap((group) => group.sensors);

type Measurement = {
  id: number;
  sensor_id: string;
  quantity: string;
  value: number | null;
  unit: string;
  quality: string;
  measurement_date: string;
};

/** Mesure avec sa date en millisecondes, pour placer le point sur un vrai axe de temps. */
type Point = Measurement & { t: number };

type Status = "connexion" | "en direct" | "perte de connexion";

// Classe CSS de l'indicateur de connexion pour chaque état
const STATUS_CLASS: Record<Status, string> = {
  connexion: "etat-attente",
  "en direct": "etat-ok",
  "perte de connexion": "etat-ko",
};

/** Heure de mesure lisible (temps simulé, UTC), par exemple « 05/01 08:15 ». */
/** Étiquette d'une graduation : l'heure seule (« 08:00 »), avec la date à minuit (« 06/01 »). */
function formatTick(t: number): string {
  const d = new Date(t);
  const pad = (n: number) => String(n).padStart(2, "0");
  if (d.getUTCHours() === 0 && d.getUTCMinutes() === 0) return `${pad(d.getUTCDate())}/${pad(d.getUTCMonth() + 1)}`;
  return `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`;
}

/** Graduations de l'axe du temps : toutes les `stepHours` heures rondes entre start et end (en ms). */
function timeTicks(start: number, end: number, stepHours: number): number[] {
  const step = stepHours * 3600 * 1000;
  const ticks = [];
  for (let t = Math.ceil(start / step) * step; t <= end; t += step) ticks.push(t);
  return ticks;
}

function formatDate(date: string | number): string {
  const d = new Date(date);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(d.getUTCDate())}/${pad(d.getUTCMonth() + 1)} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`;
}

/** Ajoute une mesure à la fin d'une série, sans doublon, en gardant au plus MAX_POINTS points.

Si la date recule, le simulateur a été relancé depuis le début : la courbe repart de ce point,
au lieu de mélanger deux lancements qui ont les mêmes dates simulées.
*/
function append(series: Point[], m: Measurement): Point[] {
  if (series.some((s) => s.id === m.id)) return series;
  const point = { ...m, t: Date.parse(m.measurement_date) };
  const last = series.at(-1);
  if (last && point.t < last.t) return [point];
  return [...series, point].slice(-MAX_POINTS);
}

export default function LiveDashboard() {
  const [data, setData] = useState<Record<string, Point[]>>({});
  const [status, setStatus] = useState<Status>("connexion");
  const [windowHours, setWindowHours] = useState(24);
  const [yScale, setYScale] = useState<YScale>("zoom");

  // Historique : les dernières mesures reçues de chaque capteur, dans leur ordre d'arrivée
  useEffect(() => {
    for (const { id } of SENSORS) {
      fetch(`${API_URL}/sensors/${id}/measurements?limit=${MAX_POINTS}`)
        .then((r) => (r.ok ? r.json() : []))
        .then((rows: Measurement[]) =>
          setData((prev) => ({ ...prev, [id]: rows.reduce<Point[]>((series, m) => append(series, m), prev[id] ?? []) })),
        )
        .catch(() => setStatus("perte de connexion"));
    }
  }, []);

  // Direct : WebSocket filtré sur les capteurs affichés, reconnexion automatique toutes les 3 s
  useEffect(() => {
    let ws: WebSocket | null = null;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let closed = false;

    const connect = () => {
      ws = new WebSocket(`${WS_URL}/ws/measurements?sensors=${SENSORS.map((s) => s.id).join(",")}`);
      ws.onopen = () => setStatus("en direct");
      ws.onmessage = (event) => {
        const m: Measurement = JSON.parse(event.data);
        setData((prev) => ({ ...prev, [m.sensor_id]: append(prev[m.sensor_id] ?? [], m) }));
      };
      ws.onclose = () => {
        if (closed) return;
        setStatus("perte de connexion");
        retry = setTimeout(connect, 3000);
      };
    };
    connect();

    return () => {
      closed = true;
      clearTimeout(retry);
      ws?.close();
    };
  }, []);

  return (
    <div className="page">
      <Header>
        <div className={`etat ${STATUS_CLASS[status]}`}>
          <span className="point" />
          {status === "en direct" && "En direct"}
          {status === "connexion" && "Connexion à l'API…"}
          {status === "perte de connexion" && "Perte de connexion à l'API"}
        </div>
      </Header>

      <div className="reglages">
        <div className="reglage">
          <span>Fenêtre de temps</span>
          <div className="choix" role="group" aria-label="Fenêtre de temps affichée">
            {WINDOWS.map(({ label, hours }) => (
              <button key={hours} type="button" aria-pressed={windowHours === hours} onClick={() => setWindowHours(hours)}>
                {label}
              </button>
            ))}
          </div>
        </div>
        <div className="reglage">
          <span>Axe vertical</span>
          <div className="choix" role="group" aria-label="Échelle de l'axe vertical">
            <button type="button" aria-pressed={yScale === "zoom"} onClick={() => setYScale("zoom")}>
              Zoom sur les valeurs
            </button>
            <button type="button" aria-pressed={yScale === "zero"} onClick={() => setYScale("zero")}>
              Depuis 0
            </button>
          </div>
        </div>
        <span className="reglages-note">Heures en temps simulé (UTC) : 1 s réelle = 5 min simulées</span>
      </div>

      <main>
        {GROUPS.map(({ title, color, sensors }) => (
          <section key={title} className="groupe">
            <h2>{title}</h2>
            <div className="grille">
              {sensors.map(({ id, label }) => {
                const all = data[id] ?? [];
                const last = all.at(-1);
                // Fenêtre de temps : les points des N dernières heures simulées
                const end = last?.t ?? 0;
                const start = end - windowHours * 3600 * 1000;
                const series = all.filter((p) => p.t >= start);
                const ticks = timeTicks(start, end, WINDOWS.find((w) => w.hours === windowHours)!.tickHours);
                return (
                  <article key={id} className="carte">
                    <div className="carte-tete">
                      <div>
                        <code>{id}</code>
                        <span className="libelle">{label}</span>
                      </div>
                      <div className="valeur" style={{ color }}>
                        {last?.value != null ? last.value.toFixed(2) : "—"} <small>{last?.unit ?? ""}</small>
                      </div>
                    </div>
                    <div className="courbe">
                      {series.length === 0 ? (
                        <p className="vide">En attente de mesures…</p>
                      ) : (
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={series} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
                            <CartesianGrid stroke="#e6ebf0" vertical={false} />
                            <XAxis
                              dataKey="t"
                              type="number"
                              scale="time"
                              domain={[start, end]}
                              allowDataOverflow
                              ticks={ticks}
                              tickFormatter={formatTick}
                              interval={0}
                              fontSize={12}
                            />
                            <YAxis
                              domain={yScale === "zero" ? [0, "auto"] : ["auto", "auto"]}
                              tickFormatter={(v: number) => String(Number(v.toFixed(3)))}
                              fontSize={12}
                              width={56}
                            />
                            <Tooltip
                              labelFormatter={(v) => `${formatDate(Number(v))} UTC (temps simulé)`}
                              formatter={(v) => [`${Number(v).toFixed(3)} ${last?.unit ?? ""}`, id]}
                            />
                            <Line type="monotone" dataKey="value" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
                          </LineChart>
                        </ResponsiveContainer>
                      )}
                    </div>
                    <div className="carte-pied">
                      {last ? `Dernière mesure : ${formatDate(last.measurement_date)} UTC (temps simulé)` : "Aucune mesure"}
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        ))}
      </main>
    </div>
  );
}
