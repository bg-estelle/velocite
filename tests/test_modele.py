"""Tests du modèle entraîné : des comportements que le métier attend. À lancer après ./run.sh."""
import pickle

import pandas as pd
import pytest

from predict import preparer


@pytest.fixture(scope="module")
def modele():
    try:
        return pickle.load(open("models/model.pkl", "rb"))
    except FileNotFoundError:
        pytest.fail("models/model.pkl absent : lancez d'abord ./run.sh")


def risque(modele, **modifs):
    """Risque prédit pour un relevé moyen (mercredi 15 h, nuageux), modifié par modifs."""
    base = {"heure": 15, "jour_semaine": "mercredi", "vacances_scolaires": 0, "jour_ferie": 0,
            "meteo": "nuageux", "temperature": 12.0, "velos_dispo": 15,
            "evenement_arena": "aucun"}
    X = preparer(pd.DataFrame([base | modifs]), modele.feature_names_in_)
    return modele.predict_proba(X)[0, 1]


def test_probabilites_entre_0_et_1(modele):
    test = pd.read_csv("data/processed/test.csv")
    proba = modele.predict_proba(test.drop(columns=["vide_dans_1h"]))[:, 1]
    assert ((proba >= 0) & (proba <= 1)).all()


def test_sortie_de_concert_plus_risquee_qu_une_nuit_calme(modele):
    sortie = risque(modele, heure=22, jour_semaine="mardi", meteo="pluie", velos_dispo=3,
                    evenement_arena="concert")
    nuit = risque(modele, heure=3, velos_dispo=30)
    assert sortie > 0.5 > nuit


def test_moins_de_velos_ne_diminue_pas_le_risque(modele):
    assert risque(modele, velos_dispo=0) >= risque(modele, velos_dispo=35)
