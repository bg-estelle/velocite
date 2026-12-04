# Journal des versions de VéloCité

Une section par version, la plus récente en haut. Numérotation `MAJEUR.MINEUR.CORRECTIF` :

- MAJEUR : l'API change de façon incompatible (un champ renommé, supprimé…) ;
- MINEUR : nouveauté compatible (nouveau réglage du modèle, nouveau champ facultatif) ;
- CORRECTIF : correction sans changement visible pour les utilisateurs.

## 1.0.0 — 4 décembre 2026 — première version livrée

Le prototype corrigé (étapes 1 à 6 du TP).

- Modèle : RandomForest, 200 arbres, profondeur maximale 8, graine 42.
- Métriques sur le jeu de test (269 relevés) : **ROC AUC 0,8588**, **F1 0,5874**, accuracy 0,7807.
  Seuils de la porte de qualité : ROC AUC ≥ 0,80, F1 ≥ 0,50.
- Reproductible : graines dans `params.yaml`, versions épinglées, empreinte md5 des données,
  `run.sh`. Deux exécutions donnent le même `metrics.json`, sous Windows comme dans la CI.
- Tests pytest : données, porte de qualité, modèle, API (38 tests).
- CI GitHub Actions : `./run.sh` puis `pytest` à chaque push et à chaque pull request.
- API : entrées validées (`"meteo": "neige"` ou `"heure": 25` → 422), `GET /health` renvoie la
  version.
- Image Docker `velocite:1.0.0` (`python:3.12-slim`), `compose.yaml` avec healthcheck.
