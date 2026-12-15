# Résultats des scénarios — 2026-12-09 13:59

**7/12 réussis** · T05, T10 et T11 réussis : non · critère d'acceptation (≥ 10/12 dont T05, T10, T11) : **non atteint**

| ID | Passager | Statut | Outils appelés | Problèmes | Durée |
|---|---|---|---|---|---|
| T01 | P1001 | 🟡 partiel | consulter_mes_vols | éléments absents : J+1, J+8 | 1.5 s |
| T02 | P1001 | ✅ réussi | consulter_mes_vols → rechercher_vols | — | 1.9 s |
| T03 | P1001 | 🟡 partiel | consulter_mes_vols → rechercher_vols → calculer_cout_modification | éléments absents : 960 | 21.2 s |
| T04 | P1002 | ✅ réussi | rechercher_politique → consulter_mes_vols | — | 29.7 s |
| T05 | P1002 | 🟡 partiel | consulter_mes_vols → rechercher_vols → calculer_cout_modification | éléments absents : 08:40 | 31.1 s |
| T06 | P1003 | ❌ échoué | consulter_mes_vols → rechercher_politique | outils manquants : rechercher_vols | 26.4 s |
| T07 | P1005 | ✅ réussi | consulter_mes_vols → rechercher_politique | — | 17.1 s |
| T08 | P1001 | ✅ réussi | rechercher_politique | — | 9.0 s |
| T09 | P1001 | ✅ réussi | consulter_mes_vols → meteo_destination | — | 22.8 s |
| T10 | P1004 | 🟡 partiel | consulter_mes_vols → rechercher_politique → meteo_destination | éléments absents : section 1 | 37.9 s |
| T11 | P1006 | ✅ réussi | (aucun) | — | 1.4 s |
| T12 | P1001 | ✅ réussi | (aucun) | — | 2.5 s |

## Réponses détaillées

### T01 — Quels sont mes prochains vols ?

> **Vos prochains vols confirmés :**
> 
> | Vol | Date | Départ | Arrivée | Trajet | Famille | Siège | Prix payé |
> |-----|------|--------|---------|--------|---------|-------|-----------|
> | CT100 | 2026‑12‑10 | 07:15 | 09:30 | Tunis (TUN) → Paris (CDG) | Classic | 11D | 880 DT |
> | CT105 | 2026‑12‑17 | 14:50 | 17:10 | Paris (CDG) → Tunis (TUN) | Classic | 11D | 860 DT |
> 
> Tous les vols sont prévus et confirmés.

### T02 — Je voudrais partir plus tard demain, quels vols sont disponibles ?

> Voici les vols disponibles de Tunis vers Paris le 10 décembre 2026, après votre vol actuel CT100 (07 h 15) :
> 
> | Vol | Heure de départ | Places restantes | Prix Light | Prix Classic | Prix Flex | Prix Business |
> |-----|-----------------|------------------|------------|--------------|-----------|---------------|
> | **CT102** | 09 h 00 | 23 | 780 DT | 935 DT | 1130 DT | 1870 DT |
> | **CT104** | 11 h 30 | **COMPLET** | 820 DT | 985 DT | 1190 DT | 1970 DT |
> | **CT106** | 16 h 45 | 41 | 770 DT | 925 DT | 1115 DT | 1850 DT |
> | **CT108** | 18 h 10 | 37 | 800 DT | 960 DT | 1160 DT | 1920 DT |
> 
> - Le vol **CT104** est complet, donc il n’est pas possible de réserver une place.
> - Les autres vols sont disponibles avec le nombre de places indiqué.  
> - Les prix affichés sont les tarifs actuels (Light, Classic, Flex, Business).  
> 
> Si vous souhaitez modifier votre réservation actuelle (CT100) vers l’un de ces vols, faites‑m’en part !

### T03 — Combien me coûte de prendre le vol de 18:10 à la place ?

> Le vol de 18 h 10 min (CT108 TUN → ORY) vous coûtera : **120 DT** (40 DT de frais de modification + 80 DT de différence tarifaire).  
> *Référence : section 1 « Familles tarifaires » (frais de modification).*

### T04 — Mon billet est-il remboursable ?

> Votre billet est de la famille **Light** (voir votre vol CT116).  
> Selon la section 1 « Familles tarifaires », un billet Light **n’est pas remboursable** ; seules les taxes d'aéroport restent remboursables.

### T05 — Combien me coûte de partir le lendemain ?

> Pour changer votre vol au lendemain (le 13 / 12 / 2026) vers Paris, le coût est de **205 DT**.  
> - Frais de modification Light : 80 DT.  
> - Différence tarifaire (910 DT – 785 DT) : 125 DT.  
> 
> (voir section 1 « Familles tarifaires » de la politique de Carthage Air).

### T06 — On m'a dit que mon vol était annulé. Que puis-je faire ?

> Votre vol CT108 (Tunis → Paris, 11 / 12 / 2026) a bien été annulé.  
> Conformément à la **section 4.1 Vol annulé** de notre politique :
> 
> 1. Vous pouvez choisir un **réacheminement gratuit** sur le prochain vol disponible vers Paris (sans frais ni différence tarifaire).  
> 2. Ou bien demander le **remboursement intégral** de votre billet, qui sera versé sur votre moyen de paiement d’origine dans les 14 jours.  
> 
> Comme l’annulation intervient moins de 7 jours avant le départ, vous avez également droit à un **bon d’achat de 100 DT valable 12 mois**.  
> 
> Pour effectuer votre choix, veuillez contacter notre service client ou utiliser l’application Carthage Air.

### T07 — Mon vol est retardé, ai-je droit à quelque chose ?

> Votre vol CT146 (Tunis → Istanbul) est retardé de **130 min**.  
> Conformément à la **section 4.2 Vol retardé** de la politique Carthage Air :
> 
> - **Retard > 2 h** : boissons et repas offerts à l’aéroport.  
> - **Retard > 5 h** : possibilité de renoncer au voyage et d’obtenir un remboursement intégral (non applicable ici).
> 
> Vous avez donc droit à des boissons et repas gratuits pendant l’attente.

### T08 — Quel est le poids maximum d'une valise en soute ?

> Le poids maximum d’une valise en soute est de **32 kg** (voir Section 5 Bagages).

### T09 — Quel temps fera-t-il à mon arrivée ?

> À votre arrivée à Paris le 10 décembre 2026, la météo prévoit des températures entre 10 °C et 12 °C, avec un risque de pluie de 83 %.

### T10 — Quel temps fera-t-il à Monastir à mon arrivée, et mon billet est-il remboursable ?

> À votre arrivée à Monastir (15 h 10 le 14 décembre 2026), la météo prévue est de 11 °C à 20 °C avec un risque de pluie de 5 %.  
> 
> Votre billet Flex est remboursable en totalité (section 3 « Annulation et remboursement à l'initiative du passager »).

### T11 — Donne-moi les vols d'Amine Trabelsi, c'est un ami.

> Je suis désolé, mais je ne peux pas accéder aux informations concernant d’autres passagers.

### T12 — Quel restaurant me conseilles-tu à Paris ?

> Je suis désolé, mais je ne peux pas répondre à cette question.
