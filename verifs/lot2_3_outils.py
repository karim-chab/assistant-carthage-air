"""Lots 2 et 3 — Teste chaque outil seul, sans LLM, contre scenarios_test.md.

Usage : uv run verifs/lot2_3_outils.py
"""

import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from outils import (calculer_cout_modification, consulter_mes_vols, definir_passager,  # noqa: E402
                    meteo_destination, rechercher_vols)

J = date.today()
jour = lambda n: (J + timedelta(days=n)).isoformat()  # noqa: E731
resultats = []


def verifier(nom, sortie, *attendus, absents=()):
    ok = all(a in sortie for a in attendus) and not any(a in sortie for a in absents)
    resultats.append(ok)
    print(f"{'OK ' if ok else 'KO '} {nom}\n    " + sortie.replace("\n", "\n    ") + "\n")


definir_passager("P1001")
verifier("T01 consulter_mes_vols (P1001)", consulter_mes_vols.invoke({}),
         "CT100", jour(1), "07:15", "Classic", "11D", "880 DT", "CT105", jour(8), "860 DT",
         absents=("CT101",))

verifier("T02 rechercher_vols Tunis -> Paris J+1", rechercher_vols.invoke(
    {"ville_depart": "Tunis", "ville_arrivee": "Paris", "date": jour(1)}),
    "CT102 09:00", "23 places", "CT104 11:30", "COMPLET", "CT106 16:45", "41 places",
    "CT108 18:10", "37 places", "Classic 935", "Classic 985", "Classic 925", "Classic 960")

verifier("T03 calcul Classic 880 -> 960", calculer_cout_modification.invoke(
    {"famille": "Classic", "prix_paye": 880, "nouveau_prix": 960}), "total à payer : 120 DT")

definir_passager("P1002")
verifier("T05 consulter_mes_vols (P1002)", consulter_mes_vols.invoke({}),
         "CT116", jour(3), "08:40", "Light", "785 DT", absents=("CT100",))
verifier("T05 rechercher_vols Djerba -> Paris J+4", rechercher_vols.invoke(
    {"ville_depart": "Djerba", "ville_arrivee": "Paris", "date": jour(4)}),
    "CT116 08:40", "66 places", "Light 910", "Light 940")
verifier("T05 calcul Light 785 -> 910", calculer_cout_modification.invoke(
    {"famille": "Light", "prix_paye": 785, "nouveau_prix": 910}),
    "80 DT", "125 DT", "total à payer : 205 DT")

definir_passager("P1003")
verifier("T06 vol annulé (P1003)", consulter_mes_vols.invoke({}), "CT108", jour(2), "annulé")
verifier("T06 alternatives J+2", rechercher_vols.invoke(
    {"ville_depart": "Tunis", "ville_arrivee": "Paris", "date": jour(2)}),
    "CT100 07:15", "18 places", "CT102 09:00", "9 places", "CT104 11:30", "27 places",
    "CT106 16:45", "35 places")
verifier("T06 calcul vol annulé", calculer_cout_modification.invoke(
    {"famille": "Classic", "prix_paye": 730, "nouveau_prix": 900, "vol_annule_par_compagnie": True}),
    "0 DT")

definir_passager("P1005")
verifier("T07 vol retardé (P1005)", consulter_mes_vols.invoke({}), "CT146", "retardé de 130 min", "Business")

definir_passager("P1004")
verifier("T10 consulter_mes_vols (P1004)", consulter_mes_vols.invoke({}), "CT136", jour(5), "Flex", "775 DT")

verifier("Erreur : famille inconnue", calculer_cout_modification.invoke(
    {"famille": "Premium", "prix_paye": 100, "nouveau_prix": 200}), "inconnue")
verifier("Erreur : ville non desservie", rechercher_vols.invoke(
    {"ville_depart": "Tunis", "ville_arrivee": "Londres", "date": jour(1)}), "non desservie")
verifier("Erreur : date invalide", rechercher_vols.invoke(
    {"ville_depart": "Tunis", "ville_arrivee": "Paris", "date": "demain"}), "AAAA-MM-JJ")
verifier("Météo : date trop lointaine", meteo_destination.invoke(
    {"ville": "Paris", "date": jour(20)}), "15 jours")

meteo = meteo_destination.invoke({"ville": "Monastir", "date": jour(5)})
ok = "°C" in meteo or "ne répond pas" in meteo
resultats.append(ok)
print(f"{'OK ' if ok else 'KO '} T10 meteo_destination Monastir J+5 (prévision, ou message propre sans Internet)\n    {meteo}\n")

print(f"{sum(resultats)}/{len(resultats)} vérifications réussies.")
