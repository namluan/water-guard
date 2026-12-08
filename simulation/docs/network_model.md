# WATER-GUARD — Modélisation hydraulique du réseau

**Ticket :** WG-20  
**Auteur :** Audrey-Larissa  
**Version :** 1.0

## 1. Objectif

L'objectif est de construire un réseau hydraulique fictif équipé de capteurs virtuels de pression, de débit et de niveau. Ce réseau servira de base à la simulation du fonctionnement normal et à l'injection future des anomalies.

## 2. Topologie du réseau

Le réseau est composé d'un réservoir de stockage, de cinq jonctions et de cinq canalisations réparties sur deux branches.

Le réservoir T1 alimente la jonction principale J0, qui distribue l'eau vers les deux branches.

- Branche A : J0 → J1 → J2.
- Branche B : J0 → J3 → J4.

## 3. Paramètres du réservoir

| Paramètre | Valeur |
|---|---:|
| Identifiant | T1 |
| Type | Tank EPANET |
| Altitude du fond | 40 m |
| Niveau initial | 10 m |
| Niveau minimal | 2 m |
| Niveau maximal | 12 m |
| Diamètre | 40 m |
| Volume initial | 12 566,37 m³ |
| Charge hydraulique initiale | 50 m |

Le réservoir est modélisé sous la forme d'un cylindre de section constante. Contrairement au réservoir à charge fixe utilisé dans le WG-13, son niveau varie en fonction de la consommation.

Les dimensions sont des hypothèses de simulation et ne correspondent pas à un réseau réel.

## 4. Paramètres des jonctions

| Jonction | Altitude (m) | Demande nominale (L/s) |
|---|---:|---:|
| J0 | 10 | 0 |
| J1 | 12 | 2 |
| J2 | 15 | 3 |
| J3 | 11 | 2 |
| J4 | 14 | 3 |

La demande totale nominale du réseau est de 10 L/s.

## 5. Paramètres des canalisations

| Canalisation | Origine | Destination | Longueur (m) | Diamètre (mm) | Rugosité H-W |
|---|---|---|---:|---:|---:|
| P0 | T1 | J0 | 200 | 200 | 130 |
| P1 | J0 | J1 | 300 | 150 | 130 |
| P2 | J1 | J2 | 250 | 100 | 130 |
| P3 | J0 | J3 | 300 | 150 | 130 |
| P4 | J3 | J4 | 250 | 100 | 130 |

Les canalisations sont ouvertes et les coefficients de pertes de charge singulières sont fixés à zéro.

## 6. Configuration hydraulique

| Paramètre | Valeur |
|---|---|
| Moteur de simulation | EPyT-Flow 0.17.5 |
| Unité de débit | L/s |
| Modèle de pertes de charge | Hazen-Williams |
| Modèle de demande | Demand Driven Analysis (DDA) |
| Durée de simulation | 24 heures |
| Pas hydraulique | 300 secondes |
| Intervalle d'échantillonnage | 300 secondes |
| Nombre d'instants de mesure | 289 |

## 7. Capteurs virtuels

Le réseau comporte 11 capteurs :

- 5 capteurs de pression placés sur les jonctions.
- 5 capteurs de débit placés sur les canalisations.
- 1 capteur de niveau placé sur le réservoir T1.

Les identifiants, les unités et les emplacements sont définis dans le fichier `simulation/config/sensors.json`.

EPyT-Flow fournit le volume du réservoir. Le niveau d'eau est obtenu en divisant ce volume par la surface de sa section cylindrique.

## 8. Résultats de la simulation

La simulation sur 24 heures produit 289 instants de mesure pour chacun des 11 capteurs, soit 3 179 valeurs.

Les débits restent constants, tandis que les pressions diminuent légèrement avec le niveau du réservoir.

Le niveau passe de 10 m à 9,312 m après 24 heures et reste dans les limites autorisées.

Ce comportement correspond au fonctionnement normal du réseau dans la configuration retenue.

## 9. Limites et perspectives

Le réseau est fictif et simplifié. Le réservoir n'est pas réalimenté et les demandes en eau sont constantes.

Le modèle DDA impose les demandes nominales et ne représente pas une réduction de la consommation liée à une pression insuffisante.

Les variations journalières de consommation, le bruit paramétrable et la simulation sur sept jours seront intégrés dans le WG-21.

Les fuites, les ruptures de communication et les défauts de capteurs seront étudiés dans les tickets suivants.