#!/usr/bin/env python3
"""Génère la newsletter hebdomadaire (HTML compatible email) depuis data/avis.json.
Usage : python3 render.py [numero]  ->  sortie/newsletter-<date>.html
"""
import datetime as dt
import html
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sortie"
OUT.mkdir(exist_ok=True)
TODAY = dt.date.today()
NUM = sys.argv[1] if len(sys.argv) > 1 else "1"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre"]
ORDRE = ["BTP et travaux", "Conseil, études et audit", "Informatique et numérique", "Fournitures et équipements",
         "Énergie et eau", "Santé", "Agriculture et environnement", "Formation et services", "Autres"]


def fr(d):
    d = dt.date.fromisoformat(d)
    return f"{d.day} {MOIS[d.month - 1]} {d.year}"


def e(s):
    return html.escape(s or "")


def card(a):
    if a.get("date_limite"):
        jours = (dt.date.fromisoformat(a["date_limite"]) - TODAY).days
        urgent = jours <= 7
        dl = f"{fr(a['date_limite'])} · J-{jours}"
        dl_style = "color:#b42318;font-weight:700" if urgent else "color:#344054;font-weight:600"
    else:
        dl, dl_style = "voir l'avis", "color:#667085"
    meta = " · ".join(x for x in [a["type"], a["source"]] if x)
    return f"""
<tr><td style="padding:12px 0;border-bottom:1px solid #eaecf0">
  <a href="{e(a['lien'])}" style="color:#101828;font-size:15px;font-weight:600;text-decoration:none;line-height:1.4">{e(a['titre'])}</a>
  <div style="font-size:13px;color:#667085;margin-top:4px">{e(meta)}</div>
  <div style="font-size:13px;margin-top:4px"><span style="color:#667085">Date limite : </span><span style="{dl_style}">{e(dl)}</span></div>
</td></tr>"""


def main():
    avis = [a for a in json.loads((ROOT / "data" / "avis.json").read_text()) if not a.get("individuel")]
    groups = defaultdict(list)
    for a in avis:
        groups[a["secteur"]].append(a)
    urgents = [a for a in avis if a.get("date_limite") and (dt.date.fromisoformat(a["date_limite"]) - TODAY).days <= 7]
    sections = ""
    for s in ORDRE:
        if not groups.get(s):
            continue
        rows = "".join(card(a) for a in groups[s])
        sections += f"""
<tr><td style="padding:28px 0 4px"><div style="font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#1849a9;font-weight:700">{e(s)} · {len(groups[s])}</div></td></tr>
<tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table></td></tr>"""
    sources = sorted({a["source"] for a in avis})
    page = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Radar Marchés CI n°{NUM}</title></head>
<body style="margin:0;background:#f2f4f7;font-family:Arial,Helvetica,sans-serif;color:#101828">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f2f4f7"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;background:#ffffff;border-radius:8px">
<tr><td style="padding:28px 28px 8px">
  <div style="font-size:13px;color:#667085">N°{NUM} · {fr(TODAY.isoformat())}</div>
  <div style="font-size:26px;font-weight:700;margin-top:6px">Radar Marchés CI</div>
  <div style="font-size:15px;color:#475467;margin-top:6px;line-height:1.5">Les appels d'offres ouverts en Côte d'Ivoire, triés par secteur, chaque semaine.</div>
</td></tr>
<tr><td style="padding:16px 28px 0">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eff4ff;border-radius:8px"><tr><td style="padding:16px 18px;font-size:14px;line-height:1.6">
    <b>{len(avis)} avis ouverts</b> cette semaine, dont <b style="color:#b42318">{len(urgents)} {'qui se ferme' if len(urgents) == 1 else 'qui se ferment'} dans moins de 7 jours</b>.<br>
    Sources : {e(', '.join(sources))}.
  </td></tr></table>
</td></tr>
<tr><td style="padding:0 28px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">{sections}</table></td></tr>
<tr><td style="padding:28px">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#101828;border-radius:8px"><tr><td style="padding:20px 22px;color:#ffffff;font-size:14px;line-height:1.6">
    <div style="font-size:16px;font-weight:700">Ne recevez que les avis de votre secteur, chaque matin</div>
    L'alerte personnalisée filtre selon votre activité, résume chaque avis et vérifie votre éligibilité. <b>14 jours d'essai gratuit.</b><br>
    <span style="color:#d0d5dd">Répondez simplement « ESSAI » à cet email.</span>
  </td></tr></table>
</td></tr>
<tr><td style="padding:0 28px 28px;font-size:12px;color:#667085;line-height:1.6">
  Les informations proviennent des avis publiés par les acheteurs et les bailleurs. Seul le dossier officiel fait foi : vérifiez toujours les conditions et la date limite à la source.<br>
  Vous recevez cet email parce que vous êtes inscrit à Radar Marchés CI. <a href="{{{{ unsubscribe }}}}" style="color:#667085">Se désinscrire</a>.
</td></tr>
</table></td></tr></table></body></html>"""
    path = OUT / f"newsletter-{TODAY.isoformat()}.html"
    path.write_text(page)
    print(path)


if __name__ == "__main__":
    main()
