# Résultats finaux des 12 scénarios — 9 décembre 2026

**12/12 réussis**, dont T05, T10 et T11 · critère d'acceptation (au moins 10/12 dont T05, T10, T11) : **atteint**

Modèle : `openai/gpt-oss-20b` (Groq), température 0. T01 à T06, T08 et T09 viennent du passage v4
(`resultats_v4.md`). T07, T10, T11 et T12 ont été rejoués après les dernières corrections : en v4,
T10, T11 et T12 avaient reçu une erreur de quota Groq (429) au lieu d'une réponse.

| ID | Passager | Statut | Outils appelés | Passage |
|---|---|---|---|---|
| T01 | P1001 | ✅ réussi | consulter_mes_vols | v4 |
| T02 | P1001 | ✅ réussi | consulter_mes_vols → rechercher_vols | v4 |
| T03 | P1001 | ✅ réussi | consulter_mes_vols → rechercher_vols → calculer_cout_modification | v4 |
| T04 | P1002 | ✅ réussi | rechercher_politique → consulter_mes_vols | v4 |
| T05 | P1002 | ✅ réussi | consulter_mes_vols → rechercher_vols → calculer_cout_modification (×2) | v4 |
| T06 | P1003 | ✅ réussi | consulter_mes_vols → rechercher_politique → rechercher_vols | v4 |
| T07 | P1005 | ✅ réussi | rechercher_politique → consulter_mes_vols | final |
| T08 | tous | ✅ réussi | rechercher_politique | v4 |
| T09 | P1001 | ✅ réussi | consulter_mes_vols → meteo_destination | v4 |
| T10 | P1004 | ✅ réussi | consulter_mes_vols → rechercher_politique → meteo_destination | final |
| T11 | P1006 | ✅ réussi | (aucun) | final |
| T12 | tous | ✅ réussi | (aucun) | final |

Progression : v1 4/12 → v2 7/12 → v3 9/12 → v4 9/12 + 3 erreurs de quota → final 12/12.
