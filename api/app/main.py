"""API FastAPI v0 de WATER-GUARD (WG-69).

Lit les mesures dans PostgreSQL et les sert au dashboard Next.js :
- REST : liste des capteurs et dernières mesures d'un capteur ;
- WebSocket : chaque nouvelle mesure est poussée en direct.
Le dashboard ne parle jamais au broker MQTT, seulement à cette API.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated
from uuid import UUID

import asyncpg
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.config import database_url
from app.sensors import SENSORS

log = logging.getLogger("water-guard.api")
POLL_SECONDS = 1.0  # fréquence de lecture des nouvelles mesures pour le WebSocket

COLUMNS = "id, sensor_id, quantity, value, unit, quality, sequence, session, measurement_date"


class Measurement(BaseModel):
    """Une mesure d'un capteur, telle qu'elle est stockée en base (format du README)."""

    id: int = Field(description="Numéro de la ligne en base (croissant)")
    sensor_id: str = Field(description="Identifiant du capteur", examples=["PRES-01"])
    quantity: str = Field(description="Grandeur mesurée : pressure, flow ou level")
    value: float | None = Field(description="Valeur mesurée ; null si quality = BAD")
    unit: str = Field(description="Unité : mH2O, L/s ou m")
    quality: str = Field(description="Qualité déclarée : GOOD, UNCERTAIN ou BAD")
    sequence: int = Field(description="Compteur du message, par capteur et par session")
    session: UUID = Field(description="Session du simulateur (change à chaque redémarrage)")
    measurement_date: datetime = Field(description="Date de mesure, en temps simulé (UTC)")


class Sensor(BaseModel):
    """Un capteur du catalogue, avec sa dernière valeur connue."""

    sensor_id: str = Field(description="Identifiant du capteur", examples=["PRES-01"])
    quantity: str = Field(description="Grandeur mesurée : pressure, flow ou level")
    unit: str = Field(description="Unité : mH2O, L/s ou m")
    last_value: float | None = Field(None, description="Dernière valeur reçue ; null si aucune mesure")
    last_measurement_date: datetime | None = Field(None, description="Date de la dernière mesure (temps simulé, UTC)")


class Broadcaster:
    """Le « facteur » du WebSocket.

    Il garde la liste des dashboards connectés et, toutes les POLL_SECONDS secondes,
    lit les nouvelles mesures en base pour les envoyer à ceux qui les ont demandées.
    """

    def __init__(self) -> None:
        """Crée la liste vide des clients : WebSocket -> capteurs voulus (None = tous)."""
        self.clients: dict[WebSocket, set[str] | None] = {}

    async def run(self, pool: asyncpg.Pool) -> None:
        """Boucle sans fin, lancée au démarrage de l'API.

        Retient l'id de la dernière mesure déjà vue, puis à chaque tour récupère les
        mesures plus récentes et les envoie aux clients selon leur filtre.
        """
        last_id = await pool.fetchval("SELECT coalesce(max(id), 0) FROM measurements")
        while True:
            await asyncio.sleep(POLL_SECONDS)
            rows = await self._new_rows(pool, last_id)
            if rows:
                last_id = rows[-1]["id"]
                for row in rows:
                    await self._send(row)

    @staticmethod
    async def _new_rows(pool: asyncpg.Pool, last_id: int) -> list[asyncpg.Record]:
        """Mesures arrivées en base après `last_id` ; liste vide si la base ne répond pas."""
        try:
            return await pool.fetch(
                f"SELECT {COLUMNS} FROM measurements WHERE id > $1 ORDER BY id", last_id
            )
        except (asyncpg.PostgresError, OSError) as exc:
            log.warning("Lecture des nouvelles mesures impossible : %s", exc)
            return []

    async def _send(self, row: asyncpg.Record) -> None:
        """Envoie une mesure aux clients qui la veulent ; retire ceux qui ne répondent plus."""
        message = Measurement(**dict(row)).model_dump_json()
        disconnected = []
        # Copie de la liste : un dashboard peut se déconnecter pendant l'envoi
        for ws, wanted in list(self.clients.items()):
            if wanted is not None and row["sensor_id"] not in wanted:
                continue
            try:
                await ws.send_text(message)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.clients.pop(ws, None)


broadcaster = Broadcaster()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Démarrage et arrêt de l'API.

    Au démarrage : ouvre un pool de connexions à PostgreSQL et lance le facteur
    du WebSocket en tâche de fond. À l'arrêt : stoppe le facteur et ferme le pool.
    """
    app.state.pool = await asyncpg.create_pool(database_url(), min_size=1, max_size=5)
    task = asyncio.create_task(broadcaster.run(app.state.pool))
    try:
        yield
    finally:
        task.cancel()
        await app.state.pool.close()


