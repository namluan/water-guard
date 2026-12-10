# Dashboard Next.js (WG-27)

Courbes des 11 capteurs en direct, groupées par grandeur (5 pressions, 5 débits, 1 niveau), lues uniquement via l'API FastAPI ([docs/api.md](../docs/api.md)). Les emplacements viennent de `simulation/config/sensors.json` (WG-20).

Deux onglets :

- **Capteurs en direct** (`/`) : une courbe par capteur, mise à jour par WebSocket. Réglages d'échelle au-dessus des courbes : fenêtre de temps (1 h, 6 h, 12 h, 24 h simulées) et axe vertical (zoom sur les valeurs ou depuis 0). Si le simulateur est relancé, la courbe repart de zéro au lieu de mélanger deux lancements.
- **Réseau et capteurs** (`/reseau`) : schéma du réseau WG-20 (réservoir, jonctions, canalisations) avec l'emplacement des 11 capteurs et leur dernière valeur (`GET /sensors`, toutes les 2 s).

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
