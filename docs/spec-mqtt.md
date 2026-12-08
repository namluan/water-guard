# Spécification v1.1 — Topics MQTT & messages capteurs (WATER-GUARD)

| Version | Date | Auteur | Statut |
|---|---|---|---|
| 1.1 | 2026-12-07 | Prénom NOM | En relecture (DATA, ML) |

## 1. Objet et périmètre

Ce document fixe le contrat entre le simulateur (capteurs virtuels EPyT-Flow),
l'ingestion (acquisition) et la détection (analyse) : topics MQTT, format des
messages, fréquence de publication. C'est la référence commune, versionnée dans
le dépôt (ENF-02 : « formats de messages versionnés »). Toute modification
passe par une PR sur ce document.

Hors périmètre : couche radio de vrais capteurs, localisation précise de fuite,
commandes (la supervision est en lecture seule).

## 2. Architecture de référence

simulateur (paho-mqtt) → broker Mosquitto (TLS) → ingestion (validation
Pydantic) → PostgreSQL → API FastAPI → dashboard Next.js.

- **Ingestion** et **détection** sont les seuls abonnés MQTT (comptes distincts).
- Le **dashboard ne parle jamais au broker** : il interroge l'API FastAPI
  (ENF-05 : segmentation des fonctions).

## 3. Topics MQTT

Segments minuscules séparés par `/` ; préfixe de version `v1/`.
`{sensorId}` : lettres, chiffres et tirets, 1 à 32 caractères (ex. `P03`).
Convention de nommage : pression sur jonction `Pxx`, débit sur conduite `Dxx`,
niveau réservoir `NIV-R1`.

| Topic | Sens | Contenu |
|---|---|---|
| `v1/{env}/telemetry/{sensorId}` | simulateur → ingestion | mesures |
| `v1/{env}/status/{sensorId}` | simulateur → ingestion | heartbeat et disponibilité |

`{env}` ∈ `dev` | `prod` (brokers séparés, jamais mélangés).

| Topic | QoS | Retain | Last Will |
|---|---|---|---|
| telemetry | 1 | non | — |
| status | 1 | **oui** | `{"state":"offline"}` publié par le broker si déconnexion brutale |

- QoS 1 = au moins une livraison ⇒ doublons possibles ⇒ l'ingestion
  déduplique avec la clé `(sessionId, sensorId, seq)` (§5).
- Keepalive MQTT : 30 s ⇒ le Last Will est publié en ≤ 45 s après une coupure.
- Heartbeat status : toutes les 30 s, payload
  `{"state":"online","sessionId":"…","ts":"…"}`.
- Un client qui s'arrête proprement publie d'abord son statut offline.

## 4. Message capteur

Un message = **une mesure** (une grandeur). 9 champs obligatoires, aucun champ
supplémentaire. La référence exécutable est le modèle Pydantic
`schemas/message_capteur.py` (vérifié par les tests pytest) ; un schéma JSON
peut être généré avec `SensorMessage.model_json_schema()`.

| Champ | Type | Description |
|---|---|---|
| `schemaVersion` | string | `"1.0"` |
| `sensorId` | string | identifiant du capteur ; = client-id MQTT = CN du certificat |
| `quantity` | string | `pressure` \| `flow` \| `level` |
| `value` | number ou null | valeur mesurée ; `null` si et seulement si `quality=BAD` |
| `unit` | string | unité, cohérente avec `quantity` (registry ci-dessous) |
| `quality` | string | `GOOD` \| `UNCERTAIN` \| `BAD` — déclarative : un capteur défaillant peut se déclarer « bon », elle ne remplace pas nos contrôles |
| `seq` | integer | numéro de séquence, commence à 0, +1 par message, par capteur et par session |
| `sessionId` | string (UUID v4) | session du simulateur ; change à chaque redémarrage |
| `ts` | string | date de **mesure**, RFC 3339 UTC (ex. `2026-12-03T14:02:05Z`) |

Registry (unités natives du simulateur, à confirmer en review — Q1) :

