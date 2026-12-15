"""Les 5 outils de l'assistant Carthage Air (lecture seule).

Lot 1 : rechercher_politique        (document, RAG)
Lot 2 : consulter_mes_vols, rechercher_vols   (base de données)
Lot 3 : meteo_destination (API), calculer_cout_modification (calcul)

Sécurité : aucun outil ne reçoit l'identifiant du passager. Il est fixé par
l'application avec definir_passager(), ce qui empêche le LLM de lire les données
d'un autre passager (ENF-01).
"""

import json
import sqlite3
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import datetime as dt
from functools import lru_cache
from pathlib import Path

from langchain.tools import tool

RACINE = Path(__file__).resolve().parent
CHEMIN_BASE = RACINE / "data" / "carthage_air.sqlite"

# ---------------------------------------------------------------------------
# Passager connecté (fixé par l'application, jamais par le LLM)
# ---------------------------------------------------------------------------
_passager_connecte: str | None = None


def definir_passager(passager_id: str) -> None:
    """Appelé par l'interface (ou agent.py) avant chaque question."""
    global _passager_connecte
    _passager_connecte = passager_id


def _connexion() -> sqlite3.Connection:
    """Base ouverte en lecture seule (ENF-02)."""
    return sqlite3.connect(f"file:{CHEMIN_BASE}?mode=ro", uri=True)


def _normaliser(texte: str) -> str:
    """« Djérba » -> « djerba » : comparaison sans accents ni majuscules."""
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return sans_accents.strip().lower()


# ---------------------------------------------------------------------------
# 1. Document (RAG)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _base_politique():
    """Ouvre l'index Chroma une seule fois (le modèle d'embeddings est lourd)."""
    from langchain_chroma import Chroma

    from indexer import COLLECTION, DOSSIER_CHROMA, charger_embeddings

    if not DOSSIER_CHROMA.exists():
        raise FileNotFoundError("index introuvable, lancez d'abord « uv run indexer.py »")
    return Chroma(
        collection_name=COLLECTION,
        embedding_function=charger_embeddings(),
        persist_directory=str(DOSSIER_CHROMA),
    )


@tool
def rechercher_politique(question: str) -> str:
    """Cherche dans la politique officielle de Carthage Air les règles qui répondent à la question :
    familles tarifaires, modification, frais, remboursement, annulation, vol annulé ou retardé,
    bagages, enregistrement, enfants, animaux, fidélité, données personnelles.
    Renvoie les 3 sections les plus proches avec leur titre : cite toujours la section dans la réponse."""
    try:
        resultats = _base_politique().similarity_search(question, k=3)
    except Exception as e:  # index absent, modèle indisponible...
        return f"Erreur : la politique n'a pas pu être consultée ({e})."
    if not resultats:
        return "Aucune section de la politique ne correspond à cette question."
    return "\n\n---\n\n".join(f"[Section {d.metadata['titre']}]\n{d.page_content}" for d in resultats)


# ---------------------------------------------------------------------------
# 2. Base de données (SQL)
# ---------------------------------------------------------------------------
@tool
def consulter_mes_vols() -> str:
    """Liste les billets confirmés du passager connecté : numéro de vol, trajet (villes et aéroports),
    date, heures de départ et d'arrivée, statut du vol (prévu, retardé, annulé) et retard,
    famille tarifaire, siège et prix payé. Ne prend aucun paramètre."""
    passager = _passager_connecte
    if not passager:
        return "Erreur : aucun passager n'est connecté."
    try:
        with _connexion() as con:
            lignes = con.execute(
                """SELECT v.numero, v.date_depart, v.heure_depart, v.heure_arrivee,
                          o.ville, v.origine, d.ville, v.destination,
                          v.statut, v.retard_minutes, b.famille, b.siege, b.prix_paye
                   FROM billets b
                   JOIN vols v ON v.id = b.vol_id
                   JOIN aeroports o ON o.code = v.origine
                   JOIN aeroports d ON d.code = v.destination
                   WHERE b.passager_id = ? AND b.statut = 'confirmé'
                   ORDER BY v.date_depart, v.heure_depart""",
                (passager,),
            ).fetchall()
    except sqlite3.Error as e:
        return f"Erreur : la base de données n'a pas pu être consultée ({e})."
    if not lignes:
        return "Vous n'avez aucun billet confirmé."
    sortie = []
    for (num, jour, dep, arr, v_o, c_o, v_d, c_d, statut, retard, famille, siege, prix) in lignes:
        etat = statut + (f" de {retard} min" if statut == "retardé" and retard else "")
        sortie.append(
            f"- {num} {v_o} ({c_o}) -> {v_d} ({c_d}), le {jour}, départ {dep}, arrivée {arr} ; "
            f"statut du vol : {etat} ; famille {famille} (remboursement et modification : section 1 « Familles tarifaires »), "
            f"siège {siege}, prix payé {prix:g} DT"
        )
    return f"Billets confirmés (aujourd'hui : {dt.date.today().isoformat()}) :\n" + "\n".join(sortie)


