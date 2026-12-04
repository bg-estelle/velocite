# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

![CI](https://github.com/bg-estelle/velocite/actions/workflows/ci.yml/badge.svg)

TP maison du cours MLOps (aivancity, PGE3), en binôme : **Estelle Baya** et **Arthur Peyronnet**.
Le prototype d'un data scientist, qui « marchait sur son PC », devenu un service versionné,
reproductible, testé, vérifié par une CI, conteneurisé et livré en deux versions.

Dépôt : <https://github.com/bg-estelle/velocite>

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle
s'occupe d'une station bien réelle : celle de **Paris-Bercy, devant l'Accor Arena**
(12e). À la sortie d'un concert, des centaines de spectateurs cherchent un vélo
en même temps ; le week-end, Bercy Village et le parc de Bercy attirent du monde.
L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).

- **Réel** : dates, vacances de la Toussaint (zone C), 1er et 11 Novembre, programmation
  de l'Accor Arena (relevée sur des billetteries en ligne, une date a pu changer),
  météo heure par heure à Bercy (`meteo_bercy.csv`, Open-Meteo, licence CC BY 4.0).
- **Simulé** : le nombre de vélos et la cible. Ce ne sont **pas** des données d'un
  opérateur de vélos. Le script `src/generer_donnees.py` les recrée à l'identique.

| Colonne | Signification |
|---|---|
| `date_heure` | date et heure du relevé (heure de Paris) |
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires` | 1 pendant les vacances de la Toussaint |
| `jour_ferie` | 1 le 1er et le 11 novembre |
| `meteo` | `soleil`, `nuageux` ou `pluie` (vraie météo de l'heure) |
| `temperature` | température de l'heure, en °C (Open-Meteo) |
| `velos_dispo` | vélos présents au moment du relevé (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` (de 18 h à 23 h les soirs d'événement) |
| `evenement_nom` | nom de l'artiste ou du spectacle (vide sinon) |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Tout relancer depuis un poste neuf

Prérequis : Git, Python 3.12, Docker (ou GitHub Codespaces). Sous Windows, utiliser **Git Bash**
(`run.sh` est un script bash).

```bash
git clone https://github.com/bg-estelle/velocite.git
cd velocite
python -m venv .venv
source .venv/bin/activate          # Windows (Git Bash) : source .venv/Scripts/activate
pip install -r requirements.txt    # versions épinglées avec ==
./run.sh                           # données (md5) -> prepare -> train -> evaluate -> porte de qualité
pytest                             # 38 tests : données, qualité, modèle, API
VERSION=$(cat VERSION) docker compose up -d --build
docker compose ps                  # STATUS : healthy
curl http://127.0.0.1:8000/health
docker compose down
```

Sans Docker : `uvicorn app.main:app --port 8000`, puis <http://127.0.0.1:8000/docs>.
Prédictions sur un fichier : `python src/predict.py data/raw/releves.csv`.

## Structure

```
data/raw/releves.csv       données (cible incluse)
data/raw/meteo_bercy.csv   vraie météo horaire à Bercy
data/raw/empreintes.md5    empreintes md5 des données brutes
params.yaml                paramètres (graines, réglages du modèle, seuils de qualité)
run.sh                     toute la chaîne en une commande
src/generer_donnees.py     recrée releves.csv (déjà fait)
src/verifier_donnees.py    contrôle des empreintes md5 (hashlib)
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            évaluation -> metrics.json
src/verifier_qualite.py    porte de qualité : refuse le modèle sous les seuils
src/predict.py             prédiction sur un CSV
app/main.py                API FastAPI (/health, /predict), entrées validées
tests/                     tests pytest : données, qualité, modèle, API
.github/workflows/ci.yml   intégration continue (GitHub Actions)
.github/workflows/publier-image.yml   publication de l'image sur GHCR (étiquettes v*)
.github/dependabot.yml     surveillance des dépendances
Dockerfile, compose.yaml   image python:3.12-slim et service avec healthcheck
VERSION, CHANGELOG.md      version livrée et journal des versions
```

## Reproductibilité

Deux `./run.sh` de suite donnent exactement le même `metrics.json`, et `git status` reste
propre. On obtient les mêmes métriques sur nos deux PC Windows et dans la CI sous Linux
(v1.0.0 : `{"accuracy": 0.7807, "f1": 0.5874, "roc_auc": 0.8588}`). Version actuelle, v1.1.0 :

```json
{"accuracy": 0.7658, "f1": 0.5882, "roc_auc": 0.8628}
```

Ce qui le garantit : les graines (`seed`) lues dans `params.yaml`, les versions épinglées
(`==`), l'empreinte md5 des données contrôlée en Python (`hashlib`, qui marche aussi sur Mac et
dans la CI) et les fins de ligne LF imposées par `.gitattributes`.

