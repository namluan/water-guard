"use client";

// Dashboard v0 (WG-27) : courbes des capteurs en direct.
// 1. Au chargement, lit l'historique de chaque capteur affiché : GET /sensors/{id}/measurements
// 2. Ouvre le WebSocket /ws/measurements et ajoute chaque nouvelle mesure à sa courbe.
// Le dashboard ne parle qu'à l'API FastAPI, jamais au broker MQTT ni à la base.

import { useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const WS_URL = API_URL.replace(/^http/, "ws");
const MAX_POINTS = 100; // points gardés par courbe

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

type Status = "connexion" | "en direct" | "perte de connexion";

// Classe CSS de l'indicateur de connexion pour chaque état
const STATUS_CLASS: Record<Status, string> = {
  connexion: "etat-attente",
  "en direct": "etat-ok",
  "perte de connexion": "etat-ko",
};

/** Heure de mesure lisible (temps simulé, UTC), par exemple « 05/01 08:15 ». */
function formatDate(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(d.getUTCDate())}/${pad(d.getUTCMonth() + 1)} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`;
}

/** Ajoute une mesure à la fin d'une série en gardant au plus MAX_POINTS points, sans doublon. */
function append(series: Measurement[], m: Measurement): Measurement[] {
  if (series.some((s) => s.id === m.id)) return series;
  return [...series, m].slice(-MAX_POINTS);
}

export default function LiveDashboard() {
  const [data, setData] = useState<Record<string, Measurement[]>>({});
  const [status, setStatus] = useState<Status>("connexion");

  // Historique : les dernières mesures de chaque capteur affiché
  useEffect(() => {
    for (const { id } of SENSORS) {
      fetch(`${API_URL}/sensors/${id}/measurements?limit=${MAX_POINTS}`)
        .then((r) => (r.ok ? r.json() : []))
        .then((rows: Measurement[]) =>
          setData((prev) => ({ ...prev, [id]: rows.reduce((series, m) => append(series, m), prev[id] ?? []) })),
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
      <header className="header">
        <h1>WATER-GUARD</h1>
        <nav>
          <span className="actif">Capteurs en direct</span>
        </nav>
        <div className={`etat ${STATUS_CLASS[status]}`}>
          <span className="point" />
          {status === "en direct" && "En direct"}
          {status === "connexion" && "Connexion à l'API…"}
          {status === "perte de connexion" && "Perte de connexion à l'API"}
        </div>
      </header>

      <main>
        {GROUPS.map(({ title, color, sensors }) => (
          <section key={title} className="groupe">
            <h2>{title}</h2>
            <div className="grille">
              {sensors.map(({ id, label }) => {
                const series = data[id] ?? [];
                const last = series.at(-1);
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
                            <XAxis dataKey="measurement_date" tickFormatter={formatDate} minTickGap={40} fontSize={12} />
                            <YAxis domain={["auto", "auto"]} fontSize={12} width={56} />
                            <Tooltip
                              labelFormatter={(v) => `${formatDate(String(v))} UTC (temps simulé)`}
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
