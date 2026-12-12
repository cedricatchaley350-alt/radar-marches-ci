# Radar Marchés CI

Veille automatique des appels d'offres en Côte d'Ivoire.

- `collect.py` : collecte des avis ouverts (Banque mondiale, BID, Abidjan.net, BCEAO, Union européenne/TED) → `data/avis.json`
- `render.py [numéro]` : génère la newsletter HTML → `sortie/newsletter-<date>.html`

Exécution : `python3 collect.py && python3 render.py 2` (Python 3, aucune dépendance).
Hôtes réseau requis : search.worldbank.org, www.isdb.org, business.abidjan.net, www.bceao.int, api.ted.europa.eu.
- `send.py` : envoi par Brevo (liste test, puis abonnés quand `config.json` l'autorise). La clé API est injectée par le proxy de l'environnement, jamais stockée ici.
- `CLAUDE.md` : consignes des tâches automatiques. `journal.md` : historique des numéros.
