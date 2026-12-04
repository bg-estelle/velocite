"""Porte de qualité : refuse le modèle si ses métriques sont sous les seuils de params.yaml.

Usage : python src/verifier_qualite.py      (code de sortie 1 si un seuil n'est pas atteint)
"""
import json
import sys

import yaml


def verifier(metriques, seuils):
    """Renvoie la liste des problèmes (liste vide = modèle accepté)."""
    problemes = []
    for nom, minimum in [("roc_auc", seuils["roc_auc_min"]), ("f1", seuils["f1_min"])]:
        if metriques[nom] < minimum:
            problemes.append(f"{nom} = {metriques[nom]} < {minimum}")
    return problemes


if __name__ == "__main__":
    metriques = json.load(open("metrics.json"))
    seuils = yaml.safe_load(open("params.yaml"))["seuils"]
    problemes = verifier(metriques, seuils)
    if problemes:
        print("Qualité INSUFFISANTE, modèle refusé : " + " ; ".join(problemes))
        sys.exit(1)
    print(f"Qualité OK : roc_auc = {metriques['roc_auc']} (min {seuils['roc_auc_min']}), "
          f"f1 = {metriques['f1']} (min {seuils['f1_min']})")