## Seuils de qualité (`params.yaml`)

`run.sh` s'arrête (code de sortie 1) si le modèle est sous l'un de ces seuils.

| Seuil | Valeur | Pourquoi |
|---|---|---|
| `roc_auc_min` | 0.80 | Un modèle au hasard a 0,5. À 0,80, le modèle classe correctement 4 paires « vide / pas vide » sur 5. Le modèle de la v1.0.0 est à 0,859 (0,863 en v1.1.0) ; changer la graine ne le fait varier que d'environ 0,01 : la marge est suffisante. |
| `f1_min` | 0.50 | La station est vide dans l'heure dans 20 % des cas. Prédire « vide » à chaque heure (envoyer un camion en permanence) donne déjà F1 = 0,334. On exige nettement mieux. Le modèle de la v1.0.0 est à 0,587 (0,588 en v1.1.0). |

Tous les réglages raisonnables de `max_depth` (3 à 12) et `n_estimators` (100 à 400) passent
ces seuils : la porte refuse un modèle cassé, pas une évolution normale.

## Intégration continue

Le workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) lance `./run.sh` puis
`pytest` à chaque push sur `main` et à chaque pull request, sur une machine Ubuntu neuve
avec Python 3.12. Le badge en haut de cette page affiche le résultat du dernier passage sur
`main` ; l'historique est dans l'onglet [Actions](https://github.com/bg-estelle/velocite/actions).

## Docker

Sorties relevées avec la version actuelle (1.1.0) :

```
$ VERSION=$(cat VERSION) docker compose up -d --build
$ docker compose ps
NAME                 IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
kit-velocite-api-1   velocite:1.1.0   "uvicorn app.main:ap…"   api       9 seconds ago   Up 7 seconds (healthy)   0.0.0.0:8000->8000/tcp

$ curl http://127.0.0.1:8000/health
{"status":"ok","version":"1.1.0"}
```

Une sortie de concert, un mardi soir de pluie, 3 vélos restants :

```
$ curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.749,"vide_dans_1h":true,"version":"1.1.0"}
```

Le même relevé avec `"meteo": "neige"` est refusé (422, et non plus 500) :

```
$ curl -i -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
HTTP/1.1 422 Unprocessable Entity
date: Fri, 04 Dec 2026 11:35:48 GMT
server: uvicorn
content-length: 183
content-type: application/json

{"detail":[{"type":"literal_error","loc":["body","meteo"],"msg":"Input should be 'soleil', 'nuageux' or 'pluie'","input":"neige","ctx":{"expected":"'soleil', 'nuageux' or 'pluie'"}}]}
```

`"heure": 25` renvoie aussi 422.

## Versions

Voir [`CHANGELOG.md`](CHANGELOG.md). Chaque version a une étiquette Git (`v1.0.0`, `v1.1.0`) et
une image Docker du même numéro (`velocite:1.0.0`, `velocite:1.1.0`), et `/health` dit quelle
version répond.

| Version | Changement | ROC AUC | F1 | Rappel |
|---|---|---:|---:|---:|
| 1.0.0 | projet corrigé, `max_depth: 8` | 0,8588 | 0,5874 | 42 / 54 |
| 1.1.0 | `max_depth: 4` (un seul réglage changé) | 0,8628 | 0,5882 | 45 / 54 |

**La v1.1.0 est-elle meilleure ?** Oui, légèrement : ROC AUC et F1 en hausse, 3 stations vides
de plus détectées sur 54, et des arbres moins profonds qui collent moins aux données
d'entraînement (ROC AUC d'entraînement 0,936 contre 0,989). L'écart reste du même ordre que la
variation due à la graine (environ 0,01), mais il se retrouve en moyenne sur 5 graines.
**La garderiez-vous en service ?** Oui : pour VéloCité, rater une station vide coûte plus cher
qu'envoyer un camion pour rien, et la 1.1.0 rate moins de stations vides (9 au lieu de 12) au
prix de 7 fausses alertes de plus sur 269 heures. La 1.0.0 reste prête pour un retour arrière.

### Passer de la 1.1.0 à la 1.0.0 (retour arrière)

```
$ docker run -d --name velocite -p 8000:8000 velocite:1.1.0
$ curl http://127.0.0.1:8000/health
{"status":"ok","version":"1.1.0"}
$ curl -X POST http://127.0.0.1:8000/predict ...      (sortie de concert)
{"risque":0.749,"vide_dans_1h":true,"version":"1.1.0"}

$ docker rm -f velocite
$ docker run -d --name velocite -p 8000:8000 velocite:1.0.0
$ curl http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}
$ curl -X POST http://127.0.0.1:8000/predict ...      (sortie de concert)
{"risque":0.74,"vide_dans_1h":true,"version":"1.0.0"}
```

