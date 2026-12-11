# API FastAPI (WG-69)

Adresse : http://localhost:8000 · Doc interactive : http://localhost:8000/docs

| Route | Ce qu'elle fait |
|---|---|
| `GET /health` | Dit si l'API et la base répondent |
| `GET /sensors` | Liste les 11 capteurs avec leur dernière valeur |
| `GET /sensors/{sensor_id}/measurements` | Renvoie les dernières mesures reçues d'un capteur, dans l'ordre d'arrivée (`?limit=100` par défaut). Erreur 404 si le capteur n'existe pas |
| `WS /ws/measurements` | Envoie chaque nouvelle mesure en direct. Filtre optionnel : `?sensors=PRES-01,FLOW-01` |

Les mesures suivent le format du README (« Conventions de valeurs »).
