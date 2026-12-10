WATER-GUARD — Simulation hydraulique

Objectif

Ce module permet de simuler un réseau de distribution d'eau fictif avec EPyT-Flow. Il constitue la base de la génération des données nécessaires à la détection des anomalies.

Environnement technique

Python 3.11

EPyT-Flow 0.17.5

NumPy

Matplotlib

Jupyter Notebook

Structure du module

networks/ : fichiers de définition du réseau hydraulique.

notebooks/ : notebooks de simulation et d'analyse.

requirements.txt : dépendances Python.

Installation

Depuis la racine du dépôt, sous Windows PowerShell :

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r simulation/requirements.txt

WG-13 — Première simulation hydraulique

Le réseau est composé d'un réservoir, de cinq jonctions et de cinq canalisations réparties en deux branches.

La simulation est réalisée sur 24 heures avec un pas de calcul et de mesure de 5 minutes.

Pour lancer la simulation, ouvrir le notebook notebooks/WG13_first_simulation.ipynb, sélectionner l'environnement Python du projet et exécuter toutes les cellules.

Résultats obtenus

289 instants de mesure par capteur.

5 capteurs de pression.

5 capteurs de débit.

Pressions comprises entre 34,14 et 39,87 mCE.

Débit principal de 10 L/s.

Conservation du débit vérifiée.

Les courbes sont constantes, car la consommation ne varie pas encore et aucune anomalie n'est introduite.

Des tests de validation sont intégrés au notebook.

Prochaines étapes

WG-20 : placement et documentation des capteurs virtuels de pression, de débit et de niveau.

WG-21 : simulation du régime normal sur sept jours avec variation de la demande et bruit de mesure paramétrable.



## WG-20 — Modélisation hydraulique et capteurs virtuels

### Objectif

Construire un réseau hydraulique fictif équipé de capteurs virtuels de pression, de débit et de niveau.

### Fichiers

| Fichier | Description |
|---|---|
| `networks/wg20_network.inp` | Modèle hydraulique EPANET |
| `notebooks/WG20_network_sensors.ipynb` | Simulation, visualisation et tests |
| `config/sensors.json` | Catalogue des capteurs virtuels |
| `docs/network_model.md` | Documentation des paramètres hydrauliques |

### Caractéristiques du réseau

- 1 réservoir de stockage cylindrique.
- 2 branches de distribution.
- 5 jonctions.
- 5 canalisations.
- 5 capteurs de pression.
- 5 capteurs de débit.
- 1 capteur de niveau.
- Intervalle d'échantillonnage : 300 secondes.

### Exécution

Ouvrir le notebook `WG20_network_sensors.ipynb` dans VS Code, sélectionner l'environnement Python 3.11 et exécuter toutes les cellules.

### Résultats obtenus

- Simulation hydraulique sur 24 heures.
- 289 instants de mesure par capteur.
- 3 179 valeurs produites.
- Débit principal constant de 10 L/s.
- Niveau initial du réservoir : 10 m.
- Niveau final du réservoir : 9,312 m.
- Visualisation des trois grandeurs hydrauliques.
- Représentation graphique du réseau et des capteurs.

### Limites actuelles

Le réservoir n'est pas réalimenté et la consommation reste constante. Les dimensions du réseau sont des hypothèses de simulation.

### Prochaine étape

WG-21 : simulation de sept jours de fonctionnement normal avec variations journalières de consommation et bruit de mesure paramétrable.



## WG-21 - Simulation du fonctionnement normal

Cette partie permet de simuler le réseau hydraulique
pendant sept jours avec une consommation journalière
variable et un bruit de mesure paramétrable.

### Fichiers

- `networks/wg21_network.inp`
- `config/wg21_config.json`
- `notebooks/WG21_normal_operation.ipynb`
- `results/wg21_results.csv`
- `docs/normal_operation.md`

### Exécution

Ouvrir le notebook `WG21_normal_operation.ipynb`
avec l'environnement Python du projet et exécuter
toutes les cellules.

Les paramètres du bruit et les bornes normales
sont modifiables dans `config/wg21_config.json`.

### Résultats

- 7 jours de simulation.
- 11 capteurs virtuels.
- 22 187 mesures générées.
- 0 mesure hors bornes.
- 100 % de conformité pour le scénario simulé.