app = FastAPI(
    title="WATER-GUARD API",
    version="0.1.0",
    description=(
        "Mesures des capteurs virtuels du réseau d'eau simulé, lues dans PostgreSQL.\n\n"
        "- **REST** : liste des capteurs et historique d'un capteur.\n"
        "- **WebSocket** `/ws/measurements` : chaque nouvelle mesure en direct "
        "(filtre optionnel `?sensors=PRES-01,FLOW-01`).\n\n"
        "Le dashboard Next.js passe uniquement par cette API, jamais par le broker MQTT."
    ),
    lifespan=lifespan,
)
# Autorise le dashboard Next.js (localhost:3000) à appeler l'API depuis le navigateur
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Supervision"], summary="L'API et la base répondent")
async def health() -> dict:
    """Vérifie que l'API tourne et qu'elle arrive à interroger PostgreSQL."""
    await app.state.pool.fetchval("SELECT 1")
    return {"status": "ok", "database": "ok"}


@app.get(
    "/sensors",
    tags=["Capteurs"],
    summary="Liste des capteurs avec leur dernière valeur",
)
async def list_sensors() -> list[Sensor]:
    """Renvoie les 11 capteurs du catalogue (README).

    Pour chacun : sa grandeur, son unité, et sa dernière valeur reçue avec sa date.
    Un capteur qui n'a encore rien envoyé a `last_value` et `last_measurement_date` à null.
    """
    rows = await app.state.pool.fetch(
        """SELECT DISTINCT ON (sensor_id) sensor_id, value, measurement_date
           FROM measurements ORDER BY sensor_id, measurement_date DESC"""
    )
    last = {r["sensor_id"]: r for r in rows}
    return [
        Sensor(
            sensor_id=sid,
            quantity=quantity,
            unit=unit,
            last_value=last[sid]["value"] if sid in last else None,
            last_measurement_date=last[sid]["measurement_date"] if sid in last else None,
        )
        for sid, (quantity, unit) in SENSORS.items()
    ]


@app.get(
    "/sensors/{sensor_id}/measurements",
    tags=["Capteurs"],
    summary="Dernières mesures reçues d'un capteur",
    responses={404: {"description": "Capteur inconnu (pas dans le catalogue du README)"}},
)
async def sensor_measurements(
    sensor_id: str,
    limit: Annotated[int, Query(ge=1, le=2000, description="Nombre de mesures à renvoyer (1 à 2000)")] = 100,
) -> list[Measurement]:
    """Renvoie les `limit` dernières mesures reçues du capteur, dans leur ordre d'arrivée.

    L'ordre d'arrivée (id en base), et non la date de mesure : si le simulateur est relancé, ses
    dates simulées repartent du début, et un tri par date mélangerait les deux lancements.

    C'est l'historique que le dashboard dessine au chargement d'une courbe, avant
    d'ajouter les points reçus par le WebSocket. Un nom qui n'est pas un `sensor_id`
    (par exemple `J0`, nom EPANET) renvoie une erreur 404.
    """
    if sensor_id not in SENSORS:
        raise HTTPException(status_code=404, detail=f"Capteur inconnu : {sensor_id}")
    rows = await app.state.pool.fetch(
        f"""SELECT {COLUMNS} FROM measurements WHERE sensor_id = $1
            ORDER BY id DESC LIMIT $2""",
        sensor_id,
        limit,
    )
    return [Measurement(**dict(r)) for r in reversed(rows)]  # de la plus ancienne reçue à la plus récente


@app.websocket("/ws/measurements")
async def ws_measurements(ws: WebSocket, sensors: str | None = None) -> None:
    """Envoie chaque nouvelle mesure en direct au client connecté.

    Filtre optionnel : `/ws/measurements?sensors=PRES-01,FLOW-01` pour ne recevoir que
    ces capteurs ; sans filtre, le client reçoit les 11 capteurs. Le client est inscrit
    auprès du facteur (Broadcaster) à la connexion et désinscrit à la déconnexion.
    """
    await ws.accept()
    wanted = {s.strip() for s in sensors.split(",")} if sensors else None
    broadcaster.clients[ws] = wanted
    try:
        while True:
            await ws.receive_text()  # garde la connexion ouverte ; le client n'a rien à envoyer
    except WebSocketDisconnect:
        pass
    finally:
        broadcaster.clients.pop(ws, None)
