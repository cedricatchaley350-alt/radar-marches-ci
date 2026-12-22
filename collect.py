#!/usr/bin/env python3
"""Collecteur d'appels d'offres - Côte d'Ivoire.

Sources : Banque mondiale (API), Banque islamique de développement (liste),
Abidjan.net (communiqués). Sortie : data/avis.json (avis ouverts, dédoublonnés).
Usage : python3 collect.py
"""
import datetime as dt
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
TODAY = dt.date.today()
UA = {"User-Agent": "Mozilla/5.0 (veille-ao)"}


def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")


def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


# ---------------------------------------------------------------- secteurs
SECTEURS = [
    ("BTP et travaux", r"travaux|rénovation|renovation|construction|réhabilitation|rehabilitation|bâtiment|batiment|route|barrage|génie civil|genie civil|aménagement|amenagement|forage|bitum|road|works"),
    ("Informatique et numérique", r"informatique|numérique|numerique|logiciel|digital|système d.information|systeme d.information|réseau|reseau|serveur|cloud|software|it equipment|transformation numérique|plateforme"),
    ("Énergie et eau", r"énergie|energie|électri|electri|solaire|eau potable|adduction|hydraul|comptage|ci-energies|power|water"),
    ("Santé", r"santé|sante|médic|medic|hôpital|hopital|pharma|ambulance|vaccin|health"),
    ("Conseil, études et audit", r"étude|etude|audit|cabinet|bureau d.études|consultant|consultance|assistance technique|supervision|contrôle des travaux|controle des travaux|évaluation|evaluation|consulting|firm"),
    ("Fournitures et équipements", r"fourniture|acquisition|équipement|equipement|matériel|materiel|mobilier|véhicule|vehicule|supply|procurement of|achat"),
    ("Agriculture et environnement", r"agri|élevage|elevage|pêche|peche|forêt|foret|environnement|cacao|anacarde|cajou|irrigation"),
    ("Formation et services", r"formation|nettoyage|gardiennage|sécurité|securite|restauration|transport|communication|événement|evenement|impression|assurance"),
]


def secteur(text):
    t = text.lower()
    if re.search(r"consultant|cabinet|firme|bureau d.études|étude d.impact|etude d.impact|agent vérificateur|évaluation|audit", t):
        return "Conseil, études et audit"
    if re.match(r"\s*(fourniture|acquisition|achat|supply)", t):
        return "Fournitures et équipements"
    for nom, pat in SECTEURS:
        if re.search(pat, t):
            return nom
    return "Autres"


def is_individual(text):
    return bool(re.search(r"recrutement d.un(e)? (spécialiste|specialiste|expert|consultant individuel|assistant|comptable|responsable|chargé)|consultant individuel|individual consultant|\bspecialist\b|\bexpert\b", text.lower()))


# ---------------------------------------------------------------- sources
def banque_mondiale():
    url = ("https://search.worldbank.org/api/v2/procnotices?format=json&rows=100&os=0"
           "&project_ctry_code=CI&srt=noticedate&order=desc")
    d = json.loads(get(url))
    out = []
    for n in d.get("procnotices", []):
        typ = n.get("notice_type", "")
        if typ not in ("Invitation for Bids", "Request for Expression of Interest"):
            continue
        dl = (n.get("submission_deadline_date") or "")[:10]
        if not dl or dt.date.fromisoformat(dl) < TODAY:
            continue
        title = clean(n.get("bid_description") or n.get("project_name"))
        out.append({
            "source": "Banque mondiale",
            "id": "wb-" + n["id"],
            "titre": title,
            "type": "Appel d'offres" if typ == "Invitation for Bids" else "Manifestation d'intérêt",
            "acheteur": clean(n.get("contact_organization")) or clean(n.get("project_name")),
            "projet": clean(n.get("project_name")),
            "publie": dt.datetime.strptime(n["noticedate"], "%d-%b-%Y").date().isoformat(),
            "date_limite": dl,
            "lien": f"https://projects.worldbank.org/fr/projects-operations/procurement-detail/{n['id']}",
        })
    return out


