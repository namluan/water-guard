  # Scénario d'usage et plan de démonstration du POC
 
Ticket WG-31 | Responsable : Nam Luân (PM)
 
## Historique des versions
 
| Version | Date | Auteur |
| --- | --- | --- | --- |
| v0.1 | 08/12/2026 | Nam Luân |
 
## 1. Objectif de la démo
 
Montrer que des mesures simulées traversent toute la chaîne, du simulateur au tableau de bord : EPyT-Flow → MQTT Mosquitto → PostgreSQL → FastAPI → dashboard Next.js. Ce n'est pas le prototype final : c'est une des fonctionnalités du prototype final (cas d'usage CU-01 et CU-08 de l'analyse fonctionnelle).
 
## 2. Scénario d'usage
 
Un exploitant d'un petit service d'eau en régie ouvre le tableau de bord. Il voit les capteurs de pression, de débit et de niveau d'un réseau (un réservoir, deux branches) et suit leurs courbes en direct. Derrière, les mesures viennent d'un simulateur hydraulique et passent par un broker MQTT avant d'être stockées.
 
## 4. Déroulé pas à pas
 
| Étape | On fait | On doit voir | Qui présente |
| --- | --- | --- | --- |
| 1 | Lancer le projet avec une seule commande | Broker, base, API, tableau de bord et simulateur démarrent sans erreur | Ghislain |
| 2 | Montrer le réseau simulé : réservoir, deux branches, emplacement des capteurs | Un schéma ou une vue du réseau avec les capteurs placés | Audrey-Larissa |
| 3 | Montrer les messages qui arrivent sur le broker | Des messages au format défini, publiés à intervalle régulier | Mauranne |
| 4 | Interroger la base | Les mêmes mesures sont stockées avec leur horodatage et requêtables | Mauranne |
| 5 | Ouvrir le tableau de bord | Au moins 3 capteurs affichés, courbes qui se mettent à jour en direct | Ghislain |
| 6 | Cas négatif : envoyer un message mal formé | Le message est refusé et n'entre pas en base | Mauranne |
| 7 | Présenter la maquette des écrans d'alertes | Ce que l'exploitant verra quand la détection sera en place | Ghislain |
 
## 5. Ce que la démo ne montre pas
 
L'injection des trois anomalies, la détection et le MQTT sécurisé (TLS, certificats) sont prévus dans les sprints suivants (roadmap, S2 et S3). On le dit au début pour que le jury ne les attende pas.
