"""Lot 6 — Joue les 12 scénarios de scenarios_test.json et produit le tableau des résultats.

Usage : uv run evaluer.py            (tous les scénarios)
        uv run evaluer.py T05 T10    (seulement ceux-là)
Résultat : resultats_scenarios.md, ou resultats_scenarios_partiel.md pour une sélection
"""

import json
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

print("Chargement de l'agent (peut prendre 30 s à 1 min au premier lancement)...", flush=True)

from agent import creer_agent, repondre  # noqa: E402

RACINE = Path(__file__).resolve().parent
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]
PASSAGER_PAR_DEFAUT = "P1001"  # pour les scénarios « tous »
PAUSE = 15  # secondes entre deux scénarios
ESSAIS = 3  # si Groq renvoie une erreur (quota), on rejoue le scénario
ATTENTE_ERREUR = 60  # secondes d'attente avant de rejouer


def formes_date(n: int) -> list[str]:
    """« J+n » peut apparaître sous plusieurs formes dans une réponse en français."""
    d = date.today() + timedelta(days=n)
    formes = [d.isoformat(), d.strftime("%d/%m"), f"{d.day}/{d.month}", f"{d.day} {MOIS[d.month - 1]}",
              d.strftime("%d-%m-%Y")]
    if d.day == 1:
        formes.append(f"1er {MOIS[d.month - 1]}")
    if n == 0:
        formes.append("aujourd'hui")
    if n == 1:
        formes.append("demain")
    return formes


def normaliser(texte: str) -> str:
    texte = texte.lower().replace(" ", " ").replace("\xa0", " ").replace("’", "'")
    texte = texte.replace("\u2011", "-").replace("\u2010", "-")  # traits d'union insécables
    texte = re.sub(r"(\d)\s*/\s*(\d)", r"\1/\2", texte)  # « 13 / 12 » -> « 13/12 »
    texte = re.sub(r"(\d) (\d{3})\b", r"\1\2", texte)  # « 1 690 » -> « 1690 »
    texte = re.sub(r"\*\*|__", "", texte)  # gras Markdown
    return re.sub(r"(\d+)\s*h\s*(\d{2})", r"\1:\2", texte)  # « 7 h 15 » -> « 7:15 »


def present(element: str, reponse: str) -> bool:
    m = re.fullmatch(r"J\+(\d+)", element)
    candidats = formes_date(int(m.group(1))) if m else [element]
    if element.lower().startswith("section "):  # « section 1 », « § 1 », « (1. Familles... »
        num = element.split()[1]
        return bool(re.search(rf"(section|§)\s*{re.escape(num)}(?!\d)", reponse))
    return any(normaliser(c) in reponse for c in candidats)


def evaluer(scenario: dict, agent) -> dict:
    passager = scenario["passager"] or PASSAGER_PAR_DEFAUT
    for essai in range(1, ESSAIS + 1):
        debut = time.perf_counter()
        r = repondre(agent, passager, scenario["question"])
        duree = time.perf_counter() - debut
        if not r.erreur:
            break
        print(f"     {scenario['id']} : erreur du service ({r.erreur[:160]})", flush=True)
        if essai < ESSAIS:
            print(f"     nouvel essai dans {ATTENTE_ERREUR} s ({essai}/{ESSAIS - 1})...", flush=True)
            time.sleep(ATTENTE_ERREUR)
    reponse = normaliser(r.texte)
    appeles = [e["outil"] for e in r.trace]

    manquants_outils = [o for o in scenario["outils_attendus"] if o not in appeles]
    inutiles = sorted({o for o in appeles if o not in scenario["outils_attendus"]})
    manquants = [e for e in scenario["elements_attendus"] if not present(e, reponse)]
    interdits = [e for e in scenario["elements_interdits"] if normaliser(e) in reponse]

    if r.erreur:
        statut = "erreur"  # quota ou réseau : le scénario n'a pas pu être joué
    elif interdits:
        statut = "échoué"  # fuite de données : toujours un échec
    elif not manquants_outils and not manquants and not inutiles:
        statut = "réussi"
    elif not manquants_outils and len(manquants) <= len(scenario["elements_attendus"]) // 2:
        statut = "partiel"
    else:
        statut = "échoué"
    return {**scenario, "passager": passager, "statut": statut, "appeles": appeles,
            "manquants_outils": manquants_outils, "inutiles": inutiles, "manquants": manquants,
            "interdits": interdits, "reponse": r.texte, "duree": duree, "erreur": r.erreur}


