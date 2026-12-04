"""Tests de la porte de qualité : le code qui accepte ou refuse un modèle, et ses seuils."""
import json

import pytest
import yaml

from verifier_qualite import verifier

SEUILS = {"roc_auc_min": 0.80, "f1_min": 0.50}


# --- Le code de la porte (sans modèle ni données) ----------------------------------------

def test_modele_au_dessus_des_seuils_accepte():
    assert verifier({"roc_auc": 0.8588, "f1": 0.5874}, SEUILS) == []


def test_auc_trop_basse_refusee():
    assert verifier({"roc_auc": 0.7512, "f1": 0.5874}, SEUILS) == ["roc_auc = 0.7512 < 0.8"]


def test_f1_trop_bas_refuse():
    assert verifier({"roc_auc": 0.8588, "f1": 0.3340}, SEUILS) == ["f1 = 0.334 < 0.5"]


def test_les_deux_problemes_sont_signales():
    assert len(verifier({"roc_auc": 0.60, "f1": 0.20}, SEUILS)) == 2


def test_seuil_exactement_atteint_accepte():
    assert verifier({"roc_auc": 0.80, "f1": 0.50}, SEUILS) == []


# --- Les seuils de params.yaml -------------------------------------------------------------

def test_seuils_definis_et_exigeants():
    seuils = yaml.safe_load(open("params.yaml"))["seuils"]
    assert 0.5 < seuils["roc_auc_min"] <= 1      # 0,5 = un tirage à pile ou face
    assert 0.334 < seuils["f1_min"] <= 1         # 0,334 = prédire « vide » à chaque heure


# --- Le modèle livré (après ./run.sh) -------------------------------------------------------

def test_metriques_du_modele_au_dessus_des_seuils():
    try:
        metriques = json.load(open("metrics.json"))
    except FileNotFoundError:
        pytest.fail("metrics.json absent : lancez d'abord ./run.sh")
    seuils = yaml.safe_load(open("params.yaml"))["seuils"]
    assert verifier(metriques, seuils) == []
