import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
n = 100

prenoms = ["Ahmed", "Amine", "Anis", "Fatma", "Hana", "Ines", "Karim", "Leila",
           "Mehdi", "Nadia", "Omar", "Rania", "Salma", "Sami", "Yasmine", "Youssef"]
noms = ["Ayari", "Ben Ali", "Ben Salah", "Bouazizi", "Chebbi", "Gharbi", "Hamdi",
        "Jaziri", "Khelifi", "Mansouri", "Mejri", "Riahi", "Saidi", "Trabelsi"]

# Toutes les combinaisons nom + prénom, puis tirage sans répétition
noms_complets = [f"{nom} {prenom}" for nom in noms for prenom in prenoms]

credits = pd.DataFrame(
    {
        "codclt": [f"CLT{i:04d}" for i in range(1, n + 1)],
        "nom_prenom": rng.choice(noms_complets, n, replace=False),
        "num_compte": [f"CPT{num}" for num in rng.choice(np.arange(10_000_000, 100_000_000), n, replace=False)],
        "montant_credit": rng.integers(10, 501, n) * 500,
        # Nombre d'échéances impayées : 0 pour la majorité des clients
        "impayes": rng.choice([0, 1, 2, 3, 4, 5], n, p=[0.70, 0.12, 0.08, 0.05, 0.03, 0.02]),
    }
)

credits.to_csv("credits.csv", index=False)
print("Fichier credits.csv créé :", len(credits), "lignes")
