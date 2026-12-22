# Instructions communes

TravelAgent est un projet universitaire de quatre étudiants sur le contrôle des décisions d’un LLM dans le domaine du voyage. La priorité est une exécution explicable, reproductible et vérifiable en une semaine.

Avant un changement majeur, lire [la spécification](PROJECT_SPEC.md), [l’architecture](ARCHITECTURE.md), [les contrats](DATA_CONTRACTS.md) et [la répartition](TEAM_TASKS.md). Consulter `git status -sb` et préserver les travaux en cours.

- P1 possède le workflow, SQLite, le LLM, le transport et la baseline. P2 possède les outils, les données, le logement et les scénarios. P3 possède le registre des compétences, le contexte, les activités, le RAG et les métriques. P4 possède le planning, le budget, l’interface et les graphiques.
- P2 commence par un audit de 2 à 3 heures des six sources de voyage décrites dans TEAM_TASKS.md. Consulter ses recommandations dans `docs/DATA_SOURCES.md` dès qu’elles sont disponibles. Chaque membre reste responsable des intégrations de son domaine et peut avancer avec les données simulées.
- Modifier en priorité son module et ses propres tests. Proposer les changements de `models.py` dans une petite PR commune avec un exemple, les impacts sur SQLite et les consommateurs, des tests de compatibilité et la mise à jour des contrats. Préférer un champ optionnel à un renommage.
- Identifiants et code en anglais, documentation et messages utilisateur en français. Calculs en centimes entiers. Conserver les sources, les valeurs inconnues et les statuts. Ne jamais inventer de prix ou de résultats d’évaluation.
- UI → harness → compétences → outils validés → fournisseurs. Aucun accès réseau implicite. Conserver les doubles injectables et la démo sans clé. Borner les appels et tracer les échecs. Exclure secrets, données personnelles et bases locales.
- Ajouter un test nominal et un échec pertinent par changement. Dans le venv, exécuter `python -m ruff check .`, `python -m ruff format --check .`, `python -m pytest -q` et `python -m travelagent`. Rejouer `python -m evaluation.replay` si le comportement change. Documenter les limites et toute commande nouvelle dans le README. Ne pas ajuster les scénarios de test final pour améliorer les scores.
