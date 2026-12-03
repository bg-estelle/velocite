"""Tests de l'API : santé, prédiction, refus des entrées invalides.

À lancer après ./run.sh : l'API charge models/model.pkl à son démarrage.
Lancer : pytest tests/test_api.py -v   (depuis la racine du projet)

DÉFAUT CONNU, corrigé dans la branche « docker » (app/main.py) : l'API accepte des valeurs
impossibles (« heure »: 25 -> 200) et plante sur une modalité inconnue (« neige » -> 500).
Les tests concernés sont marqués A_CORRIGER (xfail strict) : ils documentent le défaut.
Quand app/main.py valide ses entrées, ils passent, pytest le signale (XPASS -> échec) :
il faut alors retirer la marque A_CORRIGER, dans la même pull request que la correction.
"""
import pytest

# Un relevé valide : sortie de concert, mardi soir de pluie, 3 vélos restants.
# Pour fabriquer un cas invalide : RELEVE | {"meteo": "neige"}
RELEVE = {"heure": 22, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
          "meteo": "pluie", "temperature": 9.5, "velos_dispo": 3,
          "evenement_arena": "concert"}

A_CORRIGER = pytest.mark.xfail(strict=True,
                               reason="défaut connu : validation des entrées (branche docker)")


@pytest.fixture(scope="module")
def api():
    """Un faux client HTTP qui appelle l'API sans lancer uvicorn."""
    from fastapi.testclient import TestClient

    try:
        from app.main import app
    except FileNotFoundError:
        pytest.fail("models/model.pkl absent : lancez d'abord ./run.sh")
    # raise_server_exceptions=False : une erreur du serveur devient un code 500, comme en vrai
    return TestClient(app, raise_server_exceptions=False)


# --- Ce qui doit marcher ----------------------------------------------------------------

def test_health(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"


@A_CORRIGER
def test_health_donne_la_version(api):
    assert "version" in api.get("/health").json()


def test_predict(api):
    reponse = api.post("/predict", json=RELEVE)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert 0 <= corps["risque"] <= 1
    assert isinstance(corps["vide_dans_1h"], bool)


def test_sortie_de_concert_avec_peu_de_velos_annonce_une_station_vide(api):
    assert api.post("/predict", json=RELEVE).json()["vide_dans_1h"] is True


# --- Ce qui doit être refusé avec 422 (et jamais 500) ------------------------------------

@pytest.mark.parametrize("champ, valeur", [
    ("heure", "abc"),               # mauvais type
])
def test_refuse_un_type_invalide(api, champ, valeur):
    assert api.post("/predict", json=RELEVE | {champ: valeur}).status_code == 422


def test_refuse_un_champ_manquant(api):
    incomplet = {k: v for k, v in RELEVE.items() if k != "meteo"}
    assert api.post("/predict", json=incomplet).status_code == 422


@A_CORRIGER
def test_refuse_une_meteo_inconnue(api):
    assert api.post("/predict", json=RELEVE | {"meteo": "neige"}).status_code == 422


@A_CORRIGER
@pytest.mark.parametrize("champ, valeur", [
    ("heure", 25),                         # une journée a 24 heures (0 à 23)
    ("heure", -1),
    ("jour_semaine", "jeudii"),            # faute de frappe -> aujourd'hui erreur 500
    ("evenement_arena", "match"),          # modalité inconnue -> aujourd'hui erreur 500
    ("velos_dispo", -2),                   # impossible
    ("velos_dispo", 99),                   # la station a 35 bornes
    ("vacances_scolaires", 2),             # indicateur 0 ou 1
    ("jour_ferie", 3),
])
def test_refuse_une_valeur_hors_domaine(api, champ, valeur):
    assert api.post("/predict", json=RELEVE | {champ: valeur}).status_code == 422


@A_CORRIGER
def test_refuse_un_champ_inconnu(api):
    assert api.post("/predict", json=RELEVE | {"age": 40}).status_code == 422
