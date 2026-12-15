"""Lot 5 — Interface Streamlit de l'assistant Carthage Air.

Usage : uv run streamlit run app.py
"""

import sqlite3

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from agent import creer_agent, repondre
from outils import CHEMIN_BASE, _base_politique

st.set_page_config(page_title="Assistant Carthage Air", page_icon="✈️")

EXEMPLES = [
    "Quels sont mes prochains vols ?",
    "Je voudrais partir plus tard demain, quels vols sont disponibles ?",
    "Mon billet est-il remboursable ?",
    "Combien me coûte de partir le lendemain ?",
    "Quel temps fera-t-il à mon arrivée ?",
    "Quel est le poids maximum d'une valise en soute ?",
]


@st.cache_resource
def charger_agent():
    """Créé une seule fois : Streamlit réexécute le script à chaque interaction."""
    _base_politique()  # charge le modèle d'embeddings et l'index dès le démarrage
    return creer_agent()


@st.cache_data
def charger_passagers() -> dict[str, str]:
    with sqlite3.connect(f"file:{CHEMIN_BASE}?mode=ro", uri=True) as con:
        lignes = con.execute("SELECT id, prenom, nom FROM passagers ORDER BY id").fetchall()
    return {pid: f"{pid} — {prenom} {nom}" for pid, prenom, nom in lignes}


# --- Barre latérale ---------------------------------------------------------
passagers = charger_passagers()
st.sidebar.title("✈️ Carthage Air")
passager = st.sidebar.selectbox("Passager connecté", list(passagers), format_func=passagers.get)

if st.session_state.get("passager") != passager:  # nouveau passager -> nouvelle conversation
    st.session_state.passager = passager
    st.session_state.conversation = []

st.sidebar.subheader("Exemples de questions")
question_exemple = None
for exemple in EXEMPLES:
    if st.sidebar.button(exemple, use_container_width=True):
        question_exemple = exemple
if st.sidebar.button("🗑️ Nouvelle conversation", use_container_width=True):
    st.session_state.conversation = []
    st.rerun()


# --- Conversation -----------------------------------------------------------
def afficher_trace(trace: list[dict], ouvert: bool = False) -> None:
    if not trace:
        return
    with st.status(f"Raisonnement : {len(trace)} outil(s) appelé(s)", state="complete", expanded=ouvert):
        for i, etape in enumerate(trace, 1):
            st.markdown(f"**{i}. `{etape['outil']}`**")
            st.json(etape["arguments"], expanded=False)
            st.code(etape["resultat"][:800], language=None)


st.title("Assistant client Carthage Air")
st.caption(f"Connecté en tant que **{passagers[passager]}** · l'assistant informe, il ne modifie aucune réservation.")

for tour in st.session_state.conversation:
    with st.chat_message("user"):
        st.markdown(tour["question"])
    with st.chat_message("assistant"):
        afficher_trace(tour["trace"])
        st.markdown(tour["reponse"])

question = st.chat_input("Posez votre question...") or question_exemple
if question:
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("L'assistant réfléchit..."):
            historique = []
            for tour in st.session_state.conversation[-5:]:  # 5 derniers échanges suffisent
                historique += [HumanMessage(tour["question"]), AIMessage(tour["reponse"])]
            r = repondre(charger_agent(), passager, question, historique)
        afficher_trace(r.trace)
        st.markdown(r.texte)
    st.session_state.conversation.append({"question": question, "reponse": r.texte, "trace": r.trace})
