# Journal des versions de VéloCité

Une section par version, la plus récente en haut. Numérotation `MAJEUR.MINEUR.CORRECTIF` :

- MAJEUR : l'API change de façon incompatible (un champ renommé, supprimé…) ;
- MINEUR : nouveauté compatible (nouveau réglage du modèle, nouveau champ facultatif) ;
- CORRECTIF : correction sans changement visible pour les utilisateurs.

## 1.1.0 — 4 décembre 2026 — arbres moins profonds

Un seul réglage change dans `params.yaml` : `max_depth` passe de **8 à 4**. Le reste (données,
graines, seuils, API) est identique. La porte de qualité accepte la nouvelle version.

| Métrique (jeu de test, 269 relevés) | 1.0.0 (`max_depth: 8`) | 1.1.0 (`max_depth: 4`) | Écart |
|---|---:|---:|---:|
| ROC AUC | 0,8588 | **0,8628** | +0,0040 |
| F1 | 0,5874 | **0,5882** | +0,0008 |
| Accuracy | **0,7807** | 0,7658 | −0,0149 |
| Rappel (stations vides détectées) | 0,778 (42 / 54) | **0,833 (45 / 54)** | +3 |
| Précision (alertes justifiées) | **0,472** | 0,455 | 7 fausses alertes de plus |
| ROC AUC sur l'entraînement | 0,989 | 0,936 | moins de sur-apprentissage |
| ROC AUC moyenne sur 5 graines | 0,8541 | **0,8590** | +0,0049 |

- Image Docker `velocite:1.1.0`. Retour à la version précédente : `velocite:1.0.0`.
- Outillage (sans effet sur le modèle) : l'image ne tourne plus en root (`USER velocite`),
  Dependabot surveille les dépendances, et chaque étiquette `v*` publie l'image sur
  `ghcr.io/bg-estelle/velocite`.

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
