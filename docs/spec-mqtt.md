# Spécification v1.2 — Topics MQTT & messages capteurs (WATER-GUARD)

| Version | Date | Auteur | Statut |
|---|---|---|---|
| 1.2 | 2026-12-10 | Mauranne | En relecture (DATA, ML) |

## 1. Objet

Ce document fixe le contrat entre le simulateur, l'ingestion et le dashboard :
topics MQTT, format des messages, fréquence de publication. Référence commune,
versionnée dans le dépôt (ENF-02) ; toute modification passe par une PR.
Détails hors périmètre : sécurité (ticket ENF-01), contrôles d'entrée
(ticket WG-24), mode dégradé (ticket EF-12).

## 2. Topics MQTT

Préfixe de version `v1/` ; `{env}` ∈ `dev` | `prod` (jamais mélangés) ;
`{sensor_id}` : lettres, chiffres, tirets, 1–32 caractères (ex. `P03`),
= client-id MQTT = CN du certificat. Nommage : pression `Pxx`, débit `Dxx`,
niveau `NIV-R1`.

| Topic | Contenu | QoS | Retain | Last Will |
|---|---|---|---|---|
| `v1/{env}/telemetry/{sensor_id}` | mesures | 1 | non | — |
| `v1/{env}/status/{sensor_id}` | heartbeat (`{"state":"online",...}`) | 1 | oui | `{"state":"offline"}` si déconnexion brutale |

- Keepalive 30 s ⇒ Last Will publié en ≤ 45 s après une coupure.
- QoS 1 ⇒ doublons possibles ⇒ déduplication par `(session, sensor_id, sequence)`.

## 3. Message capteur

Un message = **une mesure**. 9 champs obligatoires, aucun champ supplémentaire.
**Référence du contrat : `docs/schemas/message-1.0.schema.json`** (validé par
7 tests pytest) ; application à l'exécution : modèle Pydantic


| Champ | Type | Description |
|---|---|---|
| `schema_version` | string | `"1.0"` |
| `sensor_id` | string | identifiant du capteur |
| `quantity` | string | `pressure` \| `flow` \| `level` |
| `value` | number ou null | `null` si et seulement si `quality=invalid` |
| `unit` | string | cohérente avec `quantity` (registry) |
| `quality` | string | `good` \| `uncertain` \| `invalid` (déclarative, ne remplace pas nos contrôles) |
| `sequence` | integer | commence à 0, +1 par message, par capteur et par session |
| `session` | string (UUID) | session du simulateur, change à chaque redémarrage |
| `measurement_date` | string | date de **mesure**, RFC 3339 UTC (`2026-12-03T14:02:05Z`) |

Correspondance dossier (FR → EN) : pression→pressure · débit→flow ·
niveau→level · bonne→good · douteuse→uncertain · invalide→invalid.

Registry (à confirmer — Q1) :

| `quantity` | `unit` autorisées |
|---|---|
| `pressure` | `bar`, `mbar` |
| `flow` | `m3/h`, `L/s` |
| `level` | `m`, `cm` |

Invariant testé : `value = null ⇔ quality = invalid`.

## 4. Fréquence de publication

| Paramètre | Valeur |
|---|---|
| Période telemetry | **10 s** (configurable 1–300 s) |
| Jitter | ±10 % (évite que tous les capteurs publient sur le même tick) |
| Heartbeat status | 30 s |
| Seuil « rupture » | silence > **2 × période** (20 s) — satisfait ENF-03, corroboré par Last Will et fraîcheur (EF-10) |

- `measurement_date` = date d'échantillonnage, pas la date de publication.
- ~20 capteurs à 10 s ≈ 2 msg/s — négligeable pour Mosquitto.
- `received_at` (date de réception) est ajouté par l'ingestion, hors payload ;
  objectif EF-03 : ≥ 99 % des messages horodatés en base sur 1 h.

## 5. Questions ouvertes (à trancher en review DATA/ML)

1. **Q1 — Unités** : le registry propose `bar`/`mbar` alors qu'EPyT-Flow
   calcule en mètres de colonne d'eau — le simulateur convertira. Valider.
2. **Q2** : ajouter un champ `scenario_id` au message (traçabilité EF-13) ?
3. **Q3** : conventions de nommage `Pxx` / `Dxx` / `NIV-R1` vs certificats ?
4. **Q4** : période de 10 s adaptée aux profils de consommation EPyT-Flow ?

*Traçabilité exigences : EF-03/EF-10 (§2, §4) · EF-11 (WG-24) · ENF-01
(sécurité, ticket dédié) · ENF-02/ENF-03 (§4) · US-05/US-06/US-07 (tickets
détection/ingestion).*