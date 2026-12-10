"use client";

// Schéma du réseau WG-20 et emplacement des 11 capteurs (simulation/networks/wg20_network.inp,
// simulation/config/sensors.json). Les valeurs affichées sont les dernières reçues : GET /sensors, toutes les 2 s.

import { useEffect, useState } from "react";

import { API_URL } from "../config";
import Header from "../header";

const REFRESH_MS = 2000;
const TANK_MAX_LEVEL = 12; // m, niveau maximal du réservoir T1 (.inp)

type Quantity = "pressure" | "flow" | "level";
/** Classe CSS du voyant de connexion : en attente, connecté ou déconnecté. */
function statusClass(online: boolean | null): string {
  if (online === null) return "etat-attente";
  return online ? "etat-ok" : "etat-ko";
}

/** Décalage horizontal du nom d'un tuyau : à côté du trait s'il est vertical (à droite pour P0, côté extérieur sinon). */
function pipeLabelDx(a: { x: number }, b: { x: number }): number {
  if (a.x !== b.x) return 0;
  return a.x >= 500 ? 20 : -20;
}

type SensorState = { sensor_id: string; last_value: number | null; unit: string; last_measurement_date: string | null };

/** Heure simulée lisible, par exemple « 05/01 08:15 ». */
function formatDate(t: number): string {
  const d = new Date(t);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(d.getUTCDate())}/${pad(d.getUTCMonth() + 1)} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}`;
}

const COLORS: Record<Quantity, string> = { pressure: "#1f6fb2", flow: "#2e8b57", level: "#c77c0e" };
const UNITS: Record<Quantity, string> = { pressure: "mH2O", flow: "L/s", level: "m" };

/** Coordonnées du .inp (en m) converties en position sur le schéma. */
const pos = (x: number, y: number) => ({ x: 500 + x * 2.8, y: 90 + (200 - y) * 1.6 });

// Nœuds : réservoir T1 et jonctions J0 à J4 (altitude et demande du .inp)
const NODES = {
  T1: pos(0, 200),
  J0: { ...pos(0, 100), elevation: 10, demand: 0 },
  J1: { ...pos(-100, 0), elevation: 12, demand: 2 },
  J2: { ...pos(-100, -100), elevation: 15, demand: 3 },
  J3: { ...pos(100, 0), elevation: 11, demand: 2 },
  J4: { ...pos(100, -100), elevation: 14, demand: 3 },
};
type NodeId = keyof typeof NODES;
type JunctionId = Exclude<NodeId, "T1">;
const JUNCTIONS: JunctionId[] = ["J0", "J1", "J2", "J3", "J4"];

// Canalisations : de, vers, diamètre (mm) ; le trait est plus épais pour un gros tuyau
const PIPES: { id: string; from: NodeId; to: NodeId; diameter: number }[] = [
  { id: "P0", from: "T1", to: "J0", diameter: 200 },
  { id: "P1", from: "J0", to: "J1", diameter: 150 },
  { id: "P2", from: "J1", to: "J2", diameter: 100 },
  { id: "P3", from: "J0", to: "J3", diameter: 150 },
  { id: "P4", from: "J3", to: "J4", diameter: 100 },
];

// Étiquette de chaque capteur : où elle est posée sur le schéma (coin haut gauche)
const SENSORS: { id: string; quantity: Quantity; location: string; x: number; y: number }[] = [
  { id: "LEVEL-01", quantity: "level", location: "T1", x: 565, y: 48 },
  { id: "FLOW-01", quantity: "flow", location: "P0", x: 325, y: 148 },
  { id: "PRES-01", quantity: "pressure", location: "J0", x: 525, y: 228 },
  { id: "FLOW-02", quantity: "flow", location: "P1", x: 200, y: 262 },
  { id: "FLOW-04", quantity: "flow", location: "P3", x: 650, y: 262 },
  { id: "PRES-02", quantity: "pressure", location: "J1", x: 40, y: 388 },
  { id: "PRES-04", quantity: "pressure", location: "J3", x: 810, y: 388 },
  { id: "FLOW-03", quantity: "flow", location: "P2", x: 240, y: 468 },
  { id: "FLOW-05", quantity: "flow", location: "P4", x: 610, y: 468 },
  { id: "PRES-03", quantity: "pressure", location: "J2", x: 40, y: 548 },
  { id: "PRES-05", quantity: "pressure", location: "J4", x: 810, y: 548 },
];

const BADGE_W = 150;
const BADGE_H = 48;

/** Point d'accroche du capteur sur le réseau : le nœud, le milieu du tuyau ou le réservoir. */
function anchor(location: string) {
  if (location in NODES) return NODES[location as NodeId];
  const pipe = PIPES.find((p) => p.id === location)!;
  const a = NODES[pipe.from];
  const b = NODES[pipe.to];
  return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
}

/** Point du bord de l'étiquette le plus proche du point d'accroche, pour le trait de rappel. */
function badgeEdge(x: number, y: number, target: { x: number; y: number }) {
  return {
    x: Math.min(Math.max(target.x, x), x + BADGE_W),
    y: Math.min(Math.max(target.y, y), y + BADGE_H),
  };
}

export default function NetworkMap() {
  const [values, setValues] = useState<Record<string, number | null>>({});
  const [online, setOnline] = useState<boolean | null>(null);
  const [simTime, setSimTime] = useState<number | null>(null);

  useEffect(() => {
    let stopped = false;
    const load = () =>
      fetch(`${API_URL}/sensors`)
        .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
        .then((rows: SensorState[]) => {
          if (stopped) return;
          setValues(Object.fromEntries(rows.map((s) => [s.sensor_id, s.last_value])));
          // Heure simulée affichée : la date de la mesure la plus récente, tous capteurs confondus
          const times = rows.flatMap((s) => (s.last_measurement_date ? [Date.parse(s.last_measurement_date)] : []));
          setSimTime(times.length > 0 ? Math.max(...times) : null);
          setOnline(true);
        })
        .catch(() => !stopped && setOnline(false));
    void load();
    const timer = setInterval(() => void load(), REFRESH_MS);
    return () => {
      stopped = true;
      clearInterval(timer);
    };
  }, []);

  const level = values["LEVEL-01"];
  const fill = level != null ? Math.min(Math.max(level / TANK_MAX_LEVEL, 0), 1) : 0;
  const tank = NODES.T1;

  return (
    <div className="page">
      <Header>
        <div className={`etat ${statusClass(online)}`}>
          <span className="point" />
          {online === null && "Connexion à l'API…"}
          {online === true && "Dernières valeurs, mises à jour toutes les 2 s"}
          {online === false && "Perte de connexion à l'API"}
        </div>
      </Header>

      <main className="reseau">
        <section className="carte reseau-schema">
          <div className="carte-tete">
            <div>
              <strong>Réseau simulé WG-20</strong>
              <span className="libelle">un réservoir, deux branches, 11 capteurs virtuels</span>
            </div>
            <div className="heure-simulee">
              <span>Heure simulée</span>
              <strong>{simTime ? formatDate(simTime) : "—"}</strong>
              <small>UTC</small>
            </div>
          </div>
          <svg viewBox="0 0 1000 640" role="img" aria-label="Schéma du réseau d'eau et emplacement des capteurs">
            <defs>
              <linearGradient id="eau" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stopColor="#6fb3e6" />
                <stop offset="1" stopColor="#1f6fb2" />
              </linearGradient>
            </defs>

            {/* Canalisations : tuyau gris, et l'eau qui s'écoule dans le sens du débit */}
            {PIPES.map(({ id, from, to, diameter }) => {
              const a = NODES[from];
              const b = NODES[to];
              const width = diameter / 14;
              return (
                <g key={id}>
                  <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#c9d3dc" strokeWidth={width + 6} strokeLinecap="round" />
                  <line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#9cc8ec" strokeWidth={width} strokeLinecap="round" />
                  <line className="flux" x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#1f6fb2" strokeWidth={width / 2.5} strokeLinecap="round" />
                </g>
              );
            })}

            {/* Traits de rappel entre chaque étiquette et son emplacement */}
            {SENSORS.map(({ id, location, x, y }) => {
              const target = anchor(location);
              const edge = badgeEdge(x, y, target);
              return <line key={id} x1={target.x} y1={target.y} x2={edge.x} y2={edge.y} stroke="#8a97a3" strokeDasharray="3 3" />;
            })}

            {/* Réservoir T1, rempli selon son niveau */}
            <g>
              <rect x={tank.x - 45} y={tank.y - 50} width={90} height={80} rx={8} fill="#eef3f7" stroke="#5b6b78" strokeWidth={2} />
              <rect
                x={tank.x - 43}
                y={tank.y - 48 + 76 * (1 - fill)}
                width={86}
                height={76 * fill}
                rx={6}
                fill="url(#eau)"
                className="niveau-eau"
              />
              <text x={tank.x} y={tank.y - 58} textAnchor="middle" className="nom-noeud">Réservoir T1</text>
            </g>

            {/* Jonctions : altitude et consommation des abonnés */}
            {JUNCTIONS.map((id) => {
              const n = NODES[id];
              // J0 : texte à gauche, au-dessus des deux branches ; les autres : sous la jonction, côté intérieur
              const right = n.x >= 500;
              const info: { x: number; y: number; anchor: "start" | "end" } =
                id === "J0" ? { x: n.x - 22, y: n.y - 8, anchor: "end" } : { x: n.x + (right ? -20 : 20), y: n.y + 34, anchor: right ? "end" : "start" };
              return (
                <g key={id}>
                  <circle cx={n.x} cy={n.y} r={13} fill="#fff" stroke="#1d2730" strokeWidth={2.5} />
                  <text x={n.x} y={n.y + 4.5} textAnchor="middle" className="nom-jonction">{id}</text>
                  <text x={info.x} y={info.y} textAnchor={info.anchor} className="info-noeud">
                    alt. {n.elevation} m{n.demand > 0 ? ` · conso ${n.demand} L/s` : ""}
                  </text>
                </g>
              );
            })}

            {/* Noms des branches et des canalisations */}
            <text x={150} y={620} className="nom-branche">Branche A</text>
            <text x={850} y={620} textAnchor="end" className="nom-branche">Branche B</text>
            {PIPES.map(({ id, from, to }) => {
              const a = NODES[from];
              const b = NODES[to];
              // Tuyau vertical : nom à côté du trait ; oblique : au-dessus
              const vertical = a.x === b.x;
              return (
                <text key={id} x={(a.x + b.x) / 2 + pipeLabelDx(a, b)} y={(a.y + b.y) / 2 + (vertical ? 4 : -14)} textAnchor="middle" className="nom-tuyau">
                  {id}
                </text>
              );
            })}

            {/* Étiquettes des capteurs avec leur dernière valeur */}
            {SENSORS.map(({ id, quantity, location, x, y }) => {
              const value = values[id];
              const color = COLORS[quantity];
              return (
                <g key={id} className="etiquette">
                  <rect x={x} y={y} width={BADGE_W} height={BADGE_H} rx={8} fill="#fff" stroke={color} strokeWidth={2} />
                  <rect x={x} y={y} width={6} height={BADGE_H} rx={3} fill={color} />
                  <text x={x + 16} y={y + 19} className="etiquette-id">{id}</text>
                  <text x={x + BADGE_W - 10} y={y + 19} textAnchor="end" className="etiquette-lieu">{location}</text>
                  <text x={x + 16} y={y + 39} className="etiquette-valeur" fill={color}>
                    {value != null ? value.toFixed(2) : "—"}
                    <tspan className="etiquette-unite" dx={5}>{UNITS[quantity]}</tspan>
                  </text>
                </g>
              );
            })}
          </svg>
        </section>

        <aside className="carte reseau-legende">
          <div className="carte-tete"><strong>Légende</strong></div>
          <ul>
            <li><span className="pastille" style={{ background: COLORS.pressure }} />Pression (5 capteurs, aux jonctions), en mH2O</li>
            <li><span className="pastille" style={{ background: COLORS.flow }} />Débit (5 capteurs, sur les canalisations), en L/s</li>
            <li><span className="pastille" style={{ background: COLORS.level }} />Niveau du réservoir (1 capteur), en m</li>
            <li><span className="trait-tuyau" />Canalisation : plus le trait est épais, plus le tuyau est large (100 à 200 mm)</li>
          </ul>
          <div className="carte-tete"><strong>Le réseau</strong></div>
          <p>
            Le réservoir T1 alimente la jonction J0, qui se sépare en deux branches : A (J1, J2) et B (J3, J4). Les abonnés
            consomment 10 L/s au total. Le réservoir n&apos;est pas réalimenté : son niveau baisse pendant la journée.
          </p>
          <p className="note">
            Réseau fictif (WG-20), simulé avec EPyT-Flow. Les valeurs viennent du simulateur, via MQTT, l&apos;ingestion et
            l&apos;API.
          </p>
        </aside>
      </main>
    </div>
  );
}
