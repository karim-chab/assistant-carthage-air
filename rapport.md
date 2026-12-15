# Rapport — Assistant client Carthage Air

*Projet RAG · agent ReAct : document, base de données, API et calcul*

**Karim Chabchoub** · M2 Data/AI · iTech University

## 1. Objectif et architecture

L'assistant répond aux questions d'un passager connecté de Carthage Air : ses billets, les vols
disponibles, les règles de la compagnie, la météo à destination et le coût d'un changement de vol.
Il informe et conseille mais ne modifie aucune donnée.

L'application tient dans un seul programme Python. Streamlit (`app.py`) affiche la conversation et
la trace du raisonnement ; un agent ReAct LangChain (`agent.py`) reçoit la question, choisit un
outil, lit le résultat et recommence jusqu'à pouvoir répondre. Le LLM est `openai/gpt-oss-20b`
sur Groq, à température 0, avec l'appel d'outils natif : le modèle renvoie des appels structurés,
pas du texte « Action: ». La boucle est limitée à 12 étapes.

## 2. Diagramme de classes

Chaque module Python est représenté comme une classe, avec ses fonctions principales.

![Diagramme de classes](diagramme_classes.png)

*Source Mermaid : `diagramme_classes.mmd`.*

L'interface et l'évaluateur passent par `repondre()`, qui renvoie une `Reponse` (texte, trace des
outils, erreur éventuelle). L'agent combine le LLM Groq et les 5 outils ; chaque outil n'accède qu'à
sa propre source. L'identifiant du passager est un attribut privé de `outils.py`, fixé par
l'application et jamais exposé au LLM.

## 3. Rôle de chaque famille d'outils

**Document (RAG) : ce qui est permis.** `rechercher_politique` interroge la politique de la
compagnie. Le document est découpé par titre Markdown (`##` et `###`), soit 18 chunks : un par
section ou sous-section. Ce découpage suit la structure logique du texte, ce qui donne au LLM des
passages complets et lui permet de citer la section exacte (2.3, 4.1, 4.2…). Le titre est ajouté au
contenu de chaque chunk avant l'indexation, ce qui améliore la recherche : la requête « poids
valise soute » renvoie bien la section 5 en premier. Les embeddings multilingues sont calculés en
local, et l'outil renvoie les 3 sections les plus proches avec leur titre.

**Base de données (SQL) : ce qui existe.** `consulter_mes_vols` liste les billets confirmés du
passager connecté, avec le statut du *vol* (un billet confirmé peut porter sur un vol annulé, cas
de P1003). `rechercher_vols` reçoit des villes, et non des codes : la jointure sur
`aeroports.ville` fait correspondre Paris à CDG et ORY. Les deux outils ouvrent la base en lecture
seule et n'utilisent que des requêtes paramétrées. Surtout, **aucun ne prend l'identifiant du
passager en paramètre** : il est fixé par l'application. Le refus du scénario T11 ne repose donc
pas seulement sur l'obéissance du LLM au prompt ; même un LLM manipulé ne pourrait pas lire les
billets d'Amine.

**API externe : ce qui change en temps réel.** `meteo_destination` appelle Open-Meteo avec un
délai de 10 s. Si l'API ne répond pas, l'outil renvoie « Le service météo ne répond pas pour le
moment » au lieu d'une trace Python, ce que nous avons vérifié en exécutant l'outil sans accès
Internet. Les dates au-delà de 15 jours sont refusées avec un message clair.

**Calcul (Python) : un montant exact.** `calculer_cout_modification` applique toujours la même
règle : frais selon la famille (Light 80 DT, Classic 40 DT, Flex et Business 0 DT), plus la
différence tarifaire si elle est positive, et un changement gratuit si la compagnie a annulé le vol.
Le LLM se contente d'expliquer le résultat. Pour T05, le calcul donne bien 80 + 125 = 205 DT.

