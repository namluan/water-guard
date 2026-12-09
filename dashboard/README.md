# Dashboard Next.js (WG-27)

Courbes de 3 capteurs en direct (`PRES-01`, `FLOW-01`, `LEVEL-01`), lues uniquement via l'API FastAPI ([docs/api.md](../docs/api.md)).

- Au chargement : historique de chaque capteur (`GET /sensors/{id}/measurements`).
- Ensuite : chaque nouvelle mesure arrive par le WebSocket `/ws/measurements` et s'ajoute à la courbe.
- Indicateur en haut à droite : « En direct », ou « Perte de connexion à l'API » (reconnexion automatique toutes les 3 s).

## Lancer

Avec toute la chaîne, depuis la racine : `docker compose up -d`, puis http://localhost:3000.

En développement, l'API devant tourner sur http://localhost:8000 :

```bash
cd dashboard
npm install
npm run dev
```

L'adresse de l'API se change avec la variable `NEXT_PUBLIC_API_URL` (par défaut `http://localhost:8000`).
