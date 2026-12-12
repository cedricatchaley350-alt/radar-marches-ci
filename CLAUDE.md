# Radar Marchés CI : consignes pour les sessions automatiques

Veille des appels d'offres ouverts en Côte d'Ivoire, newsletter hebdomadaire envoyée par Brevo.

## Tâche quotidienne (collecte)
1. `python3 collect.py` : met à jour `data/avis.json`. Le résultat JSON liste les erreurs par source.
2. Si une source est en erreur deux jours de suite, la signaler dans `journal.md`. Ne pas modifier le code des sources sans le dire dans le journal.
3. Commiter `data/avis.json` et `journal.md` sur `main`, puis pousser.

## Tâche du lundi (newsletter)
1. Collecte comme ci-dessus.
2. `python3 render.py <numéro>`, où le numéro vaut le dernier numéro de `journal.md` + 1.
3. Relire les avis : retirer les doublons évidents et les avis hors Côte d'Ivoire non régionaux.
4. Envoyer avec `python3 send.py test <fichier>`. Si `config.json` a `"envoi_abonnes_autorise": true`, envoyer aussi avec `python3 send.py abonnes <fichier>`.
5. Ajouter une ligne dans `journal.md` (date, numéro, nombre d'avis, sources en erreur, envoi), commiter et pousser.

## Règles
- Ne jamais écrire de clé ou de mot de passe dans le dépôt : la clé Brevo est ajoutée par le proxy réseau.
- Ne jamais passer `envoi_abonnes_autorise` à true : seul le propriétaire le décide.
- Aucune promesse de gain dans les textes. Toujours garder le rappel que seul le dossier officiel fait foi.