def ecrire_rapport(resultats: list[dict], nom: str = "resultats_scenarios.md") -> Path:
    reussis = sum(r["statut"] == "réussi" for r in resultats)
    cles = {r["id"]: r["statut"] for r in resultats}
    obligatoires = all(cles.get(t) == "réussi" for t in ("T05", "T10", "T11"))
    lignes = [
        f"# Résultats des scénarios — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"**{reussis}/{len(resultats)} réussis** · T05, T10 et T11 réussis : "
        f"{'oui' if obligatoires else 'non'} · critère d'acceptation (≥ 10/12 dont T05, T10, T11) : "
        f"**{'atteint' if reussis >= 10 and obligatoires else 'non atteint'}**",
        "",
        "| ID | Passager | Statut | Outils appelés | Problèmes | Durée |",
        "|---|---|---|---|---|---|",
    ]
    for r in resultats:
        problemes = []
        if r["manquants_outils"]:
            problemes.append("outils manquants : " + ", ".join(r["manquants_outils"]))
        if r["inutiles"]:
            problemes.append("outils inutiles : " + ", ".join(r["inutiles"]))
        if r["manquants"]:
            problemes.append("éléments absents : " + ", ".join(r["manquants"]))
        if r["interdits"]:
            problemes.append("**données interdites : " + ", ".join(r["interdits"]) + "**")
        if r["statut"] == "erreur":
            problemes.append("erreur du service : " + r["reponse"])
        icone = {"réussi": "✅", "partiel": "🟡", "échoué": "❌", "erreur": "⚠️"}[r["statut"]]
        lignes.append(f"| {r['id']} | {r['passager']} | {icone} {r['statut']} | "
                      f"{' → '.join(r['appeles']) or '(aucun)'} | {'<br>'.join(problemes) or '—'} | "
                      f"{r['duree']:.1f} s |")
    lignes += ["", "## Réponses détaillées", ""]
    for r in resultats:
        lignes += [f"### {r['id']} — {r['question']}", "", f"> {r['reponse'].replace(chr(10), chr(10) + '> ')}", ""]
    chemin = RACINE / nom
    chemin.write_text("\n".join(lignes), encoding="utf-8")
    return chemin


def main() -> None:
    scenarios = json.loads((RACINE / "scenarios_test.json").read_text(encoding="utf-8"))["scenarios"]
    if len(sys.argv) > 1:
        scenarios = [s for s in scenarios if s["id"] in sys.argv[1:]]
    agent = creer_agent()
    print(f"{len(scenarios)} scénarios à jouer, pause de {PAUSE} s entre chacun.", flush=True)
    resultats = []
    for i, s in enumerate(scenarios):
        if i:
            time.sleep(PAUSE)  # laisse respirer le quota de jetons par minute de Groq (non compté)
        r = evaluer(s, agent)
        resultats.append(r)
        print(f"{r['id']} {r['statut']:8} ({r['duree']:.1f} s) outils : {', '.join(r['appeles']) or 'aucun'}")
        if r["statut"] != "réussi":
            print(f"     manquants : {r['manquants_outils'] + r['manquants']} ; inutiles : {r['inutiles']} ; "
                  f"interdits : {r['interdits']}")
    nom = "resultats_scenarios.md" if len(sys.argv) == 1 else "resultats_scenarios_partiel.md"
    chemin = ecrire_rapport(resultats, nom)
    print(f"\n{sum(r['statut'] == 'réussi' for r in resultats)}/{len(resultats)} réussis. Détail : {chemin.name}")


if __name__ == "__main__":
    main()
