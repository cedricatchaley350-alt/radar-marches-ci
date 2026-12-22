#!/usr/bin/env python3
"""Envoi de la newsletter par Brevo.

La clé API est ajoutée automatiquement par le proxy réseau de l'environnement :
ce script n'en contient aucune et n'en lit aucune.

Usage :
  python3 send.py brouillon <fichier.html> <numéro> <nb_avis> -> brouillon + test au propriétaire (tâche du lundi)
  python3 send.py listes                 -> affiche les listes Brevo
  python3 send.py test  <fichier.html>   -> envoie à la liste « Radar - Test » (vous seul)
  python3 send.py abonnes <fichier.html> -> envoie à la liste « Radar - Abonnés »
Sécurité : l'envoi aux abonnés est refusé si config.json contient "envoi_abonnes_autorise": false.
"""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
API = "https://api.brevo.com/v3"
CONFIG = json.loads((ROOT / "config.json").read_text())
LISTES = {"test": "Radar - Test", "abonnes": "Radar - Abonnés"}


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"accept": "application/json", "content-type": "application/json",
                                          "api-key": "proxy-injected"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"Erreur Brevo {e.code} sur {path} : {e.read().decode(errors='ignore')[:400]}")


def liste_id(nom):
    for l in call("GET", "/contacts/lists?limit=50").get("lists", []):
        if l["name"] == nom:
            return l["id"]
    folders = call("GET", "/contacts/folders?limit=10").get("folders", [])
    folder = folders[0]["id"] if folders else call("POST", "/contacts/folders", {"name": "Radar Marchés CI"})["id"]
    return call("POST", "/contacts/lists", {"name": nom, "folderId": folder})["id"]


def expediteur():
    for s in call("GET", "/senders").get("senders", []):
        if s.get("active") and (not CONFIG.get("expediteur_email") or s["email"] == CONFIG["expediteur_email"]):
            return {"name": CONFIG.get("expediteur_nom", "Radar Marchés CI"), "email": s["email"]}
    sys.exit("Aucun expéditeur validé dans Brevo : ajoutez et validez une adresse dans Brevo > Expéditeurs.")


def brouillon_et_test(fichier, numero, nb_avis):
    """Crée le brouillon de campagne (sans destinataires) et envoie un test au propriétaire du compte."""
    compte = call("GET", "/account")
    if compte.get("companyName") != "AKBC Consulting":
        sys.exit(f"Compte Brevo inattendu : {compte.get('companyName')}. Rien n'a été créé.")
    html = Path(fichier).read_text()
    camp = call("POST", "/emailCampaigns", {
        "name": f"Radar Marchés CI n°{numero} (brouillon)",
        "subject": f"Radar Marchés CI n°{numero} : les appels d'offres ouverts cette semaine",
        "previewText": f"{nb_avis} appels d'offres ouverts en Côte d'Ivoire, triés par secteur.",
        "sender": {"id": 1, "name": CONFIG.get("expediteur_nom", "Radar Marchés CI")},
        "htmlContent": html,
    })
    call("POST", f"/emailCampaigns/{camp['id']}/sendTest", {"emailTo": [compte["email"]]})
    print(json.dumps({"brouillon": camp["id"], "test_envoye_a": "propriétaire du compte"}, ensure_ascii=False))


def envoyer(cible, fichier):
    if cible == "abonnes" and not CONFIG.get("envoi_abonnes_autorise"):
        sys.exit("Envoi aux abonnés désactivé (config.json). Rien n'a été envoyé.")
    html = Path(fichier).read_text()
    titre = re.search(r"<title>(.*?)</title>", html).group(1)
    lid = liste_id(LISTES[cible])
    camp = call("POST", "/emailCampaigns", {
        "name": f"{titre} ({cible})",
        "subject": CONFIG.get("objet", "{titre}").format(titre=titre),
        "sender": expediteur(),
        "htmlContent": html,
        "recipients": {"listIds": [lid]},
    })
    call("POST", f"/emailCampaigns/{camp['id']}/sendNow")
    print(json.dumps({"campagne": camp["id"], "liste": LISTES[cible], "statut": "envoyée"}, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "listes":
        for l in call("GET", "/contacts/lists?limit=50").get("lists", []):
            print(l["id"], l["name"], l.get("uniqueSubscribers"))
    elif len(sys.argv) == 5 and sys.argv[1] == "brouillon":
        brouillon_et_test(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) == 3 and sys.argv[1] in LISTES:
        envoyer(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
