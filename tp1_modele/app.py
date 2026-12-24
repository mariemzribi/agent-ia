import io
import os
import re
from threading import Lock

import joblib
import pandas as pd
import pytesseract
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

# Emplacement du logiciel Tesseract, appelé par pytesseract
# Sous Windows seulement : dans Docker (Linux), tesseract est trouvé tout seul
if os.name == "nt":
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

app = FastAPI(title="API Prédiction départ client")
modele = joblib.load("modele_clients.pkl")


class Client(BaseModel):
    anciennete_mois: int
    nb_achats: int
    montant_moyen: float
    reclamations: int


@app.get("/")
def accueil():
    return {"message": "API de prédiction en ligne"}


@app.get("/id")
def accueil():
    return {"message": "API de prédiction en ligne"}


@app.post("/predire")
def predire(client: Client):
    donnees = pd.DataFrame([client.model_dump()])
    prediction = int(modele.predict(donnees)[0])
    probabilite = float(modele.predict_proba(donnees)[0][1])
    if prediction == 1:
        decision = "Risque de départ : contacter le client"
    else:
        decision = "Client fidèle"
    return {
        "prediction": prediction,
        "probabilite_depart": round(probabilite, 2),
        "decision": decision,
    }


@app.get("/clients-a-risque")
def clients_a_risque():
    clients = pd.read_csv("clients.csv").drop_duplicates()
    # Même nettoyage que dans modele.py
    mediane = clients["montant_moyen"].median()
    clients["montant_moyen"] = clients["montant_moyen"].fillna(mediane)

    colonnes = ["anciennete_mois", "nb_achats", "montant_moyen", "reclamations"]
    donnees = clients[colonnes]
    clients["prediction"] = modele.predict(donnees)
    clients["probabilite_depart"] = modele.predict_proba(donnees)[:, 1].round(2)
    clients["ligne_csv"] = clients.index + 2  # ligne 1 = en-têtes

    a_risque = clients[clients["prediction"] == 1]
    a_risque = a_risque.sort_values("probabilite_depart", ascending=False)
    resultat = a_risque[["ligne_csv"] + colonnes + ["a_quitte", "probabilite_depart"]]
    return {
        "total_clients": len(clients),
        "nombre_a_risque": len(resultat),
        "clients": resultat.to_dict(orient="records"),
    }


class Credit(BaseModel):
    codclt: str = Field(pattern=r"^CLT[0-9]{4,}$", examples=["CLT0101"])
    nom_prenom: str = Field(pattern=r"^[^\W\d_][^\d\r\n,;\"]+$", examples=["Trabelsi Sami"])
    num_compte: str = Field(pattern=r"^CPT[0-9]{8}$", examples=["CPT12345678"])
    montant_credit: int = Field(gt=0, examples=[50000])
    impayes: int = Field(default=0, ge=0, examples=[0])


verrou_credits = Lock()  # évite deux écritures en même temps


@app.post("/credits", status_code=201)
def ajouter_credit(credit: Credit):
    with verrou_credits:
        credits = pd.read_csv("credits.csv")
        if credit.codclt in credits["codclt"].values:
            raise HTTPException(409, f"Le code client {credit.codclt} existe déjà")
        if credit.num_compte in credits["num_compte"].values:
            raise HTTPException(409, f"Le compte {credit.num_compte} existe déjà")

        nouvelle_ligne = pd.DataFrame([credit.model_dump()])[credits.columns]
        try:
            nouvelle_ligne.to_csv("credits.csv", mode="a", header=False, index=False)
        except PermissionError:
            raise HTTPException(503, "credits.csv est ouvert dans un autre programme (Excel ?)")
    return {
        "message": "Client ajouté",
        "client": credit,
        "total_clients": len(credits) + 1,
    }


class ModificationCredit(BaseModel):
    # Tous les champs sont facultatifs : on n'envoie que ceux à modifier
    model_config = ConfigDict(extra="forbid")  # refuse codclt, nom_prenom et num_compte

    montant_credit: int | None = Field(default=None, gt=0, examples=[50000])
    impayes: int | None = Field(default=None, ge=0, examples=[0])


@app.patch("/credits/{codclt}")
def modifier_credit(codclt: str, modification: ModificationCredit):
    changements = modification.model_dump(exclude_none=True)
    if not changements:
        raise HTTPException(400, "Aucune donnée à modifier")

    with verrou_credits:
        credits = pd.read_csv("credits.csv")
        ligne = credits["codclt"] == codclt
        if not ligne.any():
            raise HTTPException(404, f"Le client {codclt} n'existe pas")

        for colonne, valeur in changements.items():
            credits.loc[ligne, colonne] = valeur

        # Fichier temporaire puis remplacement : credits.csv n'est jamais à moitié écrit
        try:
            credits.to_csv("credits.csv.tmp", index=False)
            os.replace("credits.csv.tmp", "credits.csv")
        except PermissionError:
            raise HTTPException(503, "credits.csv est ouvert dans un autre programme (Excel ?)")
    return {
        "message": "Client modifié",
        "client": credits[ligne].to_dict(orient="records")[0],
    }


@app.delete("/credits/{codclt}")
def supprimer_credit(codclt: str):
    with verrou_credits:
        credits = pd.read_csv("credits.csv")
        ligne = credits["codclt"] == codclt
        if not ligne.any():
            raise HTTPException(404, f"Le client {codclt} n'existe pas")

        restants = credits[~ligne]
        try:
            restants.to_csv("credits.csv.tmp", index=False)
            os.replace("credits.csv.tmp", "credits.csv")
        except PermissionError:
            raise HTTPException(503, "credits.csv est ouvert dans un autre programme (Excel ?)")
    return {
        "message": "Client supprimé",
        "client": credits[ligne].to_dict(orient="records")[0],
        "total_clients": len(restants),
    }


@app.post("/ocr")
async def ocr(fichier: UploadFile = File(...)):
    image = Image.open(io.BytesIO(await fichier.read()))
    texte = pytesseract.image_to_string(image, lang="fra")
    montants = re.findall(r"\d[\d\s]*[,.]\d{3}\s*DT", texte)
    dates = re.findall(r"\d{2}/\d{2}/\d{4}", texte)
    return {"texte": texte, "montants": montants, "dates": dates}
