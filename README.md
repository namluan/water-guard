# WATER-GUARD

Détection d'anomalies (fuite, coupure de communication, mesure incohérente) sur un réseau d'eau simulé. Projet d'ingénieur EFREI (ING3), équipe WATER-GUARD.

## Chaîne du POC (bilan de mi-parcours)

Un capteur simulé traverse toute la chaîne :

EPyT-Flow (simulation) → MQTT Mosquitto → PostgreSQL → FastAPI → dashboard Next.js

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
