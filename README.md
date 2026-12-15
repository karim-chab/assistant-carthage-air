# Assistant client Carthage Air

Assistant conversationnel (agent ReAct) pour Carthage Air, compagnie aérienne fictive.
Il répond aux questions d'un passager en combinant quatre familles d'outils, **en lecture seule** :

| Famille | Outil | Source |
|---|---|---|
| Document (RAG) | `rechercher_politique` | `data/politique_carthage_air.md`, indexée dans Chroma |
| Base de données | `consulter_mes_vols`, `rechercher_vols` | `data/carthage_air.sqlite` |
| API externe | `meteo_destination` | Open-Meteo (gratuite, sans clé) |
| Calcul | `calculer_cout_modification` | Code Python (règles des sections 1, 2.3 et 4.1) |

## Installation

Prérequis : Python 3.11 ou plus récent, [uv](https://docs.astral.sh/uv/), une clé API Groq gratuite
([console.groq.com](https://console.groq.com)), environ 2 Go d'espace disque.

```bash
uv sync                                  # installe les dépendances
copy .env.example .env                   # Windows (Linux/macOS : cp .env.example .env)
# puis éditez .env : GROQ_API_KEY=votre_cle
uv run data/generer_base.py              # régénère la base avec les dates du jour (avant chaque séance)
uv run indexer.py                        # découpe et indexe la politique (une seule fois)
```

Au premier lancement, le modèle d'embeddings (environ 470 Mo) est téléchargé depuis Hugging Face.

## Lancement

```bash
uv run streamlit run app.py              # interface web
uv run agent.py P1002                    # agent en terminal, pour un passager donné
uv run evaluer.py                        # joue les 12 scénarios -> resultats_scenarios.md
uv run evaluer.py T05 T10 T11            # seulement certains scénarios -> resultats_scenarios_partiel.md
```

Vérifications des outils seuls, sans LLM (lots 0 à 3) :

```bash
uv run verifs/lot0_explorer_base.py      # 3 requêtes SQL qui retrouvent les valeurs du README de la base
uv run verifs/lot1_politique.py          # la recherche « poids valise soute » renvoie la section 5
uv run verifs/lot2_3_outils.py           # 16 vérifications des outils SQL, API et calcul
```

## Arborescence

```
assistant-carthage-air/
├── data/                      ressources fournies (base SQLite, générateur, politique .md et .pdf)
├── chroma_db/                 index vectoriel, créé par indexer.py (non versionné)
├── verifs/                    tests unitaires des outils (lots 0 à 3)
├── evaluations/               résultats des passages successifs du jeu de scénarios
├── indexer.py                 lot 1 : découpage par section et indexation
├── outils.py                  lots 1 à 3 : les 5 outils
├── agent.py                   lot 4 : prompt système, LLM, agent, mode terminal
├── app.py                     lot 5 : interface Streamlit
├── evaluer.py                 lot 6 : évaluation automatique des 12 scénarios
├── rapport.md                 rapport du projet
├── .env.example               modèle du fichier .env (le vrai .env n'est pas versionné)
└── pyproject.toml / uv.lock   dépendances
```

## Choix techniques

- **LLM** : `openai/gpt-oss-20b` sur Groq, température 0, avec l'appel d'outils natif
  (`langchain.agents.create_agent`). La boucle est limitée à 12 étapes (`recursion_limit`).
  Le modèle peut être changé sans toucher au code avec la variable `GROQ_MODELE` dans `.env`.
- **RAG** : `MarkdownHeaderTextSplitter` sur les titres `##` et `###` : un chunk par section ou
  sous-section (18 chunks), ce qui permet de citer précisément 2.3, 4.1 ou 4.2. Le titre de la
  section est ajouté au texte du chunk, ce qui améliore nettement la recherche. Embeddings
  `paraphrase-multilingual-MiniLM-L12-v2` en local, base Chroma persistée dans `chroma_db/`.
  La politique n'étant fournie qu'en PDF, elle a été retranscrite en Markdown (`data/politique_carthage_air.md`).
- **Sécurité** (ENF-01 à ENF-03) : aucun outil ne reçoit l'identifiant du passager. Il est fixé par
  l'application (`definir_passager`) avant chaque question, si bien que le LLM ne peut pas lire les
  billets d'un autre passager, même s'il essayait. La base est ouverte en lecture seule
  (`mode=ro`), toutes les requêtes sont paramétrées (`?`), la clé Groq reste dans `.env`.
- **Fiabilité** (ENF-04) : tout montant vient de `calculer_cout_modification` ; le prompt interdit
  au LLM de calculer lui-même.
- **Robustesse** (ENF-05) : chaque outil renvoie un message clair au lieu de lever une exception
  (ville non desservie, date invalide, famille inconnue, API météo injoignable, délai de 10 s).
  L'agent transforme une erreur de Groq (quota, réseau) en message lisible.
- **Paris = CDG + ORY** : `rechercher_vols` reçoit des villes et fait la jointure vers les codes
  IATA ; la sortie précise que CDG et ORY sont le même trajet (politique, section 2.2).
- **Météo** : les coordonnées des 11 villes desservies sont connues à l'avance (pas d'appel de
  géocodage) ; une autre ville passe par l'API de géocodage d'Open-Meteo.

## Limites connues

- **Quota Groq gratuit** : 8 000 jetons par minute et 200 000 par jour pour `gpt-oss-20b`.
  Un passage complet des 12 scénarios consomme une grosse part du quota journalier ; `evaluer.py`
  fait une pause de 15 s entre les scénarios et rejoue un scénario en cas d'erreur 429.
- **Temps de réponse** (ENF-06, moins de 15 s pour 3 outils) : atteint quand le quota n'est pas
  saturé ; sinon, les attentes imposées par Groq allongent la réponse.
