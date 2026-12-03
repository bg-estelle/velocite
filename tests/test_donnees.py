"""Tests des données brutes : le « contrat » que data/raw/releves.csv doit respecter.

Si un test échoue, ce n'est pas le code qui est en cause, ce sont les données reçues.
"""
import pandas as pd
import pytest

from verifier_donnees import EMPREINTES, lire_empreintes, md5, verifier

COLONNES = ["date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
            "temperature", "velos_dispo", "evenement_arena", "evenement_nom", "vide_dans_1h"]
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
CAPACITE = 35


@pytest.fixture(scope="module")
def releves():
    # keep_default_na=False : evenement_nom vide reste "" (pas d'événement), au lieu de NaN
    return pd.read_csv("data/raw/releves.csv", keep_default_na=False)


# --- Intégrité du fichier -------------------------------------------------------------

def test_empreintes_md5_conformes():
    assert verifier(lire_empreintes(EMPREINTES.read_text())) == []


def test_une_donnee_modifiee_est_detectee(tmp_path):
    fichier = tmp_path / "releves.csv"
    fichier.write_text("heure,velos_dispo\n22,3\n")
    attendues = {str(fichier): md5(fichier)}
    fichier.write_text("heure,velos_dispo\n22,30\n")       # un seul caractère change
    assert verifier(attendues) != []


# --- Structure --------------------------------------------------------------------------

def test_colonnes_attendues(releves):
    assert list(releves.columns) == COLONNES


def test_un_releve_par_heure_sans_trou(releves):
    dates = pd.to_datetime(releves["date_heure"])
    assert len(releves) == 1344                          # 56 jours x 24 heures
    assert dates.is_unique
    assert (dates.diff().dropna() == pd.Timedelta(hours=1)).all()


def test_aucune_valeur_manquante(releves):
    assert not releves.isna().any().any()
    assert (releves.drop(columns="evenement_nom") != "").all().all()


# --- Domaines de valeurs ---------------------------------------------------------------

def test_modalites_connues(releves):
    assert set(releves["jour_semaine"]) <= set(JOURS)
    assert set(releves["meteo"]) <= {"soleil", "nuageux", "pluie"}
    assert set(releves["evenement_arena"]) <= {"aucun", "concert", "spectacle"}


def test_valeurs_dans_les_plages(releves):
    assert releves["heure"].between(0, 23).all()
    assert releves["velos_dispo"].between(0, CAPACITE).all()
    assert releves["temperature"].between(-20, 45).all()
    for indicateur in ["vacances_scolaires", "jour_ferie", "vide_dans_1h"]:
        assert set(releves[indicateur]) <= {0, 1}


# --- Cohérence entre colonnes ------------------------------------------------------------

def test_heure_et_jour_coherents_avec_la_date(releves):
    dates = pd.to_datetime(releves["date_heure"])
    assert (releves["heure"] == dates.dt.hour).all()
    assert (releves["jour_semaine"] == dates.dt.dayofweek.map(dict(enumerate(JOURS)))).all()


def test_nom_present_si_et_seulement_si_evenement(releves):
    avec_evenement = releves["evenement_arena"] != "aucun"
    assert (avec_evenement == (releves["evenement_nom"] != "")).all()


def test_evenements_seulement_le_soir(releves):
    assert releves.loc[releves["evenement_arena"] != "aucun", "heure"].between(18, 23).all()


def test_cible_au_taux_plausible(releves):
    assert 0.05 <= releves["vide_dans_1h"].mean() <= 0.40