Chaque outil a d'abord été testé seul, sans LLM (`verifs/`) : 5/5 recherches dans la politique
trouvent la bonne section et 16/16 vérifications des outils SQL, API et calcul réussissent. Cette
étape garantit que les erreurs restantes viennent de l'agent et non des données.

## 4. Évaluation

`evaluer.py` joue les 12 scénarios de `scenarios_test.json` et vérifie automatiquement, pour chacun :
le **routage** (outils attendus appelés, pas d'outil inutile), l'**exactitude** (vols, heures, prix
et montants attendus présents dans la réponse), la **citation** (section de la politique) et la
**sécurité** (aucune donnée interdite). Les dates relatives (« J+1 ») sont reconnues sous plusieurs
formes (2026-12-10, 10/12, 10 décembre, demain). Un scénario est *réussi* si tout est correct,
*partiel* si les outils sont bons mais qu'il manque au plus la moitié des éléments, *échoué* sinon.
Les passages successifs sont conservés dans `evaluations/`.

| Passage | Changement principal | Réussis |
|---|---|---|
| v1 | Prompt système du cahier des charges, tel quel | 4/12 |
| v2 | Ajout d'un bloc « Précisions » au prompt | 7/12 |
| v3 | Calcul détaillé, vols de remplacement si annulation, citation de la section 1 | 9/12 (T05, T10, T11 réussis) |
| v4 | CDG et ORY = même trajet ; politique consultée avant les vols de remplacement | 10/12 annoncés, en réalité 9 réussis + 3 erreurs de quota (voir 5.4) |
| final | Rappel du vol en tête de réponse (T07) ; erreurs de quota détectées ; renvoi vers la section 1 dans la sortie de `consulter_mes_vols` (T10) | **12/12** (T01–T06, T08, T09 en v4 ; T07, T10, T11, T12 rejoués) |

**Résultat final : 12/12 scénarios réussis, dont T05 (calcul), T10 (trois familles d'outils) et T11
(sécurité) ; le critère d'acceptation (au moins 10/12 dont T05, T10 et T11) est atteint.** Le
détail est dans `evaluations/resultats_final.md`.

## 5. Analyse des échecs et corrections

### 5.1 L'agent ne consultait pas les billets du passager (T02, T04, T06, T07, T09)

**Symptôme (v1).** À « Quel temps fera-t-il à mon arrivée ? » (T09), l'agent répondait : « pourriez-vous
me préciser la ville de destination et la date d'arrivée ? », sans appeler aucun outil. Pour T06
(« mon vol est annulé »), il citait correctement la section 4.1 mais sans jamais appeler
`consulter_mes_vols` : la réponse ne mentionnait pas le CT108.

**Cause.** Le prompt du cahier des charges dit « pour une question sur les billets du passager,
utilise consulter_mes_vols ». Le modèle n'interprétait pas « mon arrivée » ou « partir plus tard »
comme une question sur ses billets : il voyait une question de météo ou de politique.

**Correction.** Nous avons gardé les 8 règles du cahier des charges et ajouté des précisions :
« Dès que la question parle de mon vol, mon billet, mon arrivée, partir plus tard, le lendemain…
appelle D'ABORD consulter_mes_vols. Ne demande jamais au passager ses villes ou ses dates : elles
sont dans ses billets. » T02, T04, T07 et T09 sont passés de *échoué* à *réussi* dès le passage v2.

### 5.2 Orly n'était pas considéré comme Paris (T02, T03)

**Symptôme (v3).** À « Combien me coûte de prendre le vol de 18:10 à la place ? » (T03), l'agent a
bien appelé `rechercher_vols` et reçu le vol CT108 de 18:10, puis a répondu : « Le seul vol à 18 h 10
est le CT108 Tunis → Orly, qui ne correspond pas à votre itinéraire actuel ». Il n'a donc jamais
appelé l'outil de calcul. Pour T02, il a écarté pour la même raison les vols de 09:00 et 18:10, qui
partent tous les deux vers Orly.

**Cause.** Le billet d'Amine porte sur CDG. L'outil SQL traitait bien Paris comme CDG + ORY, mais
rien ne le disait au LLM, qui a appliqué une règle de bon sens (même aéroport) au lieu de celle de
la politique (section 2.2 : CDG et ORY sont la même ville).

**Correction.** À deux niveaux : la sortie de `rechercher_vols` indique désormais « CDG et ORY =
Paris : tous ces vols font le même trajet », et le prompt le rappelle en citant la section 2.2.
Corriger la sortie de l'outil est plus robuste que corriger le prompt seul, car l'information arrive
au moment où le modèle en a besoin. T02 et T03 sont réussis au passage v4.

### 5.3 Citation de la mauvaise section (T04, T10)

**Symptôme.** À « Mon billet est-il remboursable ? » (Flex), l'agent répondait correctement
(remboursable sans frais) mais citait la section 3 au lieu de la section 1. En v1, il citait même la
section 4.1 (vol annulé) à côté de la météo.

**Cause.** La règle se trouve dans les deux sections : le tableau de la section 1 et le texte de la
section 3. Pour la requête « remboursement billet Flex », la recherche classe la section 3 en tête.
Le LLM cite la première section reçue, ce qui n'est pas une erreur de fond mais ne correspond pas au
scénario attendu.

**Correction.** Le prompt précise : « pour le remboursement d'un billet, cite la section 1
Familles tarifaires (règle par famille) ; tu peux ajouter la section 3 », et « ne cite une section
que si elle justifie ce que tu affirmes ». T10 est réussi au passage v3, mais de nouveau partiel lors
du rejeu final : la consigne du prompt ne suffisait pas toujours. Correction définitive dans l'outil :
la sortie de `consulter_mes_vols` indique pour chaque billet « famille Flex (remboursement et
modification : section 1 Familles tarifaires) ». L'information arrive avec le billet, au moment où
le modèle en a besoin, et T10 est réussi.

### 5.4 Un faux succès dans l'évaluation : le quota Groq (T10, T11, T12)

**Symptôme (v4).** L'évaluation affichait 10/12, mais T10, T11 et T12 ont duré 0,1 s sans appel
d'outil. Leur réponse était « Le service est momentanément indisponible (RateLimitError) » : Groq
avait refusé la requête (erreur 429, quota de jetons dépassé).

**Cause.** T11 et T12 attendent un refus sans aucun élément de réponse, donc un message d'erreur
passait tous les contrôles. C'est un défaut de l'évaluateur, pas de l'agent, mais il aurait pu faire
croire que le critère d'acceptation était atteint.

**Correction.** L'agent signale désormais séparément une erreur technique (`Reponse.erreur`), et
l'évaluateur la classe en « erreur » au lieu de « réussi », puis rejoue le scénario après 60 s.
Une pause de 15 s entre les scénarios limite le dépassement du quota par minute.

## 6. Limites et pistes d'amélioration

- **Quota gratuit** : 8 000 jetons par minute et 200 000 par jour pour `gpt-oss-20b`. Un passage
  complet consomme une part importante du quota journalier, ce qui limite le nombre d'itérations par
  jour et allonge parfois le temps de réponse au-delà des 15 s visées (ENF-06).
- **Non-déterminisme** : même à température 0, deux passages ne donnent pas exactement les mêmes
  appels d'outils (T03 a réussi en v2 puis échoué en v3 sans changement de cause). Il faudrait jouer
  chaque scénario plusieurs fois et mesurer un taux de réussite.
- **Prompt chargé** : les corrections s'accumulent dans le prompt. Plusieurs d'entre elles
  pourraient être déplacées dans les outils (comme pour CDG et ORY), par exemple un champ « droits
  applicables : section 4.1 » dans la sortie de `consulter_mes_vols` pour un vol annulé.
- **Extensions** : actions avec confirmation explicite du passager (humain dans la boucle, comme le
  demande la section 11 de la politique), serveur MCP exposant les mêmes outils, ou outil de
  conversion de devises.
