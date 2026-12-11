# WG-21 — Simulation du fonctionnement normal du réseau

## 1. Objectif

L'objectif du WG-21 est de simuler le fonctionnement normal du réseau hydraulique pendant sept jours, en prenant en compte une consommation journalière variable et un bruit de mesure paramétrable.

Cette simulation s'appuie sur le réseau et les capteurs virtuels définis dans le WG-20.

## 2. Profil de consommation

Un profil journalier de 24 coefficients horaires a été ajouté au réseau hydraulique.

La consommation varie selon les périodes de la journée :

- Faible consommation pendant la nuit.
- Augmentation de la consommation le matin.
- Consommation modérée pendant la journée.
- Pic de consommation en soirée.

Ce profil est répété pendant les sept jours de simulation.

Le débit principal varie entre 3 et 18 L/s.

## 3. Paramètres de simulation

| Paramètre | Valeur |
|---|---|
| Outil de simulation | EPyT-Flow |
| Durée | 7 jours |
| Intervalle de mesure | 5 minutes |
| Capteurs de pression | 5 |
| Capteurs de débit | 5 |
| Capteur de niveau | 1 |
| Nombre d'instants de mesure | 2 017 |
| Graine aléatoire | 42 |

## 4. Bruit de mesure

Un bruit gaussien est ajouté aux valeurs hydrauliques afin de reproduire les petites imprécisions des capteurs réels.

| Type de capteur | Moyenne | Écart-type |
|---|---:|---:|
| Pression | 0 | 0,10 mCE |
| Débit | 0 | 0,05 L/s |
| Niveau | 0 | 0,01 m |

Les paramètres sont modifiables dans le fichier `config/wg21_config.json`.

Le bruit peut être activé ou désactivé sans modifier le code Python. Les valeurs hydrauliques de référence sont conservées séparément des mesures bruitées.

## 5. Bornes normales

| Capteur | Minimum | Maximum | Unité |
|---|---:|---:|---|
| PRES-01 | 34 | 41 | mCE |
| PRES-02 | 31 | 39 | mCE |
| PRES-03 | 26 | 36 | mCE |
| PRES-04 | 32 | 40 | mCE |
| PRES-05 | 27 | 37 | mCE |
| FLOW-01 | 2,7 | 18,3 | L/s |
| FLOW-02 | 1,2 | 9,3 | L/s |
| FLOW-03 | 0,6 | 5,7 | L/s |
| FLOW-04 | 1,2 | 9,3 | L/s |
| FLOW-05 | 0,6 | 5,7 | L/s |
| LEVEL-01 | 5 | 10,1 | m |

Ces bornes ont été définies à partir des résultats hydrauliques de référence, avec une marge permettant de prendre en compte le bruit de mesure.

## 6. Résultats et validation

| Indicateur | Résultat |
|---|---:|
| Durée simulée | 7 jours |
| Nombre total de mesures | 22 187 |
| Mesures hors bornes | 0 |
| Taux de conformité | 100 % |
| Niveau initial du réservoir | 10 m |
| Niveau final du réservoir | 5,127 m |

Les tests hydrauliques confirment la cohérence des pressions, des débits et du niveau d'eau.

Les onze capteurs restent dans leurs bornes normales pendant les sept jours simulés.

## 7. Fichiers produits

- `networks/wg21_network.inp` : réseau hydraulique avec consommation variable.
- `config/wg21_config.json` : configuration du bruit et des bornes normales.
- `notebooks/WG21_normal_operation.ipynb` : simulation, visualisation et validation.
- `results/wg21_results.csv` : mesures bruitées des onze capteurs.

## 8. Limites

Le réseau est fictif et le réservoir n'est pas réalimenté pendant la simulation. Les paramètres du bruit et les bornes normales sont des hypothèses de modélisation propres à ce scénario.

La validation concerne la simulation réalisée avec la configuration et la graine aléatoire utilisées.

Aucune fuite, panne de communication ou défaillance de capteur n'est introduite dans cette partie.

## 9. Conclusion

La simulation du fonctionnement normal du réseau sur sept jours a été réalisée avec succès.

La consommation journalière variable, le bruit paramétrable et le respect des bornes normales répondent aux critères d'acceptation du WG-21.