Pour reconstruire une version précise à partir de son étiquette :

```bash
git switch --detach v1.0.0
./run.sh
docker build -t velocite:1.0.0 .
```

## Bonus (hors programme)

| Bonus | À quoi il sert | Preuve |
|---|---|---|
| Image non-root | Le service tourne sous un utilisateur sans droits d'administration (`USER velocite` dans le `Dockerfile`) : si l'API était compromise, l'attaquant ne pourrait ni installer ni modifier le système du conteneur. | `docker compose exec api whoami` affiche `velocite` (voir ci-dessous) |
| Dependabot | [`.github/dependabot.yml`](.github/dependabot.yml) surveille chaque semaine `requirements.txt` et les actions GitHub, et ouvre une pull request quand une mise à jour (ou un correctif de sécurité) existe ; la CI la vérifie avant fusion. | Onglet *Insights › Dependency graph › Dependabot* du dépôt |
| Publication sur GHCR | [`.github/workflows/publier-image.yml`](.github/workflows/publier-image.yml) construit l'image à chaque étiquette `v*` et la publie sur GitHub Container Registry, avec le seul jeton automatique `GITHUB_TOKEN` : on récupère une version sans la reconstruire. | Onglet *Packages* du dépôt : `ghcr.io/bg-estelle/velocite:1.1.0` |

```
$ docker compose exec api whoami
velocite
$ docker compose exec api id
uid=1000(velocite) gid=1000(velocite) groups=1000(velocite)
```

Récupérer l'image publiée, sans rien reconstruire :

```bash
docker pull ghcr.io/bg-estelle/velocite:1.1.0
docker run --rm -p 8000:8000 ghcr.io/bg-estelle/velocite:1.1.0
```

## Défauts trouvés

### Reproductibilité, tests et qualité (Estelle)

| Défaut | Cause | Correction |
|---|---|---|
| Deux exécutions donnent des métriques différentes (ROC AUC 0,9036 puis 0,8953) | `train_test_split` sans `random_state` : un découpage différent à chaque fois | `random_state=params["seed"]` dans `src/prepare.py` |
| Idem (deuxième cause) | `RandomForestClassifier` sans `random_state` : une forêt différente à chaque fois | `random_state=params["seed"]` dans `src/train.py` |
| L'installation changera dans six mois | `requirements.txt` sans versions : `pip` prend la dernière (pandas 3.1.2 est même bloquée par Windows sur un poste) | Versions épinglées avec `==`, Python 3.12 (`.python-version`) |
| Rien ne garantit que les données sont celles attendues | Aucune empreinte des données | `data/raw/empreintes.md5` + `src/verifier_donnees.py` (hashlib), première étape de `run.sh` |
| Empreinte md5 différente entre Windows et Linux (vu sur le clone neuf d'Arthur) | `meteo_bercy.csv` est livré en CRLF et Git for Windows convertit les fins de ligne en CRLF | `.gitattributes` : LF partout ; empreinte calculée sur la version LF |
| Pas de commande unique pour tout relancer | Les étapes se lancent à la main, dans le bon ordre | `run.sh` avec `set -e` |
| Rien n'empêche de livrer un modèle moins bon | Aucun seuil, aucun contrôle | Seuils dans `params.yaml`, `src/verifier_qualite.py` appelé par `run.sh` |
| Pas de tests des données, de la qualité ni de l'API | `test_api.py` n'était qu'un squelette | `tests/test_donnees.py`, `test_qualite.py`, `test_modele.py`, `test_api.py` complété |

### API et mise en service (Arthur)

| Défaut | Cause | Correction |
|---|---|---|
| `"meteo": "neige"` renvoie une erreur 500 | `meteo: str` accepte tout, puis `KeyError` dans `preparer` | `Literal["soleil", "nuageux", "pluie"]` dans `Releve` : 422 |
| `"heure": 25`, vélos négatifs, indicateurs à 2 ou champ inconnu acceptés (200) | Aucune contrainte sur les champs | `Field(ge=..., le=...)`, `Literal[0, 1]`, `extra="forbid"` : 422 |
| On ne sait pas quelle version répond | `/health` sans version | Fichier `VERSION`, lu par l'API et renvoyé par `/health` et `/predict` |
| L'API casse si on la lance depuis un autre dossier (et dans Docker) | Chemins relatifs au dossier courant | Chemins calculés depuis `__file__` |
| Rien ne vérifie automatiquement chaque changement | Pas d'intégration continue | Workflow GitHub Actions et badge |
| Le service ne se lance pas pareil partout | Pas d'image, pas de configuration de service | `Dockerfile` (`python:3.12-slim`), `compose.yaml` avec healthcheck |
