# Travailler à quatre

Garder `main` stable, avec des branches courtes `feat/p1-routing`, `feat/p2-tools`, `feat/p3-context` et `feat/p4-planning`. Une branche d’intégration permanente alourdirait cette semaine. Intégrer chaque jour par petite pull request relue par un autre membre après CI verte. Synchroniser main avant de créer sa branche.

```sh
git switch main
git pull --ff-only
git switch -c feat/p1-routing
```

Adapter le nom de branche. Coordonner les changements de contrats avant de modifier les consommateurs. P1 intègre les dépendances communes. Chaque membre crée ses tests dans un fichier distinct et fournit cinq scénarios annotés dans son propre fichier `evaluation/test/pN.json` selon [le protocole](PROJECT_SPEC.md). Chacun documente ses choix et l’usage de l’IA, analyse un échec et prépare sa partie du rapport, des diapositives et de la présentation.

## P1 · Agent et transport

Possède `travelagent/harness.py`, `store.py`, `skills/transport.py`, les futurs modules LLM et `evaluation/baseline.py`. Utiliser les outils locaux et une réponse structurée simulée pour commencer. Conserver run, State et les traces. Se coordonner avec P3 pour le contexte et P2 pour les outils. Priorité au routage et à la baseline avant toute API de vol.

Validation dans `tests/test_transport.py` et `tests/test_workflow.py`. Une recherche de vol ne consulte aucun logement. Une reprise conserve le budget de la bonne session. Une décision interdite est rejetée. Fournir le diagramme du workflow et les paramètres du modèle.

**Prompt à copier**

> Je suis P1 de TravelAgent. Lis AGENTS.md, TEAM_TASKS.md et les contrats. Lance les tests puis implémente une première route texte vers Request derrière une interface injectable, avec un faux modèle déterministe et des tests de clarification et de vol seul. Préserve run et SQLite. Prépare ensuite la baseline fixe avec les mêmes outils. Coordonne les dépendances LangGraph et Ollama, garde le mode offline par défaut. Explique les choix et les limites.

## P2 · Audit des sources, outils et logement

### Première mission · 2 à 3 heures au début de J2

Évaluer rapidement les six sources pour aider l’équipe à choisir lesquelles intégrer. Pendant cet audit, les autres membres avancent avec le catalogue simulé.

| Source à examiner | Point à vérifier en priorité | Responsable de l’intégration |
|---|---|---|
| SerpApi Google Flights | Prix aller-retour, dates et nombre d’adultes | P1 |
| SerpApi Google Hotels | Prix par nuit ou par séjour, capacité et disponibilité | P2 |
| Inside Airbnb | Villes couvertes, date des relevés et colonnes exploitables | P2 |
| OpenStreetMap / Overpass | Catégories et coordonnées des lieux | P3 |
| Open-Meteo | Horizon des prévisions et distinction avec les historiques | P3 |
| Wikivoyage | Extraits utiles au RAG, attribution et réutilisation | P3 |

Pour chaque source, vérifier la couverture de Rome, Barcelone et Lisbonne, le coût, les quotas, la clé requise, le format, la qualité des données, la facilité d’accès en Python et les droits de stockage hors ligne et de redistribution. Si possible, effectuer un appel gratuit ou charger un petit extrait. Si un accès manque, documenter la limite et passer à la suite.

**Livrables à produire par P2**

- `docs/DATA_SOURCES.md` avec une ligne par source, le lien officiel, la date de vérification, les points testés ou seulement documentés, les inconnues et une recommandation motivée (retenir, reporter ou écarter).
- `notebooks/data_exploration.ipynb` avec les essais reproductibles. Isoler les appels réseau dans des cellules à lancer explicitement et retirer les clés des sorties.
- `data/samples/` pour les petits extraits anonymisés dont la redistribution est autorisée. Sinon, indiquer comment reproduire l’essai sans publier les données.

P4 utilise les résultats normalisés pour le planning et l’affichage. P2 partage ses conclusions dès la fin du créneau puis reprend ses tâches techniques.

### Deuxième mission · Outils et logement

Possède `travelagent/tools.py`, `offline.py`, `skills/accommodation.py` et `evaluation/dev.json`. L’interface de départ associe fetch(Request) à un TypeAdapter. Injecter une fonction temporairement indisponible via replace. Laisser P1 et P3 développer leurs adaptateurs dans des fichiers séparés. Centraliser les cas annotés et vérifier leur indépendance.

