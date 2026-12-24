import joblib
import pandas as pd

modele = joblib.load("modele_clients.pkl")

client = pd.DataFrame({
    "anciennete_mois": [12],
    "nb_achats": [5],
    "montant_moyen": [120.0],
    "reclamations": [3],
})
print("Prédiction :", modele.predict(client)[0])