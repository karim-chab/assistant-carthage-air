"""Lot 0 — 3 requêtes SQL qui retrouvent les valeurs du README de la base.

Usage : uv run verifs/lot0_explorer_base.py
"""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data" / "carthage_air.sqlite"
J1 = (date.today() + timedelta(days=1)).isoformat()

con = sqlite3.connect(f"file:{BASE}?mode=ro", uri=True)

print("1) Billets confirmés de P1001 (attendu : CT100 J+1 07:15 Classic 11D 880 DT ; CT105 J+8)")
for ligne in con.execute(
    """SELECT v.numero, v.date_depart, v.heure_depart, v.origine, v.destination,
              b.famille, b.siege, b.prix_paye
       FROM billets b JOIN vols v ON v.id = b.vol_id
       WHERE b.passager_id = ? AND b.statut = 'confirmé' ORDER BY v.date_depart""",
    ("P1001",),
):
    print("  ", ligne)

print(f"\n2) Vols Tunis -> Paris le {J1} (attendu : 11:30 complet)")
for ligne in con.execute(
    """SELECT v.numero, v.heure_depart, v.destination, v.places_restantes, v.prix_classic
       FROM vols v
       JOIN aeroports o ON o.code = v.origine
       JOIN aeroports d ON d.code = v.destination
       WHERE o.ville = ? AND d.ville = ? AND v.date_depart = ? ORDER BY v.heure_depart""",
    ("Tunis", "Paris", J1),
):
    print("  ", ligne)

print("\n3) Vols annulés ou retardés portant un billet confirmé (attendu : CT108 annulé, CT146 +130 min)")
for ligne in con.execute(
    """SELECT b.passager_id, v.numero, v.date_depart, v.statut, v.retard_minutes
       FROM billets b JOIN vols v ON v.id = b.vol_id
       WHERE b.statut = 'confirmé' AND v.statut IN ('annulé', 'retardé')
         AND b.passager_id BETWEEN 'P1001' AND 'P1006'"""
):
    print("  ", ligne)
