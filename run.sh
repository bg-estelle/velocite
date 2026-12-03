#!/usr/bin/env bash
# Chaîne complète VéloCité : vérifier les données, préparer, entraîner, évaluer, contrôler la qualité.
# Usage (depuis la racine du projet, environnement virtuel activé) :  ./run.sh
# set -e : le script s'arrête à la première commande qui échoue (on ne continue pas avec un résultat faux)
set -e
# Accents lisibles dans le terminal Windows (Git Bash)
export PYTHONIOENCODING=utf-8

echo "== 1/5 Vérification des données (empreinte md5)"
python src/verifier_donnees.py

echo "== 2/5 Préparation"
python src/prepare.py

echo "== 3/5 Entraînement"
python src/train.py

echo "== 4/5 Évaluation"
python src/evaluate.py

echo "== 5/5 Porte de qualité (seuils de params.yaml)"
python src/verifier_qualite.py

echo "== Chaîne terminée sans erreur"