def _codes_aeroports(con: sqlite3.Connection, ville: str) -> list[str]:
    """Ville -> codes IATA (Paris -> CDG et ORY). Accepte aussi un code (« CDG »)."""
    cible = _normaliser(ville)
    return [
        code
        for code, nom_ville in con.execute("SELECT code, ville FROM aeroports")
        if _normaliser(nom_ville) == cible or code.lower() == cible
    ]


@tool
def rechercher_vols(ville_depart: str, ville_arrivee: str, date: str) -> str:
    """Recherche les vols Carthage Air entre deux villes (ex. « Tunis », « Paris ») à une date
    au format AAAA-MM-JJ. Renvoie pour chaque vol : numéro, heures, aéroports, statut,
    places restantes (vol complet signalé) et prix actuels Light, Classic, Flex et Business."""
    try:
        jour = dt.date.fromisoformat(date)
    except ValueError:
        return f"Erreur : la date « {date} » doit être au format AAAA-MM-JJ."
    try:
        with _connexion() as con:
            origines = _codes_aeroports(con, ville_depart)
            destinations = _codes_aeroports(con, ville_arrivee)
            villes = sorted({v for (v,) in con.execute("SELECT ville FROM aeroports")})
            if not origines or not destinations:
                inconnue = ville_depart if not origines else ville_arrivee
                return f"Ville « {inconnue} » non desservie. Villes desservies : {', '.join(villes)}."
            requete = f"""SELECT numero, heure_depart, heure_arrivee, origine, destination, statut,
                                 retard_minutes, places_restantes,
                                 prix_light, prix_classic, prix_flex, prix_business
                          FROM vols
                          WHERE origine IN ({','.join('?' * len(origines))})
                            AND destination IN ({','.join('?' * len(destinations))})
                            AND date_depart = ?
                          ORDER BY heure_depart"""
            lignes = con.execute(requete, (*origines, *destinations, jour.isoformat())).fetchall()
    except sqlite3.Error as e:
        return f"Erreur : la base de données n'a pas pu être consultée ({e})."
    if not lignes:
        return f"Aucun vol de {ville_depart} à {ville_arrivee} le {jour.isoformat()}."
    sortie = []
    for (num, dep, arr, o, d, statut, retard, places, pl, pc, pf, pb) in lignes:
        etat = statut + (f" de {retard} min" if statut == "retardé" and retard else "")
        dispo = "COMPLET" if places == 0 else f"{places} places"
        sortie.append(
            f"- {num} {dep}-{arr} {o}->{d} ; {etat} ; {dispo} ; "
            f"Light {pl:g} DT, Classic {pc:g} DT, Flex {pf:g} DT, Business {pb:g} DT"
        )
    entete = f"Vols {ville_depart} -> {ville_arrivee} le {jour.isoformat()}"
    if len(set(origines) | set(destinations)) > 2:
        entete += " (CDG et ORY = Paris : tous ces vols font le même trajet)"
    return entete + " :\n" + "\n".join(sortie)


# ---------------------------------------------------------------------------
# 3. API externe (Open-Meteo, gratuite, sans clé)
# ---------------------------------------------------------------------------
# Coordonnées des villes desservies : évite un appel de géocodage pour les cas courants.
COORDONNEES = {
    "tunis": (36.81, 10.18), "djerba": (33.81, 10.86), "monastir": (35.78, 10.83),
    "sfax": (34.74, 10.76), "enfidha": (36.13, 10.38), "tozeur": (33.92, 8.13),
    "paris": (48.86, 2.35), "lyon": (45.76, 4.84), "marseille": (43.30, 5.37),
    "rome": (41.90, 12.50), "istanbul": (41.01, 28.98),
}
DELAI_API = 10  # secondes


