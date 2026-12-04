# VéloCité : la station de vélos de l'Accor Arena sera-t-elle vide dans l'heure ?

TP maison du cours MLOps (aivancity, PGE3), **en binôme**. **Version de départ** : le prototype
d'un data scientist, qui « marche sur son PC ». À vous d'en faire un service
reproductible, testé, intégré en continu, conteneurisé et livré en **deux versions** (consignes :
`tp-maison-velocite.html`). À rendre le **dimanche 6 décembre 2026 à 23h59**, sur Blackboard : le **projet en ZIP** + le lien du **dépôt GitHub public**.
![CI](https://github.com/bg-estelle/velocite/actions/workflows/ci.yml/badge.svg)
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
app/main.py                API FastAPI (/health, /predict)
tests/                     tests pytest : données, qualité, modèle, API
```

## Installation (Python 3.12)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows (Git Bash) : source .venv/Scripts/activate
pip install -r requirements.txt    # versions épinglées avec ==
```

L'empreinte md5 est contrôlée en Python (`hashlib`) : cela marche aussi sur Mac, où
`md5sum` n'existe pas, et dans la CI.

## Utilisation (toujours depuis la racine du projet)

```bash
./run.sh                           # données (md5) -> prepare -> train -> evaluate -> porte de qualité
pytest                             # tests des données, de la qualité, du modèle et de l'API
python src/predict.py data/raw/releves.csv
uvicorn app.main:app --port 8000   # puis http://127.0.0.1:8000/docs
```

Exemple : sortie de concert, un mardi soir de pluie, 3 vélos restants :

```bash
curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
```

## Reproductibilité

Deux `./run.sh` de suite donnent exactement le même `metrics.json`, et `git status` reste
propre :

```json
{"accuracy": 0.7807, "f1": 0.5874, "roc_auc": 0.8588}
```

## Seuils de qualité (`params.yaml`)

`run.sh` s'arrête (code de sortie 1) si le modèle est sous l'un de ces seuils.

| Seuil | Valeur | Pourquoi |
|---|---|---|
| `roc_auc_min` | 0.80 | Un modèle au hasard a 0,5. À 0,80, le modèle classe correctement 4 paires « vide / pas vide » sur 5. Le modèle actuel est à 0,859 ; changer la graine ne le fait varier que d'environ 0,01 : la marge est suffisante. |
| `f1_min` | 0.50 | La station est vide dans l'heure dans 20 % des cas. Prédire « vide » à chaque heure (envoyer un camion en permanence) donne déjà F1 = 0,334. On exige nettement mieux. Le modèle actuel est à 0,587. |

Tous les réglages raisonnables de `max_depth` (3 à 12) et `n_estimators` (100 à 400) passent
ces seuils : la porte refuse un modèle cassé, pas une évolution normale.

## Défauts trouvés

| Défaut | Cause | Correction |
|---|---|---|
| Deux exécutions donnent des métriques différentes (ROC AUC 0,9036 puis 0,8953) | `train_test_split` sans `random_state` : un découpage différent à chaque fois | `random_state=params["seed"]` dans `src/prepare.py` |
| Idem (deuxième cause) | `RandomForestClassifier` sans `random_state` : une forêt différente à chaque fois | `random_state=params["seed"]` dans `src/train.py` |
| L'installation changera dans six mois | `requirements.txt` sans versions : `pip` prend la dernière (pandas 3.1.2 est même bloquée par Windows sur un poste) | Versions épinglées avec `==`, Python 3.12 (`.python-version`) |
| Rien ne garantit que les données sont celles attendues | Aucune empreinte des données | `data/raw/empreintes.md5` + `src/verifier_donnees.py` (hashlib), première étape de `run.sh` |
| Empreinte md5 différente entre Windows et Linux | Git convertit les fins de ligne en CRLF sous Windows | `.gitattributes` : LF partout |
| Pas de commande unique pour tout relancer | Les étapes se lancent à la main, dans le bon ordre | `run.sh` avec `set -e` |
| Rien n'empêche de livrer un modèle moins bon | Aucun seuil, aucun contrôle | Seuils dans `params.yaml`, `src/verifier_qualite.py` appelé par `run.sh` |
| Pas de tests des données, de la qualité ni de l'API | `test_api.py` n'était qu'un squelette | `tests/test_donnees.py`, `test_qualite.py`, `test_modele.py`, `test_api.py` complété |
