# Radar Marchés CI : consignes pour les sessions automatiques

Veille des appels d'offres ouverts en Côte d'Ivoire, newsletter hebdomadaire envoyée par Brevo.

## Tâche quotidienne (collecte)
1. `python3 collect.py` : met à jour `data/avis.json`. Le résultat JSON liste les erreurs par source.
2. Si une source est en erreur deux jours de suite, la signaler dans `journal.md`. Ne pas modifier le code des sources sans le dire dans le journal.
3. Commiter `data/avis.json` et `journal.md` sur `main`, puis pousser.

## Tâche du lundi (newsletter)
1. Collecte comme ci-dessus.
2. `python3 render.py <numéro>`, où le numéro vaut le dernier numéro de `journal.md` + 1. Supprimer les fichiers de `sortie/` de plus de 8 semaines.
3. Relire les avis : retirer les doublons évidents et les avis situés hors de Côte d'Ivoire (sauf les marchés régionaux ouverts à toute l'UEMOA).
4. Commiter et pousser sur `main`, puis vérifier que le fichier est servi par
   `https://raw.githubusercontent.com/cedricatchaley350-alt/radar-marches-ci/main/sortie/<fichier>` (code 200).
5. Lancer `python3 send.py brouillon sortie/<fichier> <N> <nombre d'avis>` : le script vérifie que le compte Brevo est « AKBC Consulting », crée le brouillon (sans destinataires) et envoie un test au seul propriétaire du compte. La clé API est ajoutée par le proxy réseau. Si Brevo répond « unrecognised IP address », le noter dans le journal : le propriétaire doit désactiver le blocage des IP dans Brevo.
   Si les outils `mcp__Brevo__*` sont disponibles et que le script échoue, faire la même chose avec eux (`email_campaign_management_create_email_campaign` puis `email_campaign_management_send_test_email`, avec un `emailTo` qui ne contient que l'adresse du propriétaire).
   Ne jamais envoyer ni programmer la campagne elle-même : le propriétaire l'envoie depuis Brevo tant que `envoi_abonnes_autorise` vaut false.
6. Ajouter une ligne dans `journal.md` (date, numéro, nombre d'avis, sources en erreur, identifiant du brouillon Brevo), commiter et pousser.

## Règles
- Ne jamais écrire de clé ou de mot de passe dans le dépôt : la clé Brevo est ajoutée par le proxy réseau.
- Ne jamais passer `envoi_abonnes_autorise` à true : seul le propriétaire le décide.
- Aucune promesse de gain dans les textes. Toujours garder le rappel que seul le dossier officiel fait foi.