def bid():
    """Liste BID pour la Côte d'Ivoire : chaque ligne porte son statut et sa date de clôture."""
    base = "https://www.isdb.org"
    s = get(base + "/project-procurement/fr/taxonomy/term/54")
    out = []
    for row in re.split(r'<div class="views-row">', s)[1:]:
        m = re.search(r'<h2><a href="(/project-procurement/fr/appels-doffres/[^"]+)"[^>]*>(.*?)</a>', row, flags=re.S)
        if not m:
            continue
        href, title = m.group(1), clean(m.group(2))
        if "slug-closed" in row or re.search(r"résultat|resultat|attribution", title.lower()):
            continue
        d = re.search(r'field-close-date.*?datetime="(\d{4}-\d{2}-\d{2})', row, flags=re.S)
        dl = d.group(1) if d else ""
        if dl and dt.date.fromisoformat(dl) < TODAY:
            continue
        typ = "Manifestation d'intérêt" if "/eoi/" in href else ("Pré-qualification" if "/pqn/" in href else "Appel d'offres")
        out.append({"source": "Banque islamique de développement", "id": "bid-" + href.rsplit("/", 1)[-1],
                    "titre": title, "type": typ, "acheteur": "", "projet": "",
                    "publie": "", "date_limite": dl, "lien": base + href})
    return out


MOIS = {m: i for i, m in enumerate(["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
                                     "septembre", "octobre", "novembre", "décembre"], 1)}
MOIS.update({m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                         "august", "september", "october", "november", "december"], 1)})
MOIS.update({"fevrier": 2, "aout": 8, "decembre": 12})


def parse_fr_date(d, m, y):
    mi = MOIS.get(m.lower())
    if not mi:
        return ""
    try:
        return dt.date(int(y), mi, int(d)).isoformat()
    except ValueError:
        return ""


def abidjan_net():
    s = get("https://business.abidjan.net/communique")
    out, seen = [], set()
    for href, t in re.findall(r'<a[^>]+href="(https://business\.abidjan\.net/communique/\d+-[^"]+)"[^>]*>(.*?)</a>', s, flags=re.S):
        title = clean(t)
        if href in seen or len(title) < 20:
            continue
        if not re.search(r"appel d.offres|appel à manifestation|appel a manifestation|avis d.appel|consultation|manifestation d.intérêt|manifestation d.interet|sollicitation|demande de (prix|cotation|propositions)|\bAMI\b|\bDAO\b", title, flags=re.I):
            continue
        seen.add(href)
        dl = ""
        try:
            txt = clean(get(href))
            m = re.search(r"(?:au plus tard|date limite|avant) (?:le )?(?:\w+ )?(\d{1,2})\s+(\w+)\s+(\d{4})", txt, flags=re.I)
            if m:
                dl = parse_fr_date(*m.groups())
        except Exception as e:
            print("Abidjan.net détail:", href, e, file=sys.stderr)
        if dl and dt.date.fromisoformat(dl) < TODAY:
            continue
        out.append({"source": "Abidjan.net", "id": "abj-" + href.rsplit("/", 1)[-1].split("-")[0],
                    "titre": title, "type": "Appel d'offres", "acheteur": "", "projet": "",
                    "publie": "", "date_limite": dl, "lien": href})
    return out


AUTRES_VILLES = re.compile(r"dakar|ziguinchor|kaolack|bamako|sikasso|mopti|niamey|zinder|ouagadougou|bobo|lom[eé]|kara\b|cotonou|parakou|bissau|s[eé]n[eé]gal|mali\b|niger\b|burkina|togo|b[eé]nin|guin[eé]e", re.I)


