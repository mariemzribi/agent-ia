"""Supprime, avec l'API DELETE, les clients inscrits dans a_supprimer.csv.

Lancé toutes les 15 minutes par le Planificateur de tâches Windows.
Chaque passage est noté dans suppressions.log.
"""
import logging
import os
import re
from pathlib import Path

import requests

DOSSIER = Path(__file__).resolve().parent
LISTE = DOSSIER / "a_supprimer.csv"
API = os.getenv("API_URL", "http://127.0.0.1:8000")

logging.basicConfig(
    filename=DOSSIER / "suppressions.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    encoding="utf-8",
)


def lire_codes():
    if not LISTE.exists():
        return []
    lignes = LISTE.read_text(encoding="utf-8-sig").splitlines()
    # La première ligne est l'en-tête « codclt »
    return [ligne.strip() for ligne in lignes[1:] if ligne.strip()]


def supprimer(code):
    """Renvoie True si le code est traité, False s'il faut réessayer plus tard."""
    if not re.fullmatch(r"CLT[0-9]{4,}", code):
        logging.warning("%s : code invalide, ignoré", code)
        return False
    try:
        reponse = requests.delete(f"{API}/credits/{code}", timeout=10)
    except requests.RequestException:
        logging.error("%s : API injoignable, nouvel essai au prochain passage", code)
        return False
    if reponse.status_code == 200:
        logging.info("%s : supprimé %s", code, reponse.json()["client"])
        return True
    if reponse.status_code == 404:
        logging.warning("%s : n'existe pas dans credits.csv", code)
        return True
    logging.error("%s : erreur HTTP %s", code, reponse.status_code)
    return False


def main():
    codes = lire_codes()
    if not codes:
        logging.info("Aucun client à supprimer")
        return
    # Les codes traités sont retirés de la liste, les autres y restent
    restants = [code for code in codes if not supprimer(code)]
    LISTE.write_text("\n".join(["codclt"] + restants) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
