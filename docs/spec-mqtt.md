# Spécification v1.3 — Topics MQTT & messages capteurs (WATER-GUARD)

| Version | Date | Auteur | Statut |
|---|---|---|---|
| 1.3 | 2026-12-10 | Mauranne AKAM AKAM | En relecture (DATA, ML) |

## 1. Objet

Ce document fixe le contrat entre le simulateur, l'ingestion et le dashboard :
topics MQTT, format des messages, fréquence de publication. Référence commune,
versionnée dans le dépôt (ENF-02) ; toute modification passe par une PR.
Les valeurs (unités, qualité, noms des capteurs) suivent les « Conventions de
valeurs » du [README](../README.md) : une seule écriture par valeur, aucune conversion.
Détails hors périmètre : sécurité (ticket ENF-01), contrôles d'entrée
(ticket WG-24), mode dégradé (ticket EF-12).

## 2. Topics MQTT

Préfixe de version `v1/` ; `{env}` ∈ `dev` | `prod` (jamais mélangés) ;
`{sensor_id}` : un des 11 capteurs du README (`PRES-01` à `PRES-05`,
`FLOW-01` à `FLOW-05`, `LEVEL-01`), = client-id MQTT = CN du certificat.
Les noms EPANET (`J0`, `P0`) restent dans la simulation
(correspondance : `simulation/config/sensors.json`).

| Topic | Contenu | QoS | Retain | Last Will |
|---|---|---|---|---|
| `v1/{env}/telemetry/{sensor_id}` | mesures | 1 | non | — |
| `v1/{env}/status/{sensor_id}` | heartbeat (`{"state":"online",...}`) | 1 | oui | `{"state":"offline"}` si déconnexion brutale |

- Keepalive 30 s ⇒ Last Will publié en ≤ 45 s après une coupure.
- QoS 1 ⇒ doublons possibles ⇒ déduplication par `(session, sensor_id, sequence)`.

## 3. Message capteur

Un message = **une mesure**. 9 champs obligatoires, aucun champ supplémentaire.
**Référence du contrat : `docs/schemas/message-1.0.schema.json`** (validé par
les tests de `tests/test_wg14_spec_mqtt.py`) ; application à l'exécution :
modèle Pydantic de l'ingestion (WG-24).

| Champ | Type | Description |
|---|---|---|
| `schema_version` | string | `"1.0"` |
| `sensor_id` | string | un des 11 capteurs du README |
| `quantity` | string | `pressure` \| `flow` \| `level` |
| `value` | number ou null | `null` si et seulement si `quality` = `BAD` |
| `unit` | string | imposée par `quantity` (tableau ci-dessous) |
| `quality` | string | `GOOD` \| `UNCERTAIN` \| `BAD` (déclarative, ne remplace pas nos contrôles) |
| `sequence` | integer | commence à 0, +1 par message, par capteur et par session |
| `session` | string (UUID) | session du simulateur, change à chaque redémarrage |
| `measurement_date` | string | date de **mesure** en **temps simulé**, RFC 3339 UTC avec `Z` (`2026-01-05T08:15:00Z`) |

Correspondance dossier (FR → message) : pression→`pressure` · débit→`flow` ·
niveau→`level` · bonne→`GOOD` · douteuse→`UNCERTAIN` · invalide→`BAD`.

Unités (celles de la simulation EPyT-Flow, sans conversion) :

| `quantity` | `unit` | Capteurs |
|---|---|---|
| `pressure` | `mH2O` | `PRES-01` à `PRES-05` |
| `flow` | `L/s` | `FLOW-01` à `FLOW-05` |
| `level` | `m` | `LEVEL-01` |

Jamais dans un message : `bar`, `mbar`, `m3/h`, `cm`, `pression`, `good`, `P03`, `J0`.

Invariant testé : `value = null ⇔ quality = BAD`.

Exemple :

```json
{
  "schema_version": "1.0",
  "sensor_id": "PRES-03",
  "quantity": "pressure",
  "value": 34.14,
  "unit": "mH2O",
  "quality": "GOOD",
  "sequence": 1542,
  "session": "7f3c1a2e-9b4d-4e8a-8c1f-2d5b6a9e0c47",
  "measurement_date": "2026-01-05T08:15:00Z"
}
```

## 4. Fréquence de publication

| Paramètre | Valeur |
|---|---|
| Période telemetry | **10 s** (configurable 1–300 s) |
| Jitter | ±10 % (évite que tous les capteurs publient sur le même tick) |
| Heartbeat status | 30 s |
| Seuil « rupture » | silence > **2 × période** (20 s) — satisfait ENF-03, corroboré par Last Will et fraîcheur (EF-10) |

- Deux horloges différentes :
  - `measurement_date` (dans le message) = date simulée de l'échantillon, donnée par la simulation ;
  - `received_at` (hors message) = heure réelle d'arrivée en base, ajoutée par l'ingestion.
  Le seuil de rupture se mesure en heure réelle, sur `received_at`.
- 11 capteurs à 10 s ≈ 1,1 msg/s — négligeable pour Mosquitto.
- Objectif EF-03 : ≥ 99 % des messages horodatés en base sur 1 h.

## 5. Questions ouvertes (à trancher en review DATA/ML)

1. **Q2** : ajouter un champ `scenario_id` au message (traçabilité EF-13) ?
2. **Q4** : période de 10 s adaptée aux profils de consommation EPyT-Flow ?

Questions tranchées par les conventions du README : Q1 (unités : `mH2O`, sans
conversion) et Q3 (nommage : `PRES-xx`, `FLOW-xx`, `LEVEL-01`).

*Traçabilité exigences : EF-03/EF-10 (§2, §4) · EF-11 (WG-24) · ENF-01
(sécurité, ticket dédié) · ENF-02/ENF-03 (§4) · US-05/US-06/US-07 (tickets
détection/ingestion).*
