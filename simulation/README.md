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