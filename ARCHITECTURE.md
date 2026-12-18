# Architecture

## Jour 1

```mermaid
flowchart TD
    UI[Streamlit ou CLI] --> H[harness.run]
    H --> V[Request et champs manquants]
    V -->|incomplet| C[Clarification]
    V -->|complet| R[context.route]
    R --> S[registry.SKILLS]
    S --> T[Runner et registre des outils]
    T --> F[offline.py]
    F --> A[Validation Pydantic]
    A --> E[State.results]
    E -->|voyage complet| P[Planning et budget]
    P --> Z[État final et trace]
    E -->|recherche ciblée| Z
    C --> Z
    T -->|erreur définitive| Z
    Z --> UI
    UI --> DB[(SQLite)]
```

L’intention est sélectionnée explicitement. Les trois recherches sont indépendantes. Le planning consomme leurs résultats triés. Python suffit pour cette séquence courte. Le registre associe un nom à une fonction, ce qui permet de remplacer un module isolément. Pydantic vérifie les frontières, tandis que SQLite permet de relire une exécution sans serveur.

`context.py` vérifie les champs et détermine la route. Le contexte transmis aujourd’hui est la demande structurée. Les recherches filtrent ville, dates applicables, capacité ou préférences. Le planning prend les offres les moins chères, puis choisit au plus une visite par jour, sans répétition, sous le plafond restant. Il privilégie les intérêts et réserve si possible des visites intérieures pour la pluie. Un jour peut rester libre. Cette heuristique ne garantit aucun optimum.

Le Runner autorise les outils de la route et compte toutes les tentatives. Par défaut, six appels au total et une nouvelle tentative par outil sur TimeoutError ou ConnectionError. Les bornes configurables sont 1–50 et 0–5 respectivement. Une réponse invalide arrête le traitement. Aucun délai mural imposé aux fonctions locales. Les futurs clients réseau devront fixer leur propre délai. La CLI et Streamlit sauvegardent l’état terminal, y compris les échecs métier. Les entrées rejetées avant création d’état ne sont pas stockées.

## Cible de fin de semaine

```mermaid
flowchart LR
    U[Texte et corrections] --> G[LangGraph]
    M[(État SQLite)] <--> G
    G --> B[Contexte limité et documents sourcés]
    B --> L[Ollama]
    L --> D[Décision structurée]
    D --> V{Contrôles Python}
    V -->|clarifier ou approuver| U
    V -->|autorisé| S[Registres et compétences]
    S --> T[Outils validés et bornés]
    T --> F[Catalogue local ou adaptateurs]
    F --> K[Contrôle des résultats et du budget]
    K -->|correction bornée| G
    K -->|fin| X[Réponse et trace]
```

P1 remplacera la route par un graphe avec état par session, reprise après clarification et compteurs de tours. Ollama proposera une intention et des champs validés. P3 sélectionnera seulement les contraintes, résultats utiles et extraits sourcés. P2 isolera les accès externes derrière les mêmes contrats. P4 vérifiera le coût et demandera un accord explicite avant tout assouplissement d’une contrainte. Un refus conservera les contraintes initiales. Aucun paiement.

Le choix d’un modèle local respecte le sujet et limite les coûts. Fixer modèle, empreinte et paramètres après essai sur le matériel disponible. Conserver le mode déterministe pour le développement et prévoir un rejeu de véritables traces d’inférence pour la soutenance.