def bceao():
    """BCEAO (marchés de la banque centrale, ouverts aux entreprises de l'UEMOA)."""
    base = "https://www.bceao.int"
    s = get(base + "/fr/appels-offres/appels-offres-marches-publics-achats")
    out, seen = [], set()
    for href, t in re.findall(r'<a[^>]+href="(https://www\.bceao\.int/fr/appels-offres/[^"]+)"[^>]*>(.*?)</a>', s, flags=re.S):
        txt = clean(t)
        m = re.search(r"Date limite le (\d{1,2})\s+(\w+)\s+(\d{4})\s*(.*)$", txt, flags=re.I)
        if not m or href in seen:
            continue
        seen.add(href)
        dl = parse_fr_date(m.group(1), m.group(2), m.group(3))
        if not dl or dt.date.fromisoformat(dl) < TODAY:
            continue
        p = re.search(r"Publi\S* le (\d{1,2})\s+(\w+)\s+(\d{4})", txt, flags=re.I)
        title = re.sub(r"^(?:N° )?[A-Z0-9/]+/\d{4}\s+", "", m.group(4)).strip()
        if AUTRES_VILLES.search(title) and not re.search(r"abidjan|bouak|yamoussoukro|san[- ]p[eé]dro|daloa|korhogo|man\b|c[oô]te d.ivoire", title, flags=re.I):
            continue  # marché situé dans un autre pays de l'UEMOA
        out.append({"source": "BCEAO (marché régional UEMOA)", "id": "bceao-" + href.rsplit("/", 1)[-1][:60],
                    "titre": title, "type": "Appel d'offres", "acheteur": "BCEAO", "projet": "",
                    "publie": parse_fr_date(*p.groups()) if p else "", "date_limite": dl, "lien": href})
    return out


def union_europeenne():
    """Journal officiel de l'UE (TED) : avis dont le lieu d'exécution est la Côte d'Ivoire."""
    since = (TODAY - dt.timedelta(days=120)).strftime("%Y%m%d")
    body = json.dumps({"query": f"place-of-performance=CIV AND publication-date>={since}",
                       "fields": ["publication-number", "notice-title", "deadline-receipt-tender-date-lot",
                                  "deadline-receipt-request", "buyer-name", "notice-type", "publication-date"],
                       "limit": 100}).encode()
    req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=body,
                                 headers={**UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        d = json.load(r)
    out = []
    for n in d.get("notices", []):
        if not str(n.get("notice-type", "")).startswith("cn"):
            continue
        dls = n.get("deadline-receipt-tender-date-lot") or n.get("deadline-receipt-request") or []
        dl = (dls[0] if isinstance(dls, list) and dls else str(dls or ""))[:10]
        if not dl or dt.date.fromisoformat(dl) < TODAY:
            continue
        t = n.get("notice-title") or {}
        title = (t.get("fra") or t.get("eng") or next(iter(t.values()), "")) if isinstance(t, dict) else str(t)
        title = re.sub(r"^[^–]+–\s*[^–]+–\s*", "", title).split("-----")[0]  # retire « Pays – Catégorie – »
        b = n.get("buyer-name") or {}
        buyer = ", ".join(next(iter(b.values()), [])) if isinstance(b, dict) else ""
        num = n["publication-number"]
        out.append({"source": "Union européenne (TED)", "id": "ted-" + num, "titre": clean(title),
                    "type": "Appel d'offres", "acheteur": buyer, "projet": "",
                    "publie": str(n.get("publication-date", ""))[:10], "date_limite": dl,
                    "lien": f"https://ted.europa.eu/fr/notice/-/detail/{num}"})
    return out


def main():
    store = DATA / "avis.json"
    old = {a["id"]: a for a in json.loads(store.read_text())} if store.exists() else {}
    new_count, errors = 0, []
    for name, fn in [("Banque mondiale", banque_mondiale), ("BID", bid), ("Abidjan.net", abidjan_net), ("BCEAO", bceao), ("Union européenne", union_europeenne)]:
        try:
            items = fn()
        except Exception as e:
            errors.append(f"{name}: {e}")
            continue
        for a in items:
            full = a["titre"] + " " + a.get("projet", "")
            a["secteur"] = secteur(full)
            a["individuel"] = is_individual(a["titre"])
            if a["id"] not in old:
                a["vu_le"] = TODAY.isoformat()
                new_count += 1
                old[a["id"]] = a
            else:
                old[a["id"]].update({k: v for k, v in a.items() if v})
    # on retire les avis échus
    live = [a for a in old.values() if not a.get("date_limite") or dt.date.fromisoformat(a["date_limite"]) >= TODAY]
    live.sort(key=lambda a: (a.get("date_limite") or "9999"))
    store.write_text(json.dumps(live, ensure_ascii=False, indent=1))
    print(json.dumps({"ouverts": len(live), "nouveaux": new_count, "erreurs": errors}, ensure_ascii=False))


if __name__ == "__main__":
    main()