| `quantity` | `unit` | Plage indicative |
|---|---|---|
| `pressure` | `m` (colonne d'eau) | 0–100 |
| `flow` | `L/s` | 0–500 |
| `level` | `m` | 0–10 |

Invariant testé automatiquement : `value = null ⇔ quality = BAD`.

## 5. Séquence, session, déduplication

- `sessionId` : UUID v4 généré au démarrage du simulateur, change à chaque
  redémarrage ; un nouveau `sessionId` avec des `seq` déjà vus ou un `ts`
  ancien = **rejeu suspect** (refusé et journalisé).
- Clé de déduplication ingestion : `(sessionId, sensorId, seq)`.
- Les trous de séquence sont comptés (pertes), pas refusés.

## 6. Fréquence de publication et minutage

| Paramètre | Valeur |
|---|---|
| Période telemetry | **10 s** par défaut (configurable 1–300 s, un pas = une publication par capteur) |
| Jitter | ±10 % de la période (évite que tous les capteurs publient sur le même tick) |
| Heartbeat status | 30 s |
| Seuil d'alerte « rupture » | silence > **2 × période** (20 s à 10 s) — satisfait ENF-03 « signalée en moins de 2 pas de mesure » ; corroboré par le Last Will et la fraîcheur (EF-10) |

- `ts` est la date d'échantillonnage (pas de simulation EPyT-Flow), pas la
  date de publication ; la correspondance pas simulé ↔ période réelle est
  documentée dans la configuration du scénario (reproductibilité, ENF-02).
- Ordre de grandeur : ~20 capteurs à 10 s ≈ 2 msg/s ≈ 173 000 msg/jour,
  négligeable pour Mosquitto.
- Objectif EF-03 : sur 1 h, ≥ 99 % des messages publiés arrivent horodatés en
  base (`received_at` ajouté par l'ingestion, métadonnée interne hors payload) ;
  mesuré par les compteurs publiés/reçus.

## 7. Contrôles à l'entrée (EF-11)

Six contrôles passent avant toute analyse : identité (topic = payload =
certificat), format (Pydantic), unité (registry), fraîcheur
(−2 s ≤ retard ≤ 60 s), séquence/session (doublon, trou, rejeu),
plausibilité (drapeau, jamais un refus). Tout refus est journalisé avec
date, motif et payload (US-07).

## 8. Sécurité (ENF-01)

- TLS 1.2 minimum (1.3 de préférence) ; SSL/TLS 1.0/1.1 interdits.
- **Un certificat par capteur**, CN = `sensorId` = client-id MQTT.
- ACL Mosquitto par client :

  ```
  pattern write v1/+/telemetry/%c
  pattern write v1/+/status/%c
  user ingestion
  topic read v1/+/telemetry/#
  topic read v1/+/status/#
  ```

  ⇒ un capteur ne peut publier que sur ses propres topics ; la détection ne
  fait que lire ; le dashboard n'a aucun accès MQTT.
- Repli : identifiant + mot de passe, toujours sous TLS.
- Certificats et identifiants **jamais dans le dépôt** (générés par script,
  exclus par `.gitignore`).

## 9. Mode dégradé et observabilité (EF-12, US-06)

- Le statut des capteurs est retained + Last Will ⇒ l'état est connu même
  après un redémarrage du consommateur.
- Si le broker tombe ou que les données deviennent non fraîches, l'interface
  affiche « **perte d'observabilité** » en quelques secondes : aucune ancienne
  valeur n'est présentée comme actuelle.
- Plusieurs capteurs voisins silencieux en même temps = panne de
  communication, pas une fuite (US-05).

## 10. Reproductibilité et versioning

- `schemaVersion` dans chaque message ; ce document et le modèle Pydantic sont
  versionnés dans le dépôt (ENF-02).
- Évolution compatible (nouvelle grandeur) : version mineure ; rupture :
  préfixe `v2/…` et double publication pendant la migration.
- La graine du scénario vit dans la configuration du simulateur, pas dans
  le message (ajout d'un `scenarioId` envisagé — Q2).

## 11. Traçabilité vers les exigences

| Exigence / US | Couvert par |
|---|---|
| EF-03 (99 % horodatés sur 1 h) | §6 |
| EF-10 (last will, heartbeat, fraîcheur) | §3 + §6 |
| EF-11 (contrôles avant analyse) | §7 |
| EF-12 / US-06 (perte d'observabilité) | §9 |
| ENF-01 (TLS, certificats, ACL) | §8 |
| ENF-02 (formats versionnés) | §10 |
| ENF-03 (coupure < 2 pas) | §6 |
| ENF-05 (segmentation) | §2 + §8 |
| US-05 (voisins muets ≠ fuite) | §9 |
| US-07 (refus journalisé) | §7 + §8 |

## 12. Questions ouvertes (à trancher en review DATA/ML)

1. **Q1 — Unités** : valider les unités exactes renvoyées par EPyT-Flow
   (proposition : `m`, `L/s`, `m`) et harmoniser le glossaire (ex. « 3,2 bar »).
2. **Q2 — Traçabilité** : ajouter un champ `scenarioId` au message (EF-13) ?
3. **Q3 — Nommage** : conventions `Pxx` / `Dxx` / `NIV-R1` vs certificats ?
4. **Q4 — Période** : 10 s convient-il aux profils de consommation EPyT-Flow ?