"""Vérifie l'empreinte md5 des données brutes avant tout entraînement.

Le fichier data/raw/empreintes.md5 est au format de « md5sum » (empreinte, deux espaces,
chemin). On le contrôle en Python (hashlib) : cela marche sous Windows, Mac, Linux et dans
la CI, alors que md5sum n'existe pas sur Mac.

Usage :
  python src/verifier_donnees.py             contrôle (code de sortie 1 si une donnée a changé)
  python src/verifier_donnees.py --ecrire    recalcule les empreintes (après un changement voulu)
"""
import hashlib
import sys
from pathlib import Path

EMPREINTES = Path("data/raw/empreintes.md5")
FICHIERS = ["data/raw/releves.csv", "data/raw/meteo_bercy.csv"]


def md5(chemin):
    """Empreinte md5 d'un fichier, lu en binaire (octet par octet)."""
    return hashlib.md5(Path(chemin).read_bytes()).hexdigest()


def lire_empreintes(texte):
    """Transforme le contenu d'un fichier md5sum en dictionnaire {chemin: empreinte}."""
    attendues = {}
    for ligne in texte.splitlines():
        if ligne.strip():
            empreinte, chemin = ligne.split(maxsplit=1)
            attendues[chemin.strip().lstrip("*")] = empreinte
    return attendues


def verifier(attendues):
    """Renvoie la liste des fichiers absents ou modifiés (liste vide = données intactes)."""
    problemes = []
    for chemin, empreinte in attendues.items():
        if not Path(chemin).exists():
            problemes.append(f"{chemin} : fichier absent")
        elif md5(chemin) != empreinte:
            problemes.append(f"{chemin} : empreinte différente, les données ont changé")
    return problemes


if __name__ == "__main__":
    if "--ecrire" in sys.argv:
        # newline="\n" : fins de ligne LF même sous Windows, pour rester lisible par md5sum -c
        EMPREINTES.write_text("".join(f"{md5(f)}  {f}\n" for f in FICHIERS), newline="\n")
        print(f"Empreintes écrites dans {EMPREINTES}")
        sys.exit(0)
    problemes = verifier(lire_empreintes(EMPREINTES.read_text()))
    if problemes:
        print("Données REFUSÉES : " + " ; ".join(problemes))
        sys.exit(1)
    print("Données OK : empreintes md5 conformes")
