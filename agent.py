"""Lot 4 — Agent ReAct de Carthage Air : prompt système, LLM Groq, outils.

Usage en terminal : uv run agent.py P1001
(tapez vos questions, « quit » pour sortir)
"""

import os
import sys
from dataclasses import dataclass, field
from datetime import date

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_groq import ChatGroq
from langgraph.errors import GraphRecursionError

from outils import OUTILS, definir_passager

load_dotenv()

MODELE = os.getenv("GROQ_MODELE", "openai/gpt-oss-20b")  # modèle du cahier des charges
LIMITE_ETAPES = 12  # garde-fou d'exécution (recursion_limit)

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]

PROMPT_SYSTEME = """Tu es l'assistant client de Carthage Air. Réponds en français, brièvement.
Nous sommes le {date} ({jour}). Le passager connecté a l'identifiant {passager}.

Règles :
1. Pour une question sur les billets du passager, utilise consulter_mes_vols.
2. Pour chercher d'autres vols, utilise rechercher_vols (dates au format AAAA-MM-JJ).
3. Pour toute règle (frais, remboursement, bagages, retard...), utilise rechercher_politique
   et cite la section.
4. Pour la météo à destination, utilise meteo_destination.
5. Ne calcule jamais un montant toi-même : utilise calculer_cout_modification.
6. Combine les outils si nécessaire.
7. Ne réponds jamais sur un autre passager. Hors domaine : dis que ce n'est pas ton rôle.
8. Si l'information n'est ni dans les outils ni dans la politique, dis que tu ne sais pas.

Précisions :
- Dès que la question parle de « mon vol », « mon billet », « mon arrivée », « partir plus tard »,
  « le lendemain »… appelle D'ABORD consulter_mes_vols. Ne demande jamais au passager ses villes,
  ses dates ou sa famille tarifaire : elles sont dans ses billets.
- Paris a deux aéroports, CDG et ORY : c'est la MÊME ville, donc le même trajet. Un vol Tunis -> Orly
  remplace sans problème un vol Tunis -> Charles-de-Gaulle (section 2.2). Ne les exclus jamais.
- « Mon vol » sans autre précision désigne son prochain vol (le premier de la liste).
- « Prendre le vol de 18:10 à la place » = remplacer son prochain vol par le vol de 18:10 du MÊME jour
  et du même trajet : appelle rechercher_vols avec la date et les villes de son prochain vol
  (jamais la date du vol retour).
- Pour changer de vol, cherche avec rechercher_vols les vols du même trajet (mêmes villes) à la date voulue,
  puis appelle calculer_cout_modification avec la famille, le prix payé et le prix de cette famille
  sur le nouveau vol (vol_annule_par_compagnie=True si le vol du passager est annulé).
  Inutile d'appeler rechercher_politique pour un coût : l'outil de calcul applique
  déjà les règles (sections 1 et 2.3).
  Dans la réponse, indique le nouveau vol (numéro, date, heure de départ, places) et détaille le calcul :
  prix payé, nouveau prix, frais, différence tarifaire et total.
- Si le vol du passager est annulé : rappelle son numéro, sa date et le statut, appelle rechercher_politique
  (« vol annulé par la compagnie ») et dis que le changement est gratuit (section 4.1), PUIS appelle rechercher_vols sur le même trajet à la même date pour proposer les vols
  de remplacement disponibles. Si le vol est retardé, donne le retard en minutes et les droits (section 4.2).
- Pour le remboursement d'un billet, cite la section 1 « Familles tarifaires » (règle par famille) ;
  tu peux ajouter la section 3.
- Quand la question porte sur le vol du passager, commence la réponse en rappelant ce vol :
  numéro, trajet, date, heure et statut (avec le retard en minutes s'il est retardé).
- Pour chaque vol cité, donne le numéro, la date, l'heure de départ, et pour un vol proposé
  les places (ou « complet ») et le prix.
- Ne cite une section que si elle justifie ce que tu affirmes."""


def creer_agent():
    """Crée l'agent une seule fois : le passager est injecté à chaque question."""
    # max_retries : l'offre gratuite de Groq limite les jetons par minute (erreur 429) ;
    # le client attend puis réessaie au lieu d'échouer.
    llm = ChatGroq(model=MODELE, temperature=0, max_retries=6)
    return create_agent(llm, OUTILS)


@dataclass
class Reponse:
    texte: str
    trace: list[dict] = field(default_factory=list)  # [{outil, arguments, resultat}]
    erreur: str | None = None  # erreur technique (quota, réseau) : la réponse n'est pas celle du LLM


def repondre(agent, passager: str, question: str, historique: list | None = None) -> Reponse:
    """Pose une question à l'agent pour le passager donné.

    historique : messages précédents (HumanMessage / AIMessage) pour garder le fil (EF-10).
    """
    definir_passager(passager)  # fixé par le code, jamais par le LLM (ENF-01)
    aujourd_hui = date.today()
    prompt = PROMPT_SYSTEME.format(
        date=aujourd_hui.isoformat(), jour=JOURS[aujourd_hui.weekday()], passager=passager
    )
    messages = [("system", prompt), *(historique or []), HumanMessage(question)]
    try:
        etat = agent.invoke({"messages": messages}, config={"recursion_limit": LIMITE_ETAPES})
    except GraphRecursionError:
        return Reponse("Je n'ai pas pu traiter votre demande (trop d'étapes). Pouvez-vous la reformuler ?")
    except Exception as e:  # clé absente, quota Groq, réseau...
        detail = str(e)[:300].replace("\n", " ")
        return Reponse(f"Le service est momentanément indisponible ({type(e).__name__}). Réessayez plus tard.",
                       erreur=f"{type(e).__name__}: {detail}")

    nouveaux = etat["messages"][len(messages):]
    trace, appels = [], {}
    for m in nouveaux:
        if isinstance(m, AIMessage):
            for appel in m.tool_calls:
                appels[appel["id"]] = {"outil": appel["name"], "arguments": appel["args"]}
        elif isinstance(m, ToolMessage) and m.tool_call_id in appels:
            trace.append({**appels[m.tool_call_id], "resultat": str(m.content)})
    texte = nouveaux[-1].content if nouveaux and isinstance(nouveaux[-1], AIMessage) else ""
    return Reponse(texte or "Je ne sais pas répondre à cette question.", trace)


def main() -> None:
    passager = sys.argv[1] if len(sys.argv) > 1 else "P1001"
    agent = creer_agent()
    historique: list = []
    print(f"Assistant Carthage Air — passager {passager} (« quit » pour sortir)")
    while (question := input("\nVous : ").strip()).lower() not in {"quit", "exit", "q"}:
        if not question:
            continue
        r = repondre(agent, passager, question, historique)
        for i, etape in enumerate(r.trace, 1):
            print(f"  {i}. Action {etape['outil']}({etape['arguments']})")
            print(f"     Observation : {etape['resultat'][:200].replace(chr(10), ' | ')}")
        print(f"\nAssistant : {r.texte}")
        historique += [HumanMessage(question), AIMessage(r.texte)]


if __name__ == "__main__":
    main()
