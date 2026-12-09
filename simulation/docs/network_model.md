# WATER-GUARD — Modélisation hydraulique du réseau

**Ticket :** WG-20 · **Auteur :** Audrey-Larissa · **Version :** 1.0

## 1. Objectif

Un réseau hydraulique fictif équipé de capteurs virtuels de pression, de débit et de niveau. Il sert de base à la simulation du fonctionnement normal et, plus tard, à l'injection d'anomalies.

## 2. Réseau

Un réservoir T1, cinq jonctions (J0 à J4) et cinq canalisations (P0 à P4), sur deux branches :

- Branche A : T1 → J0 → J1 → J2.
- Branche B : J0 → J3 → J4.

La demande totale est de 10 L/s. Les paramètres complets (altitudes, longueurs, diamètres, rugosités) sont dans `wg20_network.inp`.

Le réservoir est un cylindre de 40 m de diamètre, rempli à 10 m au départ (minimum 2 m, maximum 12 m). Contrairement à WG-13, son niveau baisse avec la consommation. Ces dimensions sont des hypothèses de simulation, pas un réseau réel.

## 3. Configuration

- Moteur : EPyT-Flow 0.17.5, pertes de charge Hazen-Williams, demande imposée (DDA).
- Durée : 24 h, pas de 300 s, soit 289 instants de mesure.
- Unités : débit en L/s, pression en mH2O, niveau en m.

## 4. Capteurs virtuels

11 capteurs : 5 de pression (jonctions), 5 de débit (canalisations) et 1 de niveau (réservoir T1). Identifiants, unités et emplacements : `simulation/config/sensors.json`.

EPyT-Flow donne le volume du réservoir. Le niveau est ce volume divisé par la surface de sa section.

## 5. Résultats

La simulation donne 289 mesures pour chacun des 11 capteurs, soit 3 179 valeurs. Les débits restent constants, les pressions baissent légèrement avec le niveau du réservoir, et le niveau passe de 10 m à 9,312 m en 24 h. C'est le fonctionnement normal attendu.

## 6. Limites

- Réseau fictif et simplifié : réservoir non réalimenté, demandes constantes.
- Le modèle DDA impose les demandes, même quand la pression est faible.
- Variations journalières, bruit de mesure et simulation sur 7 jours : WG-21.
- Fuites, ruptures de communication et défauts de capteurs : tickets suivants.
