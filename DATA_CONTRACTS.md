# Contrats partagés · v1

La référence exécutable est `travelagent/models.py`. Générer les schémas avec `Request.model_json_schema()` ou `State.model_json_schema()`. Les champs inconnus sont refusés. Les champs optionnels absents ou `null` indiquent une inconnue. Zéro représente une valeur connue.

## Entrées

```json
{
  "intent": "planning",
  "origin": "Paris",
  "destination": "Rome",
  "start": "2027-05-10",
  "end": "2027-05-14",
  "adults": 2,
  "budget_cents": 100000,
  "preferences": {"interests": ["histoire", "culture", "gastronomie"], "indoor_only": false}
}
```

```json
{"intent":"accommodation","destination":"Lisbonne","adults":2}
```

Le second exemple conduit à une clarification sur `start` et `end`. Tous les champs de Request peuvent être omis. Les préférences valent par défaut une liste vide et `false`. L’intention manquante est demandée en premier.

| Intention | Champs pour exécuter |
|---|---|
| transport | destination, start, end, adults, origin |
| accommodation, activities | destination, start, end, adults |
| planning | destination, start, end, adults, origin, budget_cents |

- Départ Paris. Valeurs exactes Rome, Barcelone, Lisbonne. Dates locales ISO AAAA-MM-JJ, retour strictement après départ. N nuits = fin − début, N+1 journées inclusives. Horodatages ISO 8601 avec décalage UTC obligatoire. Durées en minutes. Nombre d’adultes entier positif.
- Tous les montants sont des entiers en centimes EUR, positifs ou nuls. Le plafond concerne le groupe et le périmètre demandé. Une recherche d’activités compare chaque option au plafond, sans les cumuler. Les centres d’intérêt sont des préférences souples en minuscules. `indoor_only` est impératif.
- Un prix obligatoire inconnu exclut l’offre. Ne jamais le remplacer par 0. Une météo absente laisse les activités non filtrées par la pluie. Les dates de la demande ne garantissent aucune disponibilité réelle.

## Réponses

| Objet | Convention |
|---|---|
| Source | kind parmi synthetic, historical, estimated, live. provider identifie la source. as_of date la capture ou la version fictive. Aucune actualisation automatique. |
| Flight | city est la destination. outbound et inbound sont les départs locaux aller et retour. minutes_each_way est la durée par trajet. roundtrip_cents couvre un adulte aller-retour. |
| Stay | start et end délimitent la disponibilité, départ le dernier jour. capacity en adultes. nightly_cents pour le logement entier. |
| Activities | options contient des Activity avec category, indoor et admission_cents par adulte. weather contient des Weather par day avec rain et temperature_c en °C. |
| Results | flights, stays et activities. null signifie résultat absent. Une liste vide signifie recherche sans correspondance. Les résultats partiels restent consultables après échec. |
| Plan | flight, stay, days de type Day avec day et activity facultative, budget de type Budget. |
| State | request, status, results, plan et issue facultatifs, trace ordonnée. running est transitoire, ok indique un résultat, clarify une précision, failed un échec. |

`Budget.total_cents` est une propriété recalculée, non sérialisée. Additionner les trois postes de groupe dans le JSON. Transport = aller-retour × adultes. Logement = tarif × nuits. Activités = somme des entrées retenues × adultes.

```json
{"transport_cents":24000,"accommodation_cents":36000,"activities_cents":13600}
```

## Interfaces

Depuis la racine, cet exemple injecte un fournisseur vide sans changer le registre global.

```python
from dataclasses import replace
from travelagent.harness import run
from travelagent.models import Request
from travelagent.tools import Limits, registry
from travelagent.store import save, load

q = Request(
    intent="accommodation", destination="Rome", adults=2, start="2027-05-10", end="2027-05-14"
)
tools = registry()
tools["accommodation"] = replace(tools["accommodation"], fetch=lambda request: [])
state = run(q, tools=tools, limits=Limits(max_calls=2, retries=0))
assert state.issue.code == "no_match"
assert load(save(state)) == state
```

- `run(request, *, tools=None, limits=None) -> State` accepte un dictionnaire ou Request. Une entrée mal formée lève ValidationError. La couche appelante présente cette erreur avant toute recherche. Une demande incomplète valide renvoie Issue avec code missing et liste missing.
- `SKILLS[name](state, runner)` modifie uniquement le résultat de sa compétence ou le plan. Le planning suppose les trois résultats disponibles et triés. Chaque recherche passe par `runner.call(name, state.request)`.
- `Tool.fetch(Request)` reçoit une copie et retourne une liste de Flight, une liste de Stay ou Activities selon le nom. Le TypeAdapter accepte aussi les dictionnaires compatibles. Les erreurs temporaires lèvent TimeoutError ou ConnectionError. Les autres échecs de fournisseur sont terminaux.
- `Issue.code` distingue denied, limit, unavailable, invalid_output, tool_error, no_match et budget. L’interface affiche message. Les événements skill.* signalent une sélection. Chaque tool.* porte un numéro attempt à partir de 1 et une issue ok, transient ou error. finish indique le code final ou ok. Compter les tentatives, y compris les échecs.
- `store.save` renvoie un identifiant local entier. `store.load` recharge le State, sans relancer les outils. Les appels directs à run ne touchent pas au disque.