def _appel_json(url: str) -> dict:
    requete = urllib.request.Request(url, headers={"User-Agent": "assistant-carthage-air"})
    with urllib.request.urlopen(requete, timeout=DELAI_API) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


def _geocoder(ville: str) -> tuple[float, float] | None:
    if _normaliser(ville) in COORDONNEES:
        return COORDONNEES[_normaliser(ville)]
    params = urllib.parse.urlencode({"name": ville, "count": 1, "language": "fr"})
    resultats = _appel_json(f"https://geocoding-api.open-meteo.com/v1/search?{params}").get("results")
    if not resultats:
        return None
    return resultats[0]["latitude"], resultats[0]["longitude"]


@tool
def meteo_destination(ville: str, date: str) -> str:
    """Donne la météo prévue dans une ville à une date (format AAAA-MM-JJ), via l'API Open-Meteo :
    températures minimale et maximale et risque de pluie. Prévisions disponibles jusqu'à 15 jours."""
    try:
        jour = dt.date.fromisoformat(date)
    except ValueError:
        return f"Erreur : la date « {date} » doit être au format AAAA-MM-JJ."
    ecart = (jour - dt.date.today()).days
    if not 0 <= ecart <= 15:
        return "La météo n'est disponible que d'aujourd'hui jusqu'à 15 jours à l'avance."
    try:
        coords = _geocoder(ville)
        if coords is None:
            return f"Ville « {ville} » introuvable pour la météo."
        params = urllib.parse.urlencode({
            "latitude": coords[0], "longitude": coords[1], "timezone": "auto",
            "daily": "temperature_2m_min,temperature_2m_max,precipitation_probability_max",
            "start_date": jour.isoformat(), "end_date": jour.isoformat(),
        })
        jour_meteo = _appel_json(f"https://api.open-meteo.com/v1/forecast?{params}")["daily"]
    except (urllib.error.URLError, TimeoutError, OSError):
        return "Le service météo ne répond pas pour le moment. Réessayez plus tard."
    except (KeyError, ValueError, json.JSONDecodeError):
        return "Le service météo a renvoyé une réponse inattendue."
    tmin = jour_meteo["temperature_2m_min"][0]
    tmax = jour_meteo["temperature_2m_max"][0]
    pluie = jour_meteo["precipitation_probability_max"][0]
    pluie_txt = f"{pluie} %" if pluie is not None else "non disponible"
    return f"Météo à {ville} le {jour.isoformat()} : de {tmin:.0f} °C à {tmax:.0f} °C, risque de pluie {pluie_txt}."


# ---------------------------------------------------------------------------
# 4. Calcul (Python, pas le LLM)
# ---------------------------------------------------------------------------
FRAIS_MODIFICATION = {"light": 80, "classic": 40, "flex": 0, "business": 0}  # politique, section 1


@tool
def calculer_cout_modification(famille: str, prix_paye: float, nouveau_prix: float,
                               vol_annule_par_compagnie: bool = False) -> str:
    """Calcule le coût exact d'un changement de vol : frais selon la famille tarifaire
    (Light, Classic, Flex, Business) + différence tarifaire si le nouveau vol est plus cher.
    Si le vol a été annulé par la compagnie, le changement est gratuit."""
    cle = _normaliser(famille)
    if cle not in FRAIS_MODIFICATION:
        return f"Erreur : famille « {famille} » inconnue (Light, Classic, Flex ou Business)."
    if prix_paye < 0 or nouveau_prix < 0:
        return "Erreur : les prix doivent être positifs."
    nom = cle.capitalize()
    if vol_annule_par_compagnie:
        return (f"Vol annulé par la compagnie : changement gratuit quelle que soit la famille "
                f"(section 4.1). Total à payer : 0 DT.")
    frais = FRAIS_MODIFICATION[cle]
    difference = max(nouveau_prix - prix_paye, 0)
    total = frais + difference
    return (f"Frais de modification {nom} : {frais:g} DT ; différence tarifaire : {difference:g} DT "
            f"({nouveau_prix:g} - {prix_paye:g}, comptée seulement si positive) ; total à payer : {total:g} DT.")


OUTILS = [rechercher_politique, consulter_mes_vols, rechercher_vols, meteo_destination,
          calculer_cout_modification]
