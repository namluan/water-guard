# WATER-GUARD

Détection d'anomalies (fuite, coupure de communication, mesure incohérente) sur un réseau d'eau simulé. Projet d'ingénieur EFREI (ING3), équipe WATER-GUARD.

## Chaîne du POC (bilan de mi-parcours)

Un capteur simulé traverse toute la chaîne :

EPyT-Flow (simulation) → MQTT Mosquitto → PostgreSQL → FastAPI → dashboard Next.js

## Conventions de valeurs

Une seule écriture par valeur, dans tout le projet (simulation, MQTT, base, API, dashboard). On reprend les unités de la simulation : aucune conversion.

| Grandeur (`quantity`) | Unité (`unit`) | Capteurs (`sensor_id`) |
| --- | --- | --- |
| `pressure` | `mH2O` (mètres d'eau, = mCE) | `PRES-01` à `PRES-05` |
| `flow` | `L/s` | `FLOW-01` à `FLOW-05` |
| `level` | `m` | `LEVEL-01` |

- **Noms :** seul le `sensor_id` circule. Les noms EPANET (`J0`, `P0`) restent dans la simulation. La correspondance est dans `simulation/config/sensors.json`.
- **Qualité (`quality`) :** `GOOD`, `UNCERTAIN` ou `BAD` (`value` vaut `null` si `BAD`).
- **Date (`measurement_date`) :** temps simulé, en UTC avec `Z` (ex. `2026-01-05T08:15:00Z`).
- **`sequence` :** compteur par capteur, +1 par message, repart à 0 à chaque nouvelle `session`.
- **Jamais :** bar, mbar, m³/h, `pression`, `good`, `J0` dans un message.

## Lancer le projet

Prérequis : Docker Desktop démarré.

```bash
cp .env.example .env      # une seule fois, puis choisir un mot de passe dans .env
docker compose up -d      # démarre toute la chaîne
docker compose ps         # vérifie que tout est « Up »
```

Sous Windows PowerShell, remplacer `cp` par `Copy-Item`.

| Service | Rôle | Adresse locale |
|---|---|---|
| `mosquitto` | Broker MQTT | `localhost:1883` |
| `postgres` | Base de données (tables `measurements` et `rejected_messages` créées au premier démarrage) | `localhost:5432` |
| `ingestion` | Abonné MQTT : contrôle chaque message, l'écrit en base ou le refuse (voir [ingestion/ingestion.md](ingestion/ingestion.md)) | — |
| `simulator` | Capteurs virtuels : rejouent la simulation et publient les mesures en MQTT (voir [simulator/README.md](simulator/README.md)) | — |
| `api` | API FastAPI (voir [docs/api.md](docs/api.md)) | http://localhost:8000/docs |
| `dashboard` | Dashboard Next.js : courbes des capteurs en direct | http://localhost:3000 |

Après une modification du code (API, dashboard, ingestion, simulateur) : `docker compose up -d --build`.

Arrêter : `docker compose down`. Repartir d'une base vide : `docker compose down -v`.

## Organisation

- Les tâches sont des tickets du GitHub Project : https://github.com/users/namluan/projects/1
- Un ticket = une personne responsable, une échéance, un critère d'acceptation.
- La documentation du projet (cahier des charges, états de l'art, roadmap) est dans Notion.

## Marche à suivre Git

1. Prendre un ticket qui t'est assigné et le passer en « En cours » dans le GitHub Project.
2. Ne jamais pousser directement sur `main` : elle doit toujours être démontrable.
3. Créer une branche par ticket, avec le numéro du ticket au début : `WG-24-ingestion-mqtt`.
4. Commiter avec le numéro du ticket au début du message : `WG-24 ajoute l'abonné MQTT`.
5. Ouvrir une pull request vers `main` avec `Closes #<numéro de l'issue>` dans la description, pour fermer le ticket automatiquement.
6. Demander la relecture à ton binôme (voir ci-dessous). Le ticket passe en « Terminé » quand le critère d'acceptation est vérifié par quelqu'un d'autre que l'auteur.
7. Un blocage se signale le jour même sur Discord (ce qui bloque, qui peut aider) et le ticket passe en « Bloqué ».

### Binômes de relecture

- Théo ↔ Roland-Landry
- Nam Luân ↔ Audrey-Larissa
- Ghislain ↔ Mauranne

### Definition of Done

- Le critère d'acceptation du ticket est rempli et montré.
- Le code passe l'intégration continue et a été relu par une autre personne.
- La documentation utile est à jour (README, page Notion ou section du rapport).
- L'auteur peut l'expliquer en 2 minutes.

### Secrets

Aucun mot de passe ni clé dans le dépôt. Les identifiants vont dans un fichier `.env` ignoré par Git.

LEXIQUE

| Code | Veut dire |
| --- | --- |
| WG-n | Ticket n (= issue GitHub #n) |
| #n | Numéro d'une issue ou d'une PR GitHub |
| EF-nn | Exigence fonctionnelle : ce que le système fait |
| ENF-nn | Exigence non fonctionnelle : sécurité, rapidité, installation, doc |
| US-nn | User story : un besoin côté utilisateur |
| P0 / P1 / P2 | Priorité : indispensable / important / si le temps |
| S1 à S4 | Sprints du board GitHub |
| PM, SIM, DATA, ML, CYB, DASH | Rôles : chef de projet, simulation, données, apprentissage, cybersécurité, dashboard |
| POC | Chaîne minimale qui marche de bout en bout |
| MQTT | Capteurs publient, un broker distribue, d'autres s'abonnent |
| TLS / ACL | Chiffrement / droits par topic |
| F1 | Qualité d'une classification (alertes manquées et fausses alertes) |
| Pas | Un instant de mesure = 5 min simulées |
| mH2O, L/s, m | Unités : pression, débit, niveau |