Validation dans `tests/test_tools.py` et `tests/test_accommodation.py`. Tester capacité, disponibilité, coût total du séjour, délai dépassé, sortie invalide, nombre de tentatives et trace. Préparer la description des sources, dates et limites.

**Prompt à copier**

> Je suis P2 de TravelAgent. Lis AGENTS.md, TEAM_TASKS.md et DATA_CONTRACTS.md. Commence par l’audit de 2 à 3 heures des six sources listées dans ma section. Produis docs/DATA_SOURCES.md et notebooks/data_exploration.ipynb. Distingue les essais réels des informations documentaires et signale les accès bloqués. Ne conserve dans data/samples/ que les extraits anonymisés et redistribuables. Laisse les intégrations de vols à P1 et celles des activités, de la météo et du RAG à P3. Ensuite, teste le Runner et ajoute un adaptateur de logement interchangeable avec le catalogue local et des tests de panne, de délai et de capacité. Préserve registry et le mode hors ligne. Propose un validateur des annotations pour les quatre fichiers de test. Exécute la suite et explique les garanties.

## P3 · Contexte et activités

Possède `travelagent/context.py`, `registry.py`, `skills/activities.py`, `evaluation/dev.ipynb` et le futur `evaluation/metrics.py`. Utiliser le catalogue météo et les traces de replay. Convenir du contexte minimal avec P1. Commencer par une recherche lexicale sur quelques documents locaux sourcés avant de décider si des embeddings sont utiles.

Validation dans `tests/test_activities.py` et `tests/test_metrics.py`. Vérifier pluie, préférence intérieure, absence de météo, extraits sourcés et dénominateurs nuls. Livrer le notebook, les formules et l’analyse des erreurs.

**Prompt à copier**

> Je suis P3 de TravelAgent. Lis AGENTS.md, TEAM_TASKS.md et PROJECT_SPEC.md. Construis dans context.py une fonction pure qui sélectionne les contraintes et informations utiles pour une compétence, en préservant route et missing_fields. Teste la pertinence des activités et la météo absente avec les données locales. Prépare les métriques du notebook à partir de traces de développement, distingue-les du futur benchmark. Explique les choix et teste hors ligne.

## P4 · Planning et interface

Possède `travelagent/skills/planning.py`, `app.py` et le futur `evaluation/charts.py`. Partir de `run(REFERENCE).results` et utiliser des copies locales pour simuler des offres incompatibles. Le plan consomme les trois résultats. Convenir avec P1 du statut d’approbation et avec P3 des colonnes des graphiques.

Validation dans `tests/test_planning.py` et `tests/test_app.py`. Recalcul indépendant, plafond exact, impossibilité, pluie, jours libres et traces lisibles. Livrer les graphiques avec effectifs, le parcours de démo et ses limites.

**Prompt à copier**

> Je suis P4 de TravelAgent. Lis AGENTS.md, TEAM_TASKS.md et DATA_CONTRACTS.md. Ajoute un validateur Python indépendant du programme et du budget en centimes, avec tests de dépassement, d’incompatibilité et de pluie. Améliore ensuite app.py pour montrer les contraintes, les sources et les jours libres. Garde le scénario de Rome et les tests AppTest. Ne modifie pas les registres. Exécute les tests et explique les compromis.

## Calendrier

| Jour | Résultat partagé attendu |
|---|---|
| J1 | Installation locale par chacun, contrats v1, démo et tests de référence |
| J2 | P2 partage l’audit des six sources après 2 à 3 heures. En parallèle, chacun avance sur sa branche avec les doubles, les tests unitaires et cinq propositions de cas |
| J3 | Fusion des compétences et première route sur texte. Vérifier trois parcours en équipe et figer les interfaces |
| J4 | Finaliser limites, mémoire, reprise et baseline. Geler les cas de test. Reporter les API facultatives si nécessaire |
| J5 | Comparatif à paramètres identiques, conservation des traces, revue des erreurs et des métriques |
| J6 | Rapport, graphiques, diapositives, répétition chronométrée et vérification sur un autre ordinateur |
| J7 | Corrections ciblées, nouveau contrôle de reproduction, vidéo, étiquette Git de livraison et dépôt des livrables |
