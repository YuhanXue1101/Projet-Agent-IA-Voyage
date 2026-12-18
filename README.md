# TravelAgent

Projet universitaire 1 · Domain-Specific Agent Harness · Équipe de quatre

Une demande structurée entre dans un workflow Python qui sélectionne les compétences, limite les appels et conserve les étapes exécutées. Cette version du jour 1 fonctionne avec des données synthétiques. Aucune réservation, clé API ou inférence.

## Installation depuis un clone propre

Depuis la racine, utiliser CPython 3.11 et une connexion uniquement pour installer les paquets. Sous Windows PowerShell, l’activation du venv est facultative.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m travelagent
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Sous Linux ou macOS, créer et activer l’environnement avec `python3.11 -m venv .venv` puis `source .venv/bin/activate`. Sous Windows, pour les commandes abrégées ci-dessous, activer avec `.\.venv\Scripts\Activate.ps1` ou remplacer `python` par `.\.venv\Scripts\python.exe`.

```sh
python -m pip install -r requirements.txt
python -m travelagent
python -m streamlit run app.py
```

Ouvrir http://localhost:8501 et cliquer sur **Rechercher**. Arrêter le serveur avec Ctrl+C. La démo fonctionne ensuite sans Internet. Le navigateur communique avec le serveur local.

## Parcours à essayer

- Rome, 10–14 mai 2027, deux adultes, 1 000 €. Vérifier 240 € de vols, 360 € de logement et 136 € d’activités, soit **736 €** pour le groupe. Repas et transports locaux exclus.
- Passer à 100 € pour voir le minimum de 600 € avant activités. Choisir « À préciser » pour observer une clarification sans appel.
- Choisir « Logement » puis Barcelone. La trace contient uniquement `tool.accommodation` comme outil.

Le catalogue couvre Paris et trois villes, avec un seul aller-retour daté par gamme. La météo couvre cinq dates. Les recherches d’activités hors période restent possibles sans météo. Les visites sont organisées par jour, sans vérification des horaires ni des trajets locaux.

## Contrôles et configuration

```sh
python -m travelagent examples/stay.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m evaluation.replay
```

La CLI accepte un fichier JSON UTF-8. Codes de sortie 0 pour succès, 1 pour clarification ou échec métier, 2 pour entrée invalide. Le dernier script écrit une ligne JSON par cas de développement. Le notebook facultatif `evaluation/dev.ipynb` utilise le même code dans un noyau Python 3.11 équipé des dépendances du projet. Jupyter reste facultatif et séparé.

Les valeurs de `.env.example` sont déjà les défauts. Définir les variables dans le shell, par exemple `$env:TRAVEL_MAX_CALLS="1"` sous PowerShell puis `Remove-Item Env:TRAVEL_MAX_CALLS` pour rétablir le défaut. Aucun chargement automatique de fichier .env. SQLite conserve les demandes et résultats en clair dans `travel.sqlite3`. Utiliser uniquement des exemples anonymes. Ne jamais versionner la base ni les secrets.

`pyproject.toml` déclare les dépendances directes. `requirements.txt` fige l’environnement de démonstration et de test Python 3.11. Lors d’un changement, installer `python -m pip install ".[dev]"` dans un environnement neuf, régénérer les versions avec `python -m pip freeze --exclude travelagent`, vérifier le diff puis tester une installation propre. GitHub Actions contrôle le lint, les tests et la CLI sur Ubuntu.

## Repères

[Spécification et évaluation](PROJECT_SPEC.md) · [Architecture](ARCHITECTURE.md) · [Contrats](DATA_CONTRACTS.md) · [Équipe et prompts Codex](TEAM_TASKS.md) · [Instructions communes](AGENTS.md)
