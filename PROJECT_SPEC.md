# TravelAgent — A Domain-Specific Agent Harness for Intelligent and Constraint-Aware Travel Planning

## Question du projet 1

Un contrôleur qui limite les outils accessibles au modèle, valide les résultats et demande les précisions utiles améliore-t-il le succès des demandes de voyage et réduit-il les appels inutiles à modèle et données comparables ?

Le MVP vise les recherches ciblées et les voyages aller-retour de Paris à Rome, Barcelone ou Lisbonne pour des adultes, en EUR. L’utilisateur doit pouvoir préciser ses contraintes, modifier un programme et comprendre les estimations. Les paiements, réservations et données sensibles sont exclus.

## Couverture du sujet

| Exigence | Disponible au jour 1 | Cible à démontrer |
|---|---|---|
| Compréhension et choix d’au moins trois compétences | Formulaire, quatre fonctions dans registry.SKILLS | Texte libre, intention proposée par Ollama et vérifiée |
| Outils et recherche | Registre tools, Pydantic, catalogue sourcé synthétique | Adaptateurs à délai borné, recherche documentaire si utile |
| Construction du contexte | context vérifie les champs et la route | Sélection des contraintes, résultats utiles et sources |
| État persistant et workflow | Séquence Python, instantanés SQLite | LangGraph, reprise par session et modification |
| Contrôle et intervention humaine | Budget, capacité, clarification, limites et nouvelles tentatives | Validation finale indépendante, consentement avant assouplissement, boucle de correction bornée |
| Traces et démonstration | CLI, Streamlit, JSON, notebook de développement | Rejeu d’inférence documenté, succès et panne récupérée |
| Comparaison expérimentale | Sept cas annotés de développement et script de rejeu | Baseline, au moins 20 tests distincts, sorties et analyse |

## Protocole à figer avant les essais

1. Utiliser uniquement `evaluation/dev.json` pour ajuster les composants. `python -m evaluation.replay` vérifie le statut, le code et la séquence réelle des outils, avec injection de panne. Ces contrôles de régression ne mesurent pas la performance du futur modèle.
2. Chaque membre livre cinq situations inédites dans `evaluation/test/pN.json`. P2 déduplique et gèle les 20 cas avant J5. Couvrir requêtes simples, séjours complets, ambiguïtés, champs absents, budget impossible, capacité, panne transitoire et durable. Pour chaque cas conserver identifiant, texte utilisateur, contraintes de référence cachées, outils nécessaires et facultatifs, répétitions permises, panne injectée, clarification ou action attendue, critères de résultat et seuil budgétaire. Les étiquettes ne sont jamais fournies au modèle.
3. P1 crée une baseline à extraction par prompt simple et pipeline fixe. Exposer les mêmes données et calculs de prix aux deux systèmes. Figer modèle, version, température, machine, scénario de panne et plafonds. Isoler la mémoire par cas, alterner l’ordre, répéter si possible et indiquer les écarts de protocole. Une indisponibilité du LLM doit apparaître dans les limites.
4. Archiver par système et cas le texte anonymisé, les réponses brutes, les traces, le temps monotone, la version du code et les paramètres. Utiliser `evaluation/runs/` en local puis sélectionner des preuves nettoyées pour le rendu. Examiner les désaccords en binôme sur la même grille.

| Indicateur | Définition |
|---|---|
| Task Success Rate | Cas satisfaisant tous les critères annotés / cas évalués, y compris refus ou clarification attendus |
| Tool Error Rate | Tentatives d’outil en erreur / tentatives, avec détail des pannes injectées |
| Unnecessary Tool Calls | Nombre d’appels hors ensemble autorisé ou en excès par cas, puis moyenne |
| Budget Compliance Rate | Propositions chiffrées sous plafond après recalcul / propositions avec plafond. Suivre aussi les absences de proposition |
| Recovery Rate | Cas avec panne récupérable résolus / cas avec panne récupérable |
| Clarification Accuracy | Décisions correctes de demander ou poursuivre, champs requis inclus / cas annotés |
| Latency | Médiane et p95 en ms de bout en bout hors attente humaine, chargement à froid signalé |

Afficher numérateurs et dénominateurs. Marquer les ratios indéfinis comme non applicables. Comparer les résultats appariés, décrire les échecs représentatifs et discuter la petite taille de l’échantillon. Aucune performance comparative disponible au jour 1.

## Rendu et pondération

- Rapport de 10 pages maximum avec problème, architecture illustrée, workflow, données, modèle, essais, résultats, limites et pistes. Détailler contributions et usage des assistants IA.
- Instantané Git figé avec code modulaire, tests, versions, configuration exemple et instructions sans identifiants confidentiels.
- Application Streamlit et notebook, vidéo de 5 à 8 minutes montrant réussite, trace, ambiguïté ou panne. Prévoir un rejeu hors ligne si l’inférence est inaccessible.
- Jeu annoté, baseline et harness, scripts ou notebook, sorties brutes nettoyées, métriques et traces représentatives.
- Environ 10 à 15 diapositives avec cas d’usage, architecture, résultats, un échec et conclusions. Les quatre membres prennent la parole et savent justifier leurs choix.

Barème sur 100 puis division par cinq. Évaluation et analyse 20 %, fonctionnement métier 15 %, architecture et contrôle 15 %, reproductibilité, tests et protection 15 %, démo et reprise 15 %, code et rapport 10 %, présentation et compréhension 10 %. Vérifier collectivement l’inscription des quatre membres au tableau du cours, échéance indiquée avant le 13 novembre.
