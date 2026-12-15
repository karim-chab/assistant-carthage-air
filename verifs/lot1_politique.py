"""Lot 1 — Vérifie que la recherche dans la politique renvoie la bonne section.

Usage : uv run indexer.py   puis   uv run verifs/lot1_politique.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from outils import rechercher_politique  # noqa: E402

CAS = [
    ("poids valise soute", "5. Bagages"),
    ("remboursement billet Flex", "1. Familles tarifaires"),
    ("mon vol a été annulé par la compagnie", "4.1 Vol annulé"),
    ("retard de plus de deux heures, quels droits ?", "4.2 Vol retardé"),
    ("frais de modification", "2.3 Frais de modification"),
]

reussis = 0
for question, attendu in CAS:
    resultat = rechercher_politique.invoke({"question": question})
    premiere = resultat.splitlines()[0]
    ok = attendu in resultat
    reussis += ok
    print(f"{'OK ' if ok else 'KO '} « {question} » -> 1re section : {premiere}")
print(f"\n{reussis}/{len(CAS)} questions trouvent la section attendue dans le top 3.")
