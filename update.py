import csv
import io
import json
import math
import os
import re
import time
import xml.etree.ElementTree as ET
import urllib.request
from urllib.parse import quote, urljoin, urlencode
from html.parser import HTMLParser
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

API = "https://api-web.nhle.com/v1/"
TEAMS = "ANA BOS BUF CAR CBJ CGY CHI COL DAL DET EDM FLA LAK MIN MTL NJD NSH NYI NYR OTT PHI PIT SEA SJS STL TBL TOR UTA VAN VGK WPG WSH".split()

SOCIAL_TEAMS = {
    "ANA": {"x": "https://x.com/AnaheimDucks", "web": "https://www.nhl.com/ducks"},
    "BOS": {"x": "https://x.com/NHLBruins", "web": "https://www.nhl.com/bruins"},
    "BUF": {"x": "https://x.com/BuffaloSabres", "web": "https://www.nhl.com/sabres"},
    "CAR": {"x": "https://x.com/Canes", "web": "https://www.nhl.com/hurricanes"},
    "CBJ": {"x": "https://x.com/BlueJacketsNHL", "web": "https://www.nhl.com/bluejackets"},
    "CGY": {"x": "https://x.com/NHLFlames", "web": "https://www.nhl.com/flames"},
    "CHI": {"x": "https://x.com/NHLBlackhawks", "web": "https://www.nhl.com/blackhawks"},
    "COL": {"x": "https://x.com/Avalanche", "web": "https://www.nhl.com/avalanche"},
    "DAL": {"x": "https://x.com/DallasStars", "web": "https://www.nhl.com/stars"},
    "DET": {"x": "https://x.com/DetroitRedWings", "web": "https://www.nhl.com/redwings"},
    "EDM": {"x": "https://x.com/EdmontonOilers", "web": "https://www.nhl.com/oilers"},
    "FLA": {"x": "https://x.com/FlaPanthers", "web": "https://www.nhl.com/panthers"},
    "LAK": {"x": "https://x.com/LAKings", "web": "https://www.nhl.com/kings"},
    "MIN": {"x": "https://x.com/mnwild", "web": "https://www.nhl.com/wild"},
    "MTL": {"x": "https://x.com/CanadiensMTL", "web": "https://www.nhl.com/canadiens"},
    "NJD": {"x": "https://x.com/NJDevils", "web": "https://www.nhl.com/devils"},
    "NSH": {"x": "https://x.com/PredsNHL", "web": "https://www.nhl.com/predators"},
    "NYI": {"x": "https://x.com/NYIslanders", "web": "https://www.nhl.com/islanders"},
    "NYR": {"x": "https://x.com/NYRangers", "web": "https://www.nhl.com/rangers"},
    "OTT": {"x": "https://x.com/Senators", "web": "https://www.nhl.com/senators"},
    "PHI": {"x": "https://x.com/NHLFlyers", "web": "https://www.nhl.com/flyers"},
    "PIT": {"x": "https://x.com/penguins", "web": "https://www.nhl.com/penguins"},
    "SEA": {"x": "https://x.com/SeattleKraken", "web": "https://www.nhl.com/kraken"},
    "SJS": {"x": "https://x.com/SanJoseSharks", "web": "https://www.nhl.com/sharks"},
    "STL": {"x": "https://x.com/StLouisBlues", "web": "https://www.nhl.com/blues"},
    "TBL": {"x": "https://x.com/TBLightning", "web": "https://www.nhl.com/lightning"},
    "TOR": {"x": "https://x.com/MapleLeafs", "web": "https://www.nhl.com/mapleleafs"},
    "UTA": {"x": "https://x.com/utahhockeyclub", "web": "https://www.nhl.com/utah"},
    "VAN": {"x": "https://x.com/Canucks", "web": "https://www.nhl.com/canucks"},
    "VGK": {"x": "https://x.com/GoldenKnights", "web": "https://www.nhl.com/goldenknights"},
    "WPG": {"x": "https://x.com/NHLJets", "web": "https://www.nhl.com/jets"},
    "WSH": {"x": "https://x.com/Capitals", "web": "https://www.nhl.com/capitals"},
}

TEAM_NAMES = {
    "ANA": ("anaheim", "ducks"),
    "BOS": ("boston", "bruins"),
    "BUF": ("buffalo", "sabres"),
    "CAR": ("carolina", "hurricanes"),
    "CBJ": ("columbus", "blue jackets"),
    "CGY": ("calgary", "flames"),
    "CHI": ("chicago", "blackhawks"),
    "COL": ("colorado", "avalanche"),
    "DAL": ("dallas", "stars"),
    "DET": ("detroit", "red wings"),
    "EDM": ("edmonton", "oilers"),
    "FLA": ("florida", "panthers"),
    "LAK": ("los angeles", "kings"),
    "MIN": ("minnesota", "wild"),
    "MTL": ("montreal", "montréal", "canadiens"),
    "NJD": ("new jersey", "devils"),
    "NSH": ("nashville", "predators"),
    "NYI": ("islanders", "new york islanders"),
    "NYR": ("rangers", "new york rangers"),
    "OTT": ("ottawa", "senators"),
    "PHI": ("philadelphia", "flyers"),
    "PIT": ("pittsburgh", "penguins"),
    "SEA": ("seattle", "kraken"),
    "SJS": ("san jose", "sharks"),
    "STL": ("st. louis", "blues"),
    "TBL": ("tampa bay", "lightning"),
    "TOR": ("toronto", "maple leafs"),
    "UTA": ("utah", "mammoth", "hockey club"),
    "VAN": ("vancouver", "canucks"),
    "VGK": ("vegas", "golden knights"),
    "WPG": ("winnipeg", "jets"),
    "WSH": ("washington", "capitals"),
}


def photo_url(team, player_id):
    if not player_id:
        return ""
    return f"https://assets.nhle.com/mugs/nhl/20262027/{team}/{player_id}.png"


class TexteNHL(HTMLParser):
    """Extrait le texte lisible de la page officielle NHL.com."""
    BLOCS = {"p", "div", "h1", "h2", "h3", "h4", "br", "li"}

    def __init__(self):
        super().__init__()
        self.parts = []
        self.ignore = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.ignore += 1
        elif not self.ignore and tag in self.BLOCS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.ignore:
            self.ignore -= 1
        elif not self.ignore and tag in self.BLOCS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.ignore and data.strip():
            self.parts.append(data.strip())


def infos_nhl_officielles():
    """Lit les compositions et le rapport de statut publiés par NHL.com."""
    urls = [
        "https://www.nhl.com/news/nhl-lineup-projections-2026-27-season",
        "https://www.nhl.com/news/nhl-lineup-projections-2026-2027-season",
    ]
    for url in urls:
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleNHL/2.3)"}
            )
            with urllib.request.urlopen(req, timeout=25) as r:
                html = r.read().decode("utf-8", errors="replace")
            parser = TexteNHL()
            parser.feed(html)
            lignes = [" ".join(x.split()) for x in "\n".join(parser.parts).splitlines()]
            lignes = [x for x in lignes if x]
            resultats = {}
            debuts = [i for i, x in enumerate(lignes) if " at " in x and "(" in x and ")" in x]
            for n, debut in enumerate(debuts):
                fin_bloc = debuts[n + 1] if n + 1 < len(debuts) else len(lignes)
                bloc = lignes[debut:fin_bloc]
                status_i = next((i for i, x in enumerate(bloc) if "status" in x.lower()), None)
                if status_i is None:
                    continue
                paragraphes = [
                    x for x in bloc[status_i + 1:]
                    if x.lower() not in ("fantasy coverage", "related content", "latest news")
                    and len(x) > 35
                ][:12]
                if paragraphes:
                    resultats[debut] = paragraphes
            if lignes and resultats:
                date_source = next((x for x in lignes if re.fullmatch(
                    r"(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}", x
                )), "Date non indiquée")
                date_source = traduire_fr(date_source)
                print(f"NHL.com OK ({len(resultats)} blocs) : {url}")
                return lignes, resultats, date_source
        except Exception as e:
            print("Actualités NHL.com indisponibles :", url, e)
    return [], {}, "Date non disponible"


def charger_social_local():
    def lire(fichier):
        if os.path.exists(fichier):
            try:
                with open(fichier, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    print(f"{fichier} chargé : {sum(len(v) for v in data.values() if isinstance(v, list))} entrées")
                    return data
            except Exception as e:
                print(fichier, "illisible :", e)
        else:
            print(f"{fichier} absent")
        return {}

    # Les trois fichiers sont des sources de données. Le fichier code (1).json
    # contient le référentiel historique des 32 équipes et doit être exploité.
    referentiel = lire("code (1).json")
    auto = lire("social_auto.json")
    manuelles = lire("social_feeds.json")

    resultat = {}
    for source_index, source in enumerate((referentiel, auto, manuelles)):
        for equipe, entrees in source.items():
            if not isinstance(entrees, list):
                continue
            resultat.setdefault(equipe, [])
            for entree in entrees:
                if not isinstance(entree, dict):
                    continue
                entree = dict(entree)
                texte = str(entree.get("texte", "")).strip()
                # Les lignes INFO NHL sont seulement des liens de référence,
                # pas des nouvelles : les liens officiels sont déjà dans la fiche.
                if not texte or texte.startswith("Référentiel officiel"):
                    continue
                # Le fichier historique contient des annonces sans URL directe.
                # On les conserve, mais elles ne peuvent pas devenir des faits confirmés.
                if source_index == 0:
                    entree["statut_source"] = entree.get("statut", "INCONNU")
                    entree["statut"] = "INCONNU"
                    entree["non_confirme"] = True
                    entree["texte"] = "À vérifier — " + texte
                    entree["source"] = (
                        "Référentiel local non recoupé (source déclarée : "
                        + str(entree.get("source", "non précisée")) + ")"
                    )
                    texte = entree["texte"]
                cle = (
                    texte.casefold(),
                    str(entree.get("url", "")).strip(),
                    str(entree.get("date", "")).strip()
                )
                deja_present = any(
                    (
                        str(x.get("texte", "")).strip().casefold(),
                        str(x.get("url", "")).strip(),
                        str(x.get("date", "")).strip()
                    ) == cle
                    for x in resultat[equipe]
                )
                if not deja_present:
                    resultat[equipe].append(entree)

    return resultat



class LiensActualitesEquipe(HTMLParser):
    """Récupère les titres et liens des articles depuis le site officiel d'une équipe."""
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if href:
                self.current = {"url": href, "texte": []}

    def handle_data(self, data):
        if self.current is not None and data.strip():
            self.current["texte"].append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            texte = " ".join(" ".join(self.current["texte"]).split())
            if texte:
                self.items.append({"url": self.current["url"], "texte": texte})
            self.current = None



class TableauBlessuresCBS(HTMLParser):
    """Lit le tableau public CBS Sports sans confondre ses données avec une annonce officielle."""
    def __init__(self):
        super().__init__()
        self.items = []
        self.date_section = ""
        self.in_heading = False
        self.heading = []
        self.in_row = False
        self.in_cell = False
        self.in_anchor = False
        self.row = []
        self.cell_text = []
        self.anchor_text = []
        self.cell_links = []

    def handle_starttag(self, tag, attrs):
        if tag in ("h3", "h4"):
            self.in_heading = True
            self.heading = []
        elif tag == "tr":
            self.in_row = True
            self.row = []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell = True
            self.cell_text = []
            self.cell_links = []
        elif tag == "a" and self.in_cell:
            self.in_anchor = True
            self.anchor_text = []

    def handle_data(self, data):
        if self.in_heading:
            self.heading.append(data.strip())
        if self.in_cell and data.strip():
            self.cell_text.append(data.strip())
        if self.in_anchor and data.strip():
            self.anchor_text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self.in_anchor:
            valeur = " ".join(self.anchor_text).strip()
            if valeur:
                self.cell_links.append(valeur)
            self.in_anchor = False
        elif tag in ("td", "th") and self.in_cell:
            self.row.append({
                "texte": " ".join(self.cell_text).strip(),
                "liens": self.cell_links[:]
            })
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            valeurs = [c.get("texte", "") for c in self.row]
            if len(valeurs) >= 5 and valeurs[0].upper() not in ("TEAM", "PLAYER"):
                equipe = (self.row[0].get("liens") or [valeurs[0]])[0].upper()
                joueur_liens = self.row[1].get("liens", [])
                joueur = joueur_liens[-1] if joueur_liens else valeurs[1]
                self.items.append({
                    "equipe_source": equipe,
                    "joueur": joueur,
                    "position": valeurs[2],
                    "blessure": valeurs[3],
                    "statut_source": valeurs[4],
                    "date": self.date_section
                })
            self.in_row = False
        elif tag in ("h3", "h4") and self.in_heading:
            self.date_section = " ".join(self.heading).strip()
            self.in_heading = False

def collecter_actualites_equipes(matchs_a_venir):
    """Collecte gratuitement les annonces publiées sur les pages NHL officielles des clubs."""
    equipes = sorted({
        g[c]["abbrev"]
        for g in matchs_a_venir
        for c in ("homeTeam", "awayTeam")
    })
    mots_cles = (
        "injury", "injured", "medical update", "day-to-day", "week-to-week",
        "out ", "placed on", "recalled", "loaned", "practice",
        "morning skate", "line combinations", "lines and", "goalie", "goaltender",
        "starting lineup", "roster", "suspended", "return", "available",
        "blessure", "blessé", "mise à jour médicale", "entraînement"
    )
    mois = (
        "January|February|March|April|May|June|July|August|September|October|November|December"
    )
    resultat = {}
    for equipe in equipes:
        base = SOCIAL_TEAMS.get(equipe, {}).get("web", "")
        if not base:
            continue
        url = base.rstrip("/") + "/news/"
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleNHL/2.3)"}
            )
            with urllib.request.urlopen(req, timeout=18) as reponse:
                html = reponse.read().decode("utf-8", errors="replace")
            parser = LiensActualitesEquipe()
            parser.feed(html)
            entrees = []
            vus = set()
            for item in parser.items:
                titre = item["texte"]
                lien = urljoin(url, item["url"])
                if "/news/" not in lien or lien.rstrip("/") == url.rstrip("/"):
                    continue
                if not any(m in titre.casefold() for m in mots_cles):
                    continue
                if lien in vus:
                    continue
                vus.add(lien)
                date_match = re.search(
                    rf"({mois})\s+\d{{1,2}},\s+\d{{4}}", titre
                )
                date_source = traduire_fr(date_match.group(0)) if date_match else "Date non indiquée"
                entrees.append({
                    "equipe": equipe,
                    "statut": classer_info_nhl(titre),
                    "texte": traduire_fr(titre),
                    "texte_en": titre,
                    "source": f"Site officiel NHL — {equipe}",
                    "date": date_source,
                    "url": lien
                })
                if len(entrees) >= 12:
                    break
            if entrees:
                resultat[equipe] = entrees
                print(f"Actualités officielles {equipe} : {len(entrees)}")
            else:
                print(f"Aucune actualité ciblée trouvée pour {equipe}")
        except Exception as e:
            print(f"Actualités officielles indisponibles pour {equipe} :", e)
        time.sleep(0.25)
    return resultat


def collecter_actualites_nhl(matchs_a_venir):
    """Collecte les actualités publiques du site officiel NHL.com, sans API payante."""
    url = "https://www.nhl.com/news/"
    mots_cles = ("injury", "injured", "status report", "lineup", "starting goalie",
                 "starting goaltender", "goalie", "goaltender", "roster", "suspended",
                 "medical update", "practice", "return", "placed on waivers")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleNHL/2.3)"})
        with urllib.request.urlopen(req, timeout=18) as reponse:
            html = reponse.read().decode("utf-8", errors="replace")
        parser = LiensActualitesEquipe()
        parser.feed(html)
        equipes = sorted({g[c]["abbrev"] for g in matchs_a_venir for c in ("homeTeam", "awayTeam")})
        resultat, vus = [], set()
        for item in parser.items:
            titre = " ".join(item["texte"].split())
            lien = urljoin(url, item["url"])
            if "/news/" not in lien or lien.rstrip("/") == url.rstrip("/") or not any(m in titre.casefold() for m in mots_cles) or lien in vus:
                continue
            vus.add(lien)
            titre_min = titre.casefold()
            concerne = [e for e in equipes if any(n.casefold() in titre_min for n in TEAM_NAMES.get(e, ()) if len(n) > 3)]
            resultat.append({
                "statut": classer_info_nhl(titre),
                "texte": traduire_fr(titre),
                "texte_en": titre,
                "source": "NHL.com — actualités officielles",
                "date": "Date publiée sur NHL.com", "url": lien, "equipes": concerne
            })
            if len(resultat) >= 30:
                break
        print(f"Actualités NHL.com : {len(resultat)} articles officiels")
        return resultat
    except Exception as e:
        print("Flux national NHL.com indisponible :", e)
        return []


def collecter_blessures_cbs(matchs_a_venir):
    """Ajoute les absences CBS comme signaux secondaires à recouper avec les clubs."""
    url = "https://www.cbssports.com/nhl/injuries/daily/"
    correspondance = {
        "LV": "VGK", "NJ": "NJD", "TB": "TBL", "MON": "MTL",
        "CLB": "CBJ", "LA": "LAK", "SJ": "SJS"
    }
    equipes = {g[c]["abbrev"] for g in matchs_a_venir for c in ("homeTeam", "awayTeam")}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleNHL/2.3)"})
        with urllib.request.urlopen(req, timeout=18) as reponse:
            html = reponse.read().decode("utf-8", errors="replace")
        parser = TableauBlessuresCBS()
        parser.feed(html)
        aujourd_hui = datetime.now(ZoneInfo("America/New_York")).date()
        resultat = []
        for entree in parser.items:
            equipe = correspondance.get(entree["equipe_source"], entree["equipe_source"])
            if equipe not in equipes:
                continue
            # Les raisons personnelles ou non médicales ne sont pas reprises.
            if entree["blessure"].casefold() in ("personal", "not injury related"):
                continue
            date_entree = None
            for fmt in ("%A, %B %d, %Y", "%B %d, %Y"):
                try:
                    date_entree = datetime.strptime(entree["date"], fmt).date()
                    break
                except ValueError:
                    pass
            if date_entree and (aujourd_hui - date_entree).days > 3:
                continue
            statut = entree["statut_source"]
            resultat.append({
                "equipe": equipe,
                "joueur": entree["joueur"],
                "position": entree["position"],
                "blessure": entree["blessure"],
                "statut_source": statut,
                "date": entree["date"] or "Date non indiquée",
                "source": "CBS Sports — signal secondaire à confirmer",
                "url": url
            })
        print(f"Signal secondaire CBS Sports : {len(resultat)} absences récentes")
        return resultat
    except Exception as e:
        print("Tableau CBS Sports indisponible :", e)
        return []

def classer_info_nhl(texte):
    t = texte.lower()
    incertain = (
        "expected", "likely", "could", " may ", "might", "questionable",
        "day to day", "day-to-day", "game-time decision", "probable", "possibly"
    )
    confirme = (
        "will not play", "will miss", "ruled out", "placed on injured reserve",
        "will start", "is out", "has been ruled out", "will play", "confirmed"
    )
    a_confirme = any(m in t for m in confirme)
    a_incertain = any(m in t for m in incertain)
    if a_confirme and a_incertain:
        return "CONTRADICTOIRE"
    if a_confirme:
        return "CONFIRMÉ"
    if a_incertain:
        return "PROBABLE"
    return "INCONNU"


_CACHE_TRADUCTIONS = {}
_DERNIERE_REQUETE_TRADUCTION = 0.0
_TRADUCTION_PAUSE_JUSQUA = 0.0


def traduire_fr(texte):
    """Traduit en français avec cache et limitation des appels au service gratuit."""
    global _DERNIERE_REQUETE_TRADUCTION, _TRADUCTION_PAUSE_JUSQUA
    if not texte:
        return texte
    original = " ".join(str(texte).split())
    if original in _CACHE_TRADUCTIONS:
        return _CACHE_TRADUCTIONS[original]

    # Après une limitation 429, on suspend les nouveaux appels plutôt que
    # de marteler le service. Le texte source reste toujours disponible.
    if time.monotonic() < _TRADUCTION_PAUSE_JUSQUA:
        resultat = "Traduction indisponible — texte original : " + original
        _CACHE_TRADUCTIONS[original] = resultat
        return resultat

    try:
        # Le service public limite fortement les requêtes ; espacement accru.
        attente = 2.5 - (time.monotonic() - _DERNIERE_REQUETE_TRADUCTION)
        if attente > 0:
            time.sleep(attente)
        url = (
            "https://translate.googleapis.com/translate_a/single"
            "?client=gtx&sl=auto&tl=fr&dt=t&q=" + quote(original)
        )
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleNHL/2.3)"}
        )
        _DERNIERE_REQUETE_TRADUCTION = time.monotonic()
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.load(r)
        traduit = "".join(
            segment[0] for segment in data[0]
            if isinstance(segment, list) and segment and segment[0]
        ).strip()
        if not traduit or traduit.casefold() == original.casefold():
            raise ValueError("Traduction vide ou identique au texte source")

        corrections = (
            (r"\bjour après jour\b", "au jour le jour"),
            (r"\bdécision au moment du match\b", "décision juste avant le match"),
            (r"\bdécision au moment de la partie\b", "décision juste avant le match"),
            (r"\bliste des blessés à long terme\b", "liste des blessés longue durée"),
            (r"\bblessure du bas du corps\b", "blessure au bas du corps"),
            (r"\bblessure du haut du corps\b", "blessure au haut du corps"),
        )
        for motif, remplacement in corrections:
            traduit = re.sub(motif, remplacement, traduit, flags=re.IGNORECASE)
        _CACHE_TRADUCTIONS[original] = traduit
        return traduit
    except Exception as e:
        if "429" in str(e):
            # Après un refus, on laisse le service se rétablir plus longtemps.
            _TRADUCTION_PAUSE_JUSQUA = time.monotonic() + 180
        print("Traduction automatique indisponible :", e)
        resultat = "Traduction indisponible — texte original : " + original
        _CACHE_TRADUCTIONS[original] = resultat
        return resultat


def traduire_blessure_cbs(texte):
    """Traduit localement les motifs et statuts CBS les plus courants."""
    resultat = str(texte or "")
    corrections = (
        (r"\bupper body\b", "haut du corps"),
        (r"\blower body\b", "bas du corps"),
        (r"\binjured reserve\b", "liste des blessés"),
        (r"\blong.term injured reserve\b", "liste des blessés longue durée"),
        (r"\bday.to.day\b", "au jour le jour"),
        (r"\bquestionable\b", "incertain"),
        (r"\bundisclosed\b", "non divulgué"),
        (r"\billness\b", "maladie"),
        (r"\bconcussion\b", "commotion cérébrale"),
        (r"\bout\b", "absent"),
        (r"\bexpected to return\b", "retour attendu"),
    )
    for motif, remplacement in corrections:
        resultat = re.sub(motif, remplacement, resultat, flags=re.IGNORECASE)
    return resultat


def extraire_raison_absence(texte, nom_gardien, equipe_abbrev=None, prenom_complet=None):
    """Extrait la raison d'absence d'un gardien en limitant les homonymes NHL."""
    if not texte or not nom_gardien:
        return None

    parts = nom_gardien.strip().lower().split()
    nom_famille = parts[-1] if parts else ""
    if len(nom_famille) < 3:
        return None

    nom_complet = (prenom_complet or nom_gardien).strip().lower()
    mots_equipe = TEAM_NAMES.get(equipe_abbrev or "", ())
    mots_gardien = (
        "goalie", "goaltender", "netminder", "gardien", "backup",
        "crease", "will start", "expected to start", "starter", "ir", "injured"
    )

    motifs = [
        ("lower-body", "Blessure bas du corps"),
        ("lower body", "Blessure bas du corps"),
        ("bas du corps", "Blessure bas du corps"),
        ("upper-body", "Blessure haut du corps"),
        ("upper body", "Blessure haut du corps"),
        ("haut du corps", "Blessure haut du corps"),
        ("injured reserve", "Liste des blessés (IR)"),
        ("ltir", "Liste des blessés longue durée (LTIR)"),
        ("illness", "Maladie"),
        ("maladie", "Maladie"),
        ("concussion", "Commotion"),
        ("commotion", "Commotion"),
        ("personal", "Raisons personnelles"),
        ("day-to-day", "Évalué au jour le jour"),
        ("day to day", "Évalué au jour le jour"),
        ("maintenance", "Entretien / repos"),
        ("healthy scratch", "Laissé de côté (choix)"),
        ("undisclosed", "Blessure non divulguée"),
        ("rest", "Repos"),
        ("injury", "Blessure"),
        ("blessure", "Blessure"),
    ]

    phrases = re.split(r"(?<=[.!?])\s+|\n+", texte)
    for phrase in phrases:
        p = phrase.lower()
        match_complet = len(nom_complet.split()) >= 2 and nom_complet in p
        match_famille = bool(re.search(rf"\b{re.escape(nom_famille)}\b", p))
        if not (match_complet or match_famille):
            continue

        if not match_complet:
            ctx_ok = any(m in p for m in mots_gardien) or any(m in p for m in mots_equipe)
            if not ctx_ok:
                continue

        for cle, label in motifs:
            if cle in p:
                return label
    return None


def actualites_match_nhl(g, social_data):
    lignes, blocs, date_source = donnees_nhl
    items = []
    equipes = []
    abbrevs = [g["homeTeam"]["abbrev"], g["awayTeam"]["abbrev"]]

    for cle in ("homeTeam", "awayTeam"):
        e = g[cle]
        nom = e.get("commonName", {}).get("default", "")
        place = e.get("placeName", {}).get("default", "")
        if not nom:
            nom = e.get("name", {}).get("default", "")
        equipes.append((place + " " + nom).strip().lower())

    if lignes:
        for debut in blocs:
            titre = lignes[debut].lower()
            if all(any(mot and mot in titre for mot in nom.split()) for nom in equipes):
                for paragraphe in blocs[debut][:8]:
                    # Un paragraphe NHL peut réunir plusieurs joueurs avec des
                    # statuts différents. On sépare les phrases pour éviter de
                    # classer tout le groupe comme « contradictoire ».
                    morceaux = re.split(
                        r"\s+…\s+|(?<=[.!?])\s+(?=[A-Z])",
                        paragraphe
                    )
                    for morceau in morceaux:
                        morceau = " ".join(morceau.split()).strip(" …")
                        if len(morceau) < 25:
                            continue
                        items.append({
                            "statut": classer_info_nhl(morceau),
                            "texte": traduire_fr(morceau),
                            "texte_en": morceau,
                            "source": "NHL.com — rapport de statut",
                            "date": date_source,
                            "url": "https://www.nhl.com/news/nhl-lineup-projections-2026-27-season"
                        })
                break

    for entree in social_data.get("NHL", []):
        equipes_article = entree.get("equipes", [])
        texte_article = str(entree.get("texte", "")).casefold()
        texte_original = str(entree.get("texte_en", entree.get("texte", ""))).casefold()
        if any(t in equipes_article for t in abbrevs):
            items.append({
                "statut": entree.get("statut", "INCONNU"), "texte": entree.get("texte", ""),
                "texte_en": entree.get("texte_en", entree.get("texte", "")),
                "source": entree.get("source", "NHL.com"),
                "date": entree.get("date", date_source), "url": entree.get("url", "https://www.nhl.com/news/")
            })

    for entree in social_data.get("CBS", []):
        if entree.get("equipe") in abbrevs:
            items.append({
                "statut": "INCONNU",
                "texte": (
                    f"Signal CBS Sports à recouper — {entree.get('joueur', 'Joueur')} "
                    f"({entree.get('position', '?')}) : "
                    f"{traduire_blessure_cbs(entree.get('blessure', 'motif non précisé'))}, "
                    f"{traduire_blessure_cbs(entree.get('statut_source', 'statut non précisé'))}. "
                    "Information secondaire, non confirmée par le club."
                ),
                "texte_en": (
                    f"CBS Sports signal to cross-check — {entree.get('joueur', 'Player')} "
                    f"({entree.get('position', '?')}) : {entree.get('blessure', 'reason not specified')}, "
                    f"{entree.get('statut_source', 'status not specified')}. "
                    "Secondary information, not confirmed by the team."
                ),
                "source": entree.get("source", "CBS Sports — signal secondaire"),
                "date": traduire_fr(entree.get("date", date_source)),
                "url": entree.get("url", "https://www.cbssports.com/nhl/injuries/daily/")
            })

    for t in abbrevs:
        for entree in social_data.get(t, []):
            txt = (entree.get("texte") or "").strip()
            if not txt or txt.startswith("Référentiel officiel"):
                continue
            statut_brut = str(entree.get("statut", classer_info_nhl(txt))).upper()
            statut_fr = {
                "CONFIRMED": "CONFIRMÉ", "CONFIRME": "CONFIRMÉ",
                "LIKELY": "PROBABLE", "QUESTIONABLE": "PROBABLE",
                "UNKNOWN": "INCONNU", "INFO NHL": "INCONNU"
            }.get(statut_brut, statut_brut)
            items.append({
                "statut": statut_fr,
                "texte": txt,
                "texte_en": txt,
                "source": entree.get("source", f"Compte officiel {t}"),
                "equipe": t,
                "date": entree.get("date", date_source),
                "url": entree.get("url", SOCIAL_TEAMS.get(t, {}).get("web", "#"))
            })

    return items


def collecter_youtube_nhl(matchs_a_venir):
    """Lit le flux RSS public de la chaîne YouTube officielle NHL."""
    url = "https://www.youtube.com/feeds/videos.xml?channel_id=UCqFMzb-4AUf6WAIbl132QKA"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TripleNHL/2.3"})
        with urllib.request.urlopen(req, timeout=18) as reponse:
            racine = ET.fromstring(reponse.read())
        ns = {"a": "http://www.w3.org/2005/Atom"}
        equipes = sorted({g[c]["abbrev"] for g in matchs_a_venir for c in ("homeTeam", "awayTeam")})
        resultat, vus = [], set()
        for entree in racine.findall("a:entry", ns):
            titre = (entree.findtext("a:title", default="", namespaces=ns) or "").strip()
            lien_el = entree.find("a:link", ns)
            lien = lien_el.get("href", "") if lien_el is not None else ""
            publie = entree.findtext("a:published", default="", namespaces=ns)
            if not titre or not lien or lien in vus:
                continue
            vus.add(lien)
            titre_min = titre.casefold()
            concerne = [e for e in equipes if any(n.casefold() in titre_min for n in TEAM_NAMES.get(e, ()) if len(n) > 3)]
            if not concerne:
                continue
            resultat.append({
                "statut": "INCONNU", "texte": "Vidéo officielle NHL : " + traduire_fr(titre),
                "texte_en": titre, "source": "Chaîne YouTube officielle NHL (flux public)",
                "date": publie[:10] if publie else "Date non indiquée", "url": lien, "equipes": concerne
            })
            if len(resultat) >= 12:
                break
        print(f"Flux YouTube officiel NHL : {len(resultat)} vidéos liées aux équipes à venir")
        return resultat
    except Exception as e:
        print("Flux YouTube officiel NHL indisponible :", e)
        return []


def charger_stats_speciales():
    """Charge les taux d'unités spéciales depuis le rapport officiel NHL team/summary."""
    maintenant = datetime.now(ZoneInfo("America/New_York"))
    debut = maintenant.year if maintenant.month >= 7 else maintenant.year - 1
    saison = int(f"{debut}{debut + 1}")
    # L'API Stats NHL accepte directement ce filtre Cayenne.
    # On évite les paramètres secondaires qui peuvent provoquer un HTTP 400.
    params = {
        "isAggregate": "false",
        "isGame": "false",
        "start": 0,
        "limit": 50,
        "sort": "points",
        "factCayenneExp": "gamesPlayed>=1",
        "cayenneExp": f"seasonId={saison} and gameTypeId=2"
    }
    url = "https://api.nhle.com/stats/rest/en/team/summary?" + urlencode(params)
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleSports/1.0)"}
        )
        with urllib.request.urlopen(req, timeout=25) as reponse:
            payload = json.loads(reponse.read().decode("utf-8"))
        resultat = {}
        for ligne in payload.get("data", []):
            equipe = ligne.get("teamAbbrev") or ligne.get("team_abbrev")
            if not equipe:
                nom_complet = str(ligne.get("teamFullName", "")).casefold()
                equipe = next((
                    abbr for abbr, noms in TEAM_NAMES.items()
                    if any(nom.casefold() in nom_complet for nom in noms)
                ), None)
            pp = ligne.get("powerPlayPct", ligne.get("powerPlayPercentage"))
            pk = ligne.get("penaltyKillPct", ligne.get("penaltyKillPercentage"))
            if equipe and pp is not None and pk is not None:
                pp, pk = float(pp), float(pk)
                resultat[equipe] = {
                    "pp": pp / 100 if pp > 1 else pp,
                    "pk": pk / 100 if pk > 1 else pk,
                    "matchs": int(ligne.get("gamesPlayed", 0)),
                    "saison": saison
                }
        if not resultat:
            raise ValueError("Aucune donnée powerplay/penalty kill dans team/summary.")
        print(f"Statistiques spéciales NHL : {len(resultat)} équipes chargées depuis team/summary ({saison})")
        return resultat
    except Exception as e:
        print("Statistiques powerplay/penalty kill indisponibles :", e)
        return {}

def get(path):
    for essai in range(3):
        try:
            req = urllib.request.Request(API + path, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception:
            if essai == 2:
                raise
            time.sleep(5)


stats_speciales = charger_stats_speciales()

games, stats_g, anciens = {}, {}, {}
ids_equipe = {}
gardiens_equipe = {}
xg = {}

try:
    url = "https://moneypuck.com/moneypuck/playerData/seasonSummary/2026/regular/skaters.csv"
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "Triple-perso"}),
        timeout=60
    ) as r:
        for l in csv.DictReader(io.StringIO(r.read().decode("utf-8"))):
            if l["situation"] == "all":
                xg[int(l["playerId"])] = (
                    float(l["I_F_xGoals"]),
                    float(l["I_F_goals"]),
                    int(float(l["games_played"]))
                )
except Exception as e:
    print("xG indisponibles :", e)

for t in TEAMS:
    for g in get(f"club-schedule-season/{t}/now")["games"]:
        if g["gameType"] == 2:
            games[g["id"]] = g

    try:
        for g in get(f"club-schedule-season/{t}/20252026")["games"]:
            if g["gameType"] in (2, 3):
                anciens[g["id"]] = g
    except Exception:
        pass

    try:
        for x in get(f"club-stats/{t}/now")["goalies"]:
            stats_g[x["playerId"]] = x
            ids_equipe.setdefault(t, set()).add(x["playerId"])
    except Exception as e:
        print(f"Statistiques des gardiens indisponibles pour {t} :", e)

    # Le roster NHL permet de conserver les gardiens même s’ils sont absents
    # de la feuille du dernier match. C’est essentiel pour afficher les absences.
    try:
        roster = get(f"roster/{t}/current")
        gardiens_equipe[t] = []
        for p in roster.get("goalies", []):
            pid = p.get("id") or p.get("playerId")
            if not pid:
                continue
            prenom = p.get("firstName", {}).get("default", "") if isinstance(p.get("firstName"), dict) else p.get("firstName", "")
            nom = p.get("lastName", {}).get("default", "") if isinstance(p.get("lastName"), dict) else p.get("lastName", "")
            gardiens_equipe[t].append({
                "playerId": pid,
                "name": {"default": (prenom + " " + nom).strip() or "Gardien NHL"},
                "starter": False
            })
            ids_equipe.setdefault(t, set()).add(pid)
    except Exception as e:
        gardiens_equipe[t] = []
        print(f"Effectif des gardiens indisponible pour {t} :", e)

    time.sleep(0.5)

games = sorted(games.values(), key=lambda g: g["startTimeUTC"])
joues = [g for g in games if g["gameState"] in ("OFF", "FINAL")]
today = datetime.now(ZoneInfo("America/New_York")).date()
fin = today + timedelta(days=7)
avenir = [
    g for g in games
    if g not in joues and today <= date.fromisoformat(g["gameDate"]) < fin
]

donnees_nhl = infos_nhl_officielles()
social_data = charger_social_local()
# Sources officielles : NHL.com et pages d'actualités des clubs.
social_data.setdefault("NHL", []).extend(collecter_actualites_nhl(avenir))
social_data.setdefault("NHL", []).extend(collecter_youtube_nhl(avenir))
actualites_equipes = collecter_actualites_equipes(avenir)
for equipe, entrees in actualites_equipes.items():
    social_data.setdefault(equipe, []).extend(entrees)
# Source indépendante complémentaire : CBS Sports (jamais traitée comme confirmation officielle).
social_data["CBS"] = collecter_blessures_cbs(avenir)

diagnostics_sources = {
    "Rapport de statut NHL": len(donnees_nhl[1]),
    "Actualités NHL.com": sum(1 for x in social_data.get("NHL", []) if x.get("source") == "NHL.com — actualités officielles"),
    "Actualités des clubs": sum(1 for t in TEAMS for x in social_data.get(t, []) if str(x.get("source", "")).startswith("Site officiel NHL")),
    "Blessures CBS (secondaires)": len(social_data.get("CBS", [])),
    "Vidéos YouTube NHL": sum(1 for x in social_data.get("NHL", []) if "YouTube officiel" in str(x.get("source", ""))),
    "Équipes avec statistiques powerplay/PK": len(stats_speciales)
}
sources_html = '<details class="discret"><summary>État des sources récupérées à cette mise à jour</summary><ul>' + ''.join(
    f'<li>{nom} : {nombre} élément(s)</li>' for nom, nombre in diagnostics_sources.items()
) + '</ul><p class="meta">Un compteur à zéro signifie qu’aucune donnée n’a été récupérée pour cette source lors de cette exécution. Les signaux CBS et YouTube ne valent pas confirmation officielle d’une blessure ou d’un titulaire.</p></details>'

# Réseaux sociaux officiels uniquement : liens directs, sans scraping payant ou non autorisé.
SOCIAL_OFFICIELS_NHL = {
    "x": "https://x.com/LNH_FR",
    "instagram": "https://www.instagram.com/nhl/",
    "youtube": "https://www.youtube.com/@NHL",
    "site": "https://www.nhl.com/news/"
}

# Historique des matchs officiels NHL : saison actuelle + saison précédente.
# Les saisons sont séparées pour exclure la pause estivale.
historique_repos = [
    g for g in list(anciens.values()) + joues
    if g.get("gameType") == 2 and g.get("gameState") in ("OFF", "FINAL")
]


def side(g, t):
    home = g["homeTeam"]["abbrev"] == t
    moi, lui = (g["homeTeam"], g["awayTeam"]) if home else (g["awayTeam"], g["homeTeam"])
    return home, moi.get("score", 0), lui.get("score", 0), lui["abbrev"]


def stats(liste, t):
    if not liste:
        return None
    r = [side(g, t) for g in liste]
    return {
        "n": len(r),
        "v": sum(a > b for _, a, b, _ in r),
        "bp": round(sum(x[1] for x in r) / len(r), 2),
        "bc": round(sum(x[2] for x in r) / len(r), 2)
    }


def coeff_lieu(t, home):
    """Calcule automatiquement le multiplicateur domicile/extérieur sur une
    saison glissante (saison actuelle + 2025-2026 si moins de 15 matchs au lieu).
    Écarte la saison précédente s'il y a un gros écart (>= 0.75 but/match)."""
    defaut = 1.05 if home else 0.95
    actuels = [
        x for x in joues
        if t in (x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"])
    ]
    prec = [
        x for x in anciens.values()
        if x["gameState"] in ("OFF", "FINAL")
        and t in (x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"])
    ]
    act_lieu = [x for x in actuels if side(x, t)[0] == home]
    prec_lieu = [x for x in prec if side(x, t)[0] == home]

    st_act_l = stats(act_lieu, t)
    st_prec_l = stats(prec_lieu, t)

    ecart_important = False
    if st_act_l and st_prec_l and st_act_l["n"] >= 5:
        if abs(st_act_l["bp"] - st_prec_l["bp"]) >= 0.75:
            ecart_important = True

    if st_act_l and st_act_l["n"] >= 15:
        echantillon = actuels
        ech_lieu = act_lieu
        mode = "saison en cours"
    elif ecart_important or not prec:
        echantillon = actuels
        ech_lieu = act_lieu
        mode = "saison en cours (gros écart détecté)" if ecart_important else "saison en cours"
    else:
        echantillon = prec + actuels
        ech_lieu = prec_lieu + act_lieu
        mode = "saison glissante"

    st_glob = stats(echantillon, t)
    st_lieu = stats(ech_lieu, t)
    if not st_glob or not st_lieu or st_glob["bp"] <= 0 or st_lieu["n"] < 3:
        return defaut, "défaut"

    ratio = st_lieu["bp"] / st_glob["bp"]
    poids = min(1.0, st_lieu["n"] / 20.0)
    coeff = poids * ratio + (1.0 - poids) * defaut
    coeff = max(0.88, min(1.14, coeff))
    return round(coeff, 3), mode


cache = {}


def box(i):
    if i not in cache:
        try:
            cache[i] = get(f"gamecenter/{i}/boxscore")
        except Exception:
            cache[i] = {}
        time.sleep(0.3)
    return cache[i]


def equipe(b, t):
    c = "homeTeam" if b.get("homeTeam", {}).get("abbrev") == t else "awayTeam"
    autre = "awayTeam" if c == "homeTeam" else "homeTeam"
    return (
        b.get("playerByGameStats", {}).get(c, {}),
        b.get(c, {}).get("sog"),
        b.get(autre, {}).get("sog")
    )


def moyenne(v):
    v = [x for x in v if x is not None]
    return round(sum(v) / len(v), 1) if v else None


def detail(t, g, passes, infos_match):
    recents = [equipe(box(x["id"]), t) for x in passes[-10:]]
    dernier = recents[-1][0] if recents else {}
    proche = (
        datetime.fromisoformat(g["startTimeUTC"].replace("Z", "+00:00")).timestamp()
        - time.time() < 5400
    )
    # Une feuille n'est dite officielle que lorsque NHL passe le match en PRE
    # (échauffement) ou en jeu, et que l'effectif de match est suffisamment complet.
    etat_match = str(g.get("gameState", "")).upper()
    box_actuel = box(g["id"]) if proche and etat_match in ("PRE", "LIVE", "CRIT") else {}
    actuel = equipe(box_actuel, t)[0] if box_actuel else {}
    joueurs_actuels = actuel.get("forwards", []) and actuel.get("defense", [])
    gardiens_actuels = actuel.get("goalies", [])
    officielle_match = bool(
        etat_match in ("PRE", "LIVE", "CRIT")
        and len(actuel.get("forwards", [])) >= 10
        and len(actuel.get("defense", [])) >= 5
        and len(gardiens_actuels) >= 1
    )
    compo = actuel if officielle_match else dernier
    heure_composition = (
        datetime.now(ZoneInfo("Europe/Paris")).strftime("%H:%M")
        if officielle_match else None
    )
    hier = passes and (
        date.fromisoformat(g["gameDate"])
        - date.fromisoformat(passes[-1]["gameDate"])
    ).days == 1

    texte_match = "\n".join(
        x.get("texte_en", "") + "\n" + x.get("texte", "")
        for x in infos_match
        if x.get("statut") in ("CONFIRMÉ", "PROBABLE")
    )
    texte_global_nhl = "\n".join(donnees_nhl[0]) if donnees_nhl[0] else ""
    texte_social_equipe = "\n".join(
        (x.get("texte") or "") for x in social_data.get(t, [])
        if not x.get("non_confirme")
        and not (x.get("texte") or "").startswith("Référentiel officiel")
    )

    # Fusionne les gardiens du dernier match avec le roster actuel NHL.
    # Ainsi, un gardien absent de la feuille de match reste visible dans la fiche.
    gardiens = {}
    for p in compo.get("goalies", []) + gardiens_equipe.get(t, []):
        pid = p.get("playerId")
        if pid:
            gardiens[pid] = p

    fiches = []
    for p in gardiens.values():
        pid = p.get("playerId")
        nom_g = p.get("name", {}).get("default", "?")
        saison = stats_g.get(pid, {})
        prenom_s = saison.get("firstName", {}).get("default", "")
        nom_s = saison.get("lastName", {}).get("default", "")
        prenom_complet = f"{prenom_s} {nom_s}".strip() or None

        matchs_g = [
            q for r in recents
            for q in r[0].get("goalies", [])
            if q.get("playerId") == pid
        ]
        titul = sum(bool(q.get("starter")) for q in matchs_g)
        tirs = sum(q.get("shotsAgainst", 0) for q in matchs_g)
        arrets = sum(q.get("saves", 0) for q in matchs_g)
        poids = titul + 0.5

        if hier and any(
            q.get("playerId") == pid and q.get("starter")
            for q in dernier.get("goalies", [])
        ):
            poids *= 0.15

        raison = (
            extraire_raison_absence(texte_match, nom_g, t, prenom_complet)
            or extraire_raison_absence(texte_social_equipe, nom_g, t, prenom_complet)
            or extraire_raison_absence(texte_global_nhl, nom_g, t, prenom_complet)
        )

        fiches.append({
            "id": pid,
            "photo": photo_url(t, pid),
            "nom": nom_g,
            "titul": titul,
            "poids": poids,
            "sur": bool(p.get("starter")) and compo is actuel,
            "sv10": round(100 * arrets / tirs, 1) if tirs else None,
            "sv": round(100 * saison["savePercentage"], 1)
            if saison.get("savePercentage") else None,
            "mj": saison.get("gamesPlayed"),
            "raison": raison
        })

    for f, p in (
        (f, p)
        for f in fiches
        for p in gardiens.values()
        if f["nom"] == p.get("name", {}).get("default", "?")
    ):
        lignes = []
        for x, r in zip(passes[-10:], recents):
            for q in r[0].get("goalies", []):
                if q.get("playerId") == p.get("playerId") and q.get("shotsAgainst"):
                    lignes.append((
                        x["gameDate"][5:],
                        side(x, t)[3],
                        q.get("saves", 0),
                        q["shotsAgainst"]
                    ))
        f["matchs"] = [
            f"{d} c. {adv} : {a} arrêts sur {n}"
            for d, adv, a, n in lignes[-5:]
        ][::-1]
        f["moy"] = moyenne([l[2] for l in lignes])

    buteurs = []
    for p in compo.get("forwards", []) + compo.get("defense", []):
        i = p.get("playerId")
        m = [
            q for r in recents
            for k in ("forwards", "defense")
            for q in r[0].get(k, [])
            if q.get("playerId") == i
        ]
        if not m:
            continue

        tirs = sum(q.get("sog", q.get("shots", 0)) for q in m) / len(m)
        buts = sum(q.get("goals", 0) for q in m)
        x = xg.get(i)
        base = 0.3 * tirs * 0.105 + 0.2 * buts / len(m)
        base += 0.5 * (x[0] / x[2] if x and x[2] else tirs * 0.105)
        buteurs.append({
            "id": i,
            "photo": photo_url(t, i),
            "nom": p.get("name", {}).get("default", "?"),
            "chance": round(100 * (1 - math.exp(-base))),
            "buts": buts,
            "n": len(m),
            "tirs": round(tirs, 1),
            "xg": round(x[0], 1) if x else None,
            "reels": int(x[1]) if x else None,
            "retard": bool(x and x[0] - x[1] >= 1.5)
        })

    buteurs = sorted(buteurs, key=lambda b: -b["chance"])[:6]

    defenseurs_off = []
    for p in compo.get("defense", []):
        i = p.get("playerId")
        m = [
            q for r in recents
            for q in r[0].get("defense", [])
            if q.get("playerId") == i
        ]
        if not m:
            continue
        tirs = sum(q.get("sog", q.get("shots", 0)) for q in m) / len(m)
        buts = sum(q.get("goals", 0) for q in m)
        if buts < 1 and tirs < 1.8:
            continue
        x = xg.get(i)
        xg_par_m = (x[0] / x[2]) if (x and x[2]) else (tirs * 0.065)
        score_off = 0.45 * (buts / len(m)) + 0.35 * xg_par_m + 0.2 * (tirs * 0.065)
        defenseurs_off.append({
            "id": i,
            "photo": photo_url(t, i),
            "nom": p.get("name", {}).get("default", "?"),
            "chance": round(100 * (1 - math.exp(-max(0.0, score_off)))),
            "buts": buts,
            "n": len(m),
            "tirs": round(tirs, 1),
            "xg": round(x[0], 1) if x else None,
            "reels": int(x[1]) if x else None,
            "retard": bool(x and x[0] - x[1] >= 1.0)
        })
    defenseur_off = max(defenseurs_off, key=lambda d: (d["chance"], d["tirs"]), default=None)

    # Une annonce d’absence est affichée même si le gardien ne figure pas
    # dans la feuille du match. Une raison n’est jamais déduite des seules stats.
    total = sum(f["poids"] for f in fiches)
    connu = any(f["sur"] for f in fiches)
    for f in fiches:
        f["chance"] = (
            (100 if f["sur"] else 0)
            if connu else round(100 * f["poids"] / total)
        ) if total else 0
    fiches.sort(key=lambda f: -f["chance"])

    meilleur = max(
        (
            v for v in stats_g.values()
            if v.get("playerId") in ids_equipe.get(t, ())
            and v.get("gamesPlayed", 0) >= 8
        ),
        key=lambda v: v.get("savePercentage", 0),
        default=None
    )

    alerte = None
    gk_absent = False
    if meilleur:
        nom = meilleur.get("lastName", {}).get("default", "?")
        prenom = meilleur.get("firstName", {}).get("default", "")
        complet = f"{prenom} {nom}".strip()
        c = next(
            (f["chance"] for f in fiches if f["id"] == meilleur.get("playerId")),
            next((f["chance"] for f in fiches if f["nom"].endswith(nom)), 0)
        )
        raison_meilleur = (
            extraire_raison_absence(texte_match, nom, t, complet)
            or extraire_raison_absence(texte_social_equipe, nom, t, complet)
            or extraire_raison_absence(texte_global_nhl, nom, t, complet)
        )
        if c < 50:
            gk_absent = True
            motif_txt = f" Motif : {raison_meilleur}." if raison_meilleur else ""
            alerte = (
                f"🧤 {nom}, meilleur % d'arrêts de l'équipe, "
                f"risque de ne pas jouer (chance estimée {c} %).{motif_txt}"
            )

    joueurs = {}
    for k in ("forwards", "defense"):
        joueurs[k] = [
            f'{p.get("sweaterNumber", "")} {p.get("name", {}).get("default", "?")}'
            for p in sorted(
                compo.get(k, []),
                key=lambda p: p.get("toi", ""),
                reverse=True
            )
        ]

    noms_roster = [
        nom.split(" ", 1)[1]
        for groupe in joueurs.values()
        for nom in groupe
        if " " in nom
    ]
    absences_confirmees = []
    for info in infos_match:
        texte_abs = str(info.get("texte_en", info.get("texte", "")))
        if info.get("equipe") != t or info.get("statut") != "CONFIRMÉ":
            continue
        source_abs = str(info.get("source", ""))
        if not (source_abs.startswith("Site officiel NHL") or "rapport de statut" in source_abs):
            continue
        if not re.search(r"ruled out|will not play|will miss|is out|injured reserve|suspended", texte_abs, re.I):
            continue
        joueur = next((nom for nom in noms_roster if nom.casefold() in texte_abs.casefold()), None)
        if joueur and joueur not in absences_confirmees:
            absences_confirmees.append(joueur)

    return {
        "absences_confirmees": absences_confirmees,
        "impact_absence": max(0.955, 1 - 0.015 * len(absences_confirmees)),
        "buteurs": buteurs,
        "defenseur_off": defenseur_off,
        "alerte": alerte,
        "gk_absent": gk_absent,
        "fiches": fiches,
        "compo": joueurs,
        "officielle": officielle_match,
        "compo_statut": "OFFICIELLE" if officielle_match else "PROVISOIRE",
        "compo_source": "Feuille de match NHL" if officielle_match else "Dernier match connu (base indicative)",
        "compo_heure": heure_composition,
        "tp": moyenne([r[1] for r in recents]),
        "tc": moyenne([r[2] for r in recents]),
        "social": SOCIAL_TEAMS.get(t, {}),
        "special": stats_speciales.get(t)
    }


def bonus_repos(jours):
    """Ajustement prudent inspiré des résultats NHL par jours de repos."""
    if jours <= 0:
        return 0.97
    if jours == 2:
        return 1.005
    return 1.0


def bonus_defense_repos(jours):
    """Une équipe en back-to-back concède légèrement plus de buts en moyenne."""
    return 1.02 if jours <= 0 else 1.0


def facteurs_repos_personnalises(equipe, repos):
    """Analyse les résultats officiels de l'équipe après 3 jours de repos ou plus.
    Minimum 4 matchs comparables, régression vers la moyenne et plafond +/- 1,5 %.
    """
    if repos < 3 or repos > 10:
        return 1.0, 1.0, 0

    par_saison = {}
    for match in historique_repos:
        if equipe not in (match["homeTeam"]["abbrev"], match["awayTeam"]["abbrev"]):
            continue
        saison = str(match.get("id", ""))[:4]
        if saison:
            par_saison.setdefault(saison, []).append(match)

    comparables, tous_matchs = [], []
    for rencontres in par_saison.values():
        rencontres.sort(key=lambda x: x.get("startTimeUTC", x["gameDate"]))
        precedent = None
        for match in rencontres:
            tous_matchs.append(match)
            jour = date.fromisoformat(match["gameDate"])
            if precedent is not None:
                jours_libres = (jour - precedent).days - 1
                if 3 <= jours_libres <= 10:
                    _, bp, bc, _ = side(match, equipe)
                    comparables.append((bp, bc))
            precedent = jour

    n = len(comparables)
    if n < 4 or not tous_matchs:
        return 1.0, 1.0, n
    reference = stats(tous_matchs, equipe)
    if not reference or not reference["bp"] or not reference["bc"]:
        return 1.0, 1.0, n

    bp_repos = sum(x[0] for x in comparables) / n
    bc_repos = sum(x[1] for x in comparables) / n
    confiance = n / (n + 10)
    attaque = 1 + ((bp_repos / reference["bp"]) - 1) * confiance
    defense = 1 + ((bc_repos / reference["bc"]) - 1) * confiance
    attaque = max(0.985, min(1.015, attaque))
    defense = max(0.985, min(1.015, defense))
    return round(attaque, 4), round(defense, 4), n


def fiche(t, g, home, infos_match):
    passes = [
        x for x in joues
        if t in (x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"])
    ]
    avant = [
        x for x in games
        if t in (x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"])
        and x["gameDate"] < g["gameDate"]
    ]
    dernier_match = max(avant, key=lambda x: x["gameDate"]) if avant else None
    repos = (date.fromisoformat(g["gameDate"]) - date.fromisoformat(dernier_match["gameDate"])).days - 1 if dernier_match else 9
    repos = max(0, repos)

    coeff, coeff_mode = coeff_lieu(t, home)
    repos_bonus = bonus_repos(repos)
    repos_defense = bonus_defense_repos(repos)
    repos_echantillon = 0
    # Le premier match d'une saison reste neutre : la pause estivale n'est pas comparable.
    if avant and repos >= 3:
        repos_bonus, repos_defense, repos_echantillon = facteurs_repos_personnalises(t, repos)

    return {
        "nom": t,
        "repos": repos,
        "repos_bonus": repos_bonus,
        "repos_defense": repos_defense,
        "repos_echantillon": repos_echantillon,
        "coeff": coeff,
        "coeff_mode": coeff_mode,
        "saison": stats(passes, t),
        "cinq": stats(passes[-5:], t),
        "lieu": stats([x for x in passes if side(x, t)[0] == home], t),
        **detail(t, g, passes, infos_match)
    }


def sv_pondere(equipe_fiche):
    total_sv, total_p = 0.0, 0.0
    for f in equipe_fiche.get("fiches", []):
        if f.get("sv") is not None and f.get("chance", 0) > 0:
            total_sv += f["sv"] * f["chance"]
            total_p += f["chance"]
    return (total_sv / total_p) if total_p > 0 else 89.5


matchs = []
raisons_trouvees = 0
for g in avenir:
    h, a = g["homeTeam"]["abbrev"], g["awayTeam"]["abbrev"]
    heure = datetime.fromisoformat(
        g["startTimeUTC"].replace("Z", "+00:00")
    ).astimezone(ZoneInfo("Europe/Paris"))
    infos_match = actualites_match_nhl(g, social_data)

    duels = []
    tous = [
        x for x in anciens.values()
        if x["gameState"] in ("OFF", "FINAL")
    ] + joues

    for x in sorted(tous, key=lambda x: x["gameDate"], reverse=True):
        if {x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"]} != {h, a}:
            continue
        b = box(x["id"])
        marqueurs = []
        for c in ("homeTeam", "awayTeam"):
            for k in ("forwards", "defense"):
                for p in b.get("playerByGameStats", {}).get(c, {}).get(k, []):
                    if p.get("goals"):
                        nb = f' x{p["goals"]}' if p["goals"] > 1 else ""
                        marqueurs.append(
                            f'{p.get("name", {}).get("default", "?")} '
                            f'({b.get(c, {}).get("abbrev", "")}){nb}'
                        )

        duels.append({
            "date": x["gameDate"],
            "ancien": x["id"] in anciens,
            "score": (
                f'{x["homeTeam"]["abbrev"]} '
                f'{x["homeTeam"].get("score", 0)} - '
                f'{x["awayTeam"].get("score", 0)} '
                f'{x["awayTeam"]["abbrev"]}'
            ),
            "buteurs": ", ".join(marqueurs)
        })
        if len(duels) == 6:
            break

    fh = fiche(h, g, True, infos_match)
    fa = fiche(a, g, False, infos_match)

    raisons_trouvees += sum(1 for f in fh["fiches"] + fa["fiches"] if f.get("raison"))

    buts_h = None
    buts_a = None
    h_plus25 = False
    a_plus25 = False
    buts_combines = None
    offensif = False

    if fh["saison"] and fa["saison"]:
        mh = lambda t, k: 0.75 * t["saison"][k] + 0.25 * t["cinq"][k]
        base_h = ((mh(fh, "bp") + mh(fa, "bc")) / 2) * fh["coeff"]
        base_a = ((mh(fa, "bp") + mh(fh, "bc")) / 2) * fa["coeff"]

        def facteur_speciales(attaque, defense):
            sp_a, sp_d = attaque.get("special"), defense.get("special")
            if not sp_a or not sp_d:
                return 1.0
            pp, pk = sp_a.get("pp"), sp_d.get("pk")
            if pp is None or pk is None:
                return 1.0
            facteur = 1 + ((pp - 0.21) + (0.80 - pk)) * 0.22
            return max(0.96, min(1.04, facteur))

        special_h = facteur_speciales(fh, fa)
        special_a = facteur_speciales(fa, fh)
        base_h *= special_h * fh.get("impact_absence", 1.0)
        base_a *= special_a * fa.get("impact_absence", 1.0)

        sv_a = sv_pondere(fa)
        sv_h = sv_pondere(fh)
        # Si aucune statistique fiable n'est disponible pour les gardiens probables,
        # on utilise la référence NHL de 89,5 % et on l'affiche comme telle.
        sv_ref_a = not any(
            f.get("sv") is not None and f.get("chance", 0) > 0
            for f in fa.get("fiches", [])
        )
        sv_ref_h = not any(
            f.get("sv") is not None and f.get("chance", 0) > 0
            for f in fh.get("fiches", [])
        )

        if fh.get("tp") and fa.get("tc"):
            tirs_h = (fh["tp"] + fa["tc"]) / 2
            gk_h = tirs_h * (1 - sv_a / 100) * fh["coeff"]
            buts_h = round((0.6 * base_h + 0.4 * gk_h) * fh["repos_bonus"] * fa["repos_defense"], 2)
        else:
            buts_h = round(base_h * fh["repos_bonus"] * fa["repos_defense"], 2)

        if fa.get("tp") and fh.get("tc"):
            tirs_a = (fa["tp"] + fh["tc"]) / 2
            gk_a = tirs_a * (1 - sv_h / 100) * fa["coeff"]
            buts_a = round((0.6 * base_a + 0.4 * gk_a) * fa["repos_bonus"] * fh["repos_defense"], 2)
        else:
            buts_a = round(base_a * fa["repos_bonus"] * fh["repos_defense"], 2)

        h_plus25 = buts_h >= 2.5
        a_plus25 = buts_a >= 2.5
        buts_combines = round(buts_h + buts_a, 1)
        offensif = buts_combines >= 6.2

    tirs_combines = round((fh.get("tp") or 0) + (fa.get("tp") or 0), 1)
    volume_tirs = tirs_combines >= 62.0

    sv_vals = [
        f["sv"] for f in (fh["fiches"] + fa["fiches"])
        if f.get("sv") is not None and f.get("chance", 0) >= 30
    ]
    fragile_gk = (sum(sv_vals) / len(sv_vals) < 89.8) if sv_vals else False

    # Signaux propres à chaque équipe : ils restent affichés près de son nom.
    def signaux_equipe(equipe, buts, ref_gardien):
        signaux = []
        if equipe.get("absences_confirmees"):
            signaux.append({
                "emoji": "🚑",
                "texte": "Absence(s) confirmée(s) : " + ", ".join(equipe["absences_confirmees"]),
                "niveau": 3
            })
        if equipe.get("gk_absent"):
            signaux.append({"emoji": "🧤", "texte": "Gardien majeur incertain ou absent", "niveau": 3})
        if equipe.get("repos", 0) == 0:
            signaux.append({"emoji": "🥵", "texte": "Back-to-back : match joué la veille", "niveau": 2})
        elif equipe.get("repos", 0) == 2:
            signaux.append({"emoji": "🛌", "texte": "Un jour de récupération supplémentaire", "niveau": 1})
        if buts is not None and buts >= 3.2:
            signaux.append({"emoji": "🎯", "texte": f"Environ {buts:.1f} buts attendus", "niveau": 3})
        elif buts is not None and buts >= 2.5:
            signaux.append({"emoji": "🥅", "texte": f"Environ {buts:.1f} buts attendus", "niveau": 2})
        if (equipe.get("tp") or 0) >= 32:
            signaux.append({"emoji": "💥", "texte": "Gros volume de tirs", "niveau": 2})
        if equipe.get("saison") and equipe.get("cinq"):
            if equipe["cinq"]["bp"] >= equipe["saison"]["bp"] + 0.6:
                signaux.append({"emoji": "🔥", "texte": "Attaque en forte progression", "niveau": 2})
            if equipe["cinq"]["bc"] <= equipe["saison"]["bc"] - 0.5:
                signaux.append({"emoji": "🛡️", "texte": "Défense en progrès", "niveau": 2})
        if ref_gardien:
            signaux.append({"emoji": "🧤", "texte": "Gardien non confirmé : référence statistique utilisée", "niveau": 1})
        return signaux

    signaux_h = signaux_equipe(fh, buts_h, locals().get("sv_ref_a", True))
    signaux_a = signaux_equipe(fa, buts_a, locals().get("sv_ref_h", True))
    signaux_globaux = []
    if offensif:
        signaux_globaux.append({"emoji": "🔥", "texte": "Match à fort potentiel offensif", "niveau": 3})
    if volume_tirs:
        signaux_globaux.append({"emoji": "⚡", "texte": f"Volume de tirs élevé ({tirs_combines:.0f} par match)", "niveau": 2})
    if fragile_gk:
        signaux_globaux.append({"emoji": "🚨", "texte": "Au moins un gardien présente des statistiques fragiles", "niveau": 2})
    if fh["gk_absent"] or fa["gk_absent"]:
        signaux_globaux.append({"emoji": "🚨", "texte": "Changement potentiel important devant le filet", "niveau": 3})
    if fh["repos"] == 0 and fa["repos"] > 0:
        signaux_globaux.append({"emoji": "🥵", "texte": f"Fatigue possible pour {h} : match joué la veille", "niveau": 2})
    elif fa["repos"] == 0 and fh["repos"] > 0:
        signaux_globaux.append({"emoji": "🥵", "texte": f"Fatigue possible pour {a} : match joué la veille", "niveau": 2})
    elif fh["repos"] == 0 and fa["repos"] == 0:
        signaux_globaux.append({"emoji": "🔁", "texte": "Les deux équipes jouent en back-to-back", "niveau": 1})
    elif abs(fh["repos"] - fa["repos"]) >= 1:
        plus_repose = h if fh["repos"] > fa["repos"] else a
        signaux_globaux.append({"emoji": "🛌", "texte": f"Repos relatif en faveur de {plus_repose}", "niveau": 1})

    matchs.append({
        "quand": heure.strftime("%d/%m %H:%M"),
        "phase_prono": "FINAL" if fh.get("officielle") and fa.get("officielle") else ("PARTIEL" if fh.get("officielle") or fa.get("officielle") else "PROVISOIRE"),
        "heure_calcul": datetime.now(ZoneInfo("Europe/Paris")).strftime("%H:%M"),
        "signaux_h": signaux_h,
        "signaux_a": signaux_a,
        "signaux_globaux": signaux_globaux,
        "score_signal": sum(x["niveau"] for x in signaux_globaux) + sum(x["niveau"] for x in signaux_h + signaux_a),
        "sv_ref_h": locals().get("sv_ref_a", True),
        "sv_ref_a": locals().get("sv_ref_h", True),
        "h": fh,
        "a": fa,
        "duels": duels,
        "infos": infos_match,
        "offensif": offensif,
        "buts_combines": buts_combines,
        "buts_h": buts_h,
        "buts_a": buts_a,
        "h_plus25": h_plus25,
        "a_plus25": a_plus25,
        "volume_tirs": volume_tirs,
        "tirs_combines": tirs_combines,
        "fragile_gk": fragile_gk,
        "gk_absent": fh["gk_absent"] or fa["gk_absent"],
        "indice_confiance": round(
            35 * min(1, min((fh.get("saison") or {}).get("n", 0), (fa.get("saison") or {}).get("n", 0)) / 20)
            + 15 * (sum(1 for equipe in (fh, fa) if any(f.get("sv") is not None for f in equipe.get("fiches", []))) / 2)
            + 10 * (sum(1 for equipe in (fh, fa) if any(f.get("sur") for f in equipe.get("fiches", []))) / 2)
            + 20 * (sum(1 for equipe in (fh, fa) if equipe.get("special")) / 2)
            + 20 * min(1, sum(1 for info in infos_match if info.get("statut") in ("CONFIRMÉ", "PROBABLE")) / 4)
        )
    })

print(f"Diagnostic raisons gardiens trouvées : {raisons_trouvees}")


def proba(x, y):
    P = lambda l: [
        math.exp(-l) * l ** i / math.factorial(i)
        for i in range(16)
    ]
    p, q = P(x), P(y)
    v = sum(a * b for i, a in enumerate(p) for j, b in enumerate(q) if i > j)
    n = sum(a * b for a, b in zip(p, q))
    d = sum(a * b for i, a in enumerate(p) for j, b in enumerate(q) if i < j)
    return (v + n / 2) / (v + n + d)


hist, res = {}, []
erreurs_buts = []
for g in joues:
    h, a = g["homeTeam"]["abbrev"], g["awayTeam"]["abbrev"]
    if len(hist.get(h, [])) >= 10 and len(hist.get(a, [])) >= 10:
        m = lambda t, k: (
            0.75 * sum(r[k] for r in hist[t]) / len(hist[t])
            + 0.25 * sum(r[k] for r in hist[t][-5:]) / 5
        )
        p = proba(
            (m(h, 0) + m(a, 1)) / 2 * 1.05,
            (m(a, 0) + m(h, 1)) / 2 * 0.95
        )
        gagne = g["homeTeam"].get("score", 0) > g["awayTeam"].get("score", 0)
        res.append((max(p, 1 - p), (p >= 0.5) == gagne))
        pred_h = (m(h, 0) + m(a, 1)) / 2 * 1.05
        pred_a = (m(a, 0) + m(h, 1)) / 2 * 0.95
        erreurs_buts.append((
            pred_h, pred_a,
            float(g["homeTeam"].get("score", 0)),
            float(g["awayTeam"].get("score", 0))
        ))

    for t in (h, a):
        _, bp, bc, _ = side(g, t)
        hist.setdefault(t, []).append((bp, bc))

forts = [ok for p, ok in res if p >= 0.6]
pc = lambda v: (
    f"{round(100 * sum(v) / len(v))} % ({len(v)} matchs)"
    if v else "pas assez de matchs"
)
mae_buts = (
    sum(abs(ph - rh) + abs(pa - ra) for ph, pa, rh, ra in erreurs_buts) / (2 * len(erreurs_buts))
    if erreurs_buts else None
)
test = (
    "Contrôle historique (modèle simplifié sur résultats antérieurs, sans gardiens ni unités spéciales) : "
    f"favori gagnant {pc([ok for _, ok in res])} ; "
    f"favori annoncé à 60 % ou plus : {pc(forts)} ; "
    + (f"erreur moyenne buts : {mae_buts:.2f} but/équipe ({len(erreurs_buts)} matchs)." if mae_buts is not None else "erreur moyenne buts : échantillon insuffisant.")
)




def charger_football_ligue(config):
    """Charge le calendrier et les résultats d’une compétition via le flux public ESPN."""
    slug = config["slug"]
    nom_ligue = config["nom"]
    maintenant = datetime.now(ZoneInfo("Europe/Paris"))
    debut_saison = maintenant.year if maintenant.month >= 7 else maintenant.year - 1
    # ESPN rejette désormais les plages dates=DEBUT-FIN (HTTP 400).
    # L'API accepte une année calendaire seule : on récupère les deux années
    # de la saison puis on fusionne les événements par identifiant.
    annees = (str(debut_saison), str(debut_saison + 1))
    urls = [
        "https://site.api.espn.com/apis/site/v2/sports/soccer/" + slug + "/scoreboard?"
        + urlencode({"dates": annee, "limit": 500})
        for annee in annees
    ]

    def entier(valeur):
        try:
            return int(float(str(valeur).replace(",", ".")))
        except (TypeError, ValueError):
            return None

    try:
        evenements_par_id = {}
        for url in urls:
            req = urllib.request.Request(
                url, headers={"User-Agent": "TripleSports/1.0"}
            )
            with urllib.request.urlopen(req, timeout=30) as reponse:
                payload = json.loads(reponse.read().decode("utf-8"))
            for evenement in payload.get("events", []):
                identifiant = str(evenement.get("id", ""))
                if identifiant:
                    evenements_par_id[identifiant] = evenement
        evenements = list(evenements_par_id.values())
        if not evenements:
            raise ValueError("ESPN n'a retourné aucun match sur les années demandées.")

        matchs_saison = []
        for evenement in evenements:
            competitions = evenement.get("competitions") or []
            if not competitions:
                continue
            competition = competitions[0]
            concurrents = competition.get("competitors") or []
            domicile = next((x for x in concurrents if x.get("homeAway") == "home"), None)
            exterieur = next((x for x in concurrents if x.get("homeAway") == "away"), None)
            if not domicile or not exterieur:
                continue
            date_utc = datetime.fromisoformat(evenement["date"].replace("Z", "+00:00"))
            debut_periode = datetime(debut_saison, 8, 1, tzinfo=ZoneInfo("UTC"))
            fin_periode = datetime(debut_saison + 1, 7, 1, tzinfo=ZoneInfo("UTC"))
            if not (debut_periode <= date_utc < fin_periode):
                continue
            etat = (
                competition.get("status", {}).get("type", {}).get("state")
                or evenement.get("status", {}).get("type", {}).get("state")
                or ""
            ).lower()
            buts_dom = entier(domicile.get("score"))
            buts_ext = entier(exterieur.get("score"))
            termine = etat == "post" and buts_dom is not None and buts_ext is not None
            nom_dom = domicile.get("team", {}).get("displayName") or domicile.get("team", {}).get("name")
            nom_ext = exterieur.get("team", {}).get("displayName") or exterieur.get("team", {}).get("name")
            if not nom_dom or not nom_ext:
                continue
            matchs_saison.append({
                "id": str(evenement.get("id", "")),
                "date_utc": date_utc,
                "date": date_utc.astimezone(ZoneInfo("Europe/Paris")).strftime("%d/%m %H:%M"),
                "home": nom_dom, "away": nom_ext,
                "home_score": buts_dom, "away_score": buts_ext,
                "played": termine, "state": etat
            })

        joues = sorted([m for m in matchs_saison if m["played"]], key=lambda m: m["date_utc"])
        a_venir = sorted([
            m for m in matchs_saison
            if not m["played"]
            and m["date_utc"] >= maintenant - timedelta(hours=3)
            and m["date_utc"] < fin_periode
        ], key=lambda m: m["date_utc"])
        if not joues:
            raise ValueError("Aucun résultat terminé disponible pour calculer les statistiques.")

        stats, historique_equipe = {}, {}

        def ligne_equipe(nom):
            if nom not in stats:
                stats[nom] = {
                    "nom": nom, "joues": 0, "victoires": 0, "nuls": 0, "defaites": 0,
                    "bp": 0, "bc": 0, "points": 0,
                    "dom": {"joues": 0, "bp": 0, "bc": 0},
                    "ext": {"joues": 0, "bp": 0, "bc": 0},
                    "clean": 0, "btts": 0, "plus15": 0, "plus25": 0
                }
            return stats[nom]

        for match in joues:
            hd, ad = match["home_score"], match["away_score"]
            domicile, exterieur = ligne_equipe(match["home"]), ligne_equipe(match["away"])
            for equipe, bp, bc, cote in (
                (domicile, hd, ad, "dom"), (exterieur, ad, hd, "ext")
            ):
                equipe["joues"] += 1
                equipe["bp"] += bp
                equipe["bc"] += bc
                equipe[cote]["joues"] += 1
                equipe[cote]["bp"] += bp
                equipe[cote]["bc"] += bc
                equipe["clean"] += int(bc == 0)
                equipe["btts"] += int(bp > 0 and bc > 0)
                equipe["plus15"] += int(bp + bc >= 2)
                equipe["plus25"] += int(bp + bc >= 3)
            if hd > ad:
                domicile["victoires"] += 1
                exterieur["defaites"] += 1
                domicile["points"] += 3
            elif hd < ad:
                exterieur["victoires"] += 1
                domicile["defaites"] += 1
                exterieur["points"] += 3
            else:
                domicile["nuls"] += 1
                exterieur["nuls"] += 1
                domicile["points"] += 1
                exterieur["points"] += 1
            historique_equipe.setdefault(match["home"], []).append({
                "date": match["date"], "adversaire": match["away"],
                "score": f"{hd}-{ad}",
                "resultat": "V" if hd > ad else ("N" if hd == ad else "D")
            })
            historique_equipe.setdefault(match["away"], []).append({
                "date": match["date"], "adversaire": match["home"],
                "score": f"{ad}-{hd}",
                "resultat": "V" if ad > hd else ("N" if ad == hd else "D")
            })

        moyenne_dom = sum(m["home_score"] for m in joues) / len(joues)
        moyenne_ext = sum(m["away_score"] for m in joues) / len(joues)
        classement = []
        for nom, equipe in stats.items():
            hist = historique_equipe.get(nom, [])
            forme = hist[-5:]
            equipe["forme"] = "".join(x["resultat"] for x in forme)
            equipe["diff"] = equipe["bp"] - equipe["bc"]
            equipe["dom"]["moy_bp"] = round(equipe["dom"]["bp"] / equipe["dom"]["joues"], 2) if equipe["dom"]["joues"] else None
            equipe["dom"]["moy_bc"] = round(equipe["dom"]["bc"] / equipe["dom"]["joues"], 2) if equipe["dom"]["joues"] else None
            equipe["ext"]["moy_bp"] = round(equipe["ext"]["bp"] / equipe["ext"]["joues"], 2) if equipe["ext"]["joues"] else None
            equipe["ext"]["moy_bc"] = round(equipe["ext"]["bc"] / equipe["ext"]["joues"], 2) if equipe["ext"]["joues"] else None
            classement.append(equipe)
        classement.sort(key=lambda x: (x["points"], x["diff"], x["bp"]), reverse=True)
        for position, equipe in enumerate(classement, 1):
            equipe["position"] = position

        def proba_buts(moyenne):
            return [math.exp(-moyenne) * moyenne ** n / math.factorial(n) for n in range(10)]

        def resume_equipe(nom):
            e = stats.get(nom, {})
            hist = historique_equipe.get(nom, [])[-5:]
            return {
                "nom": nom, "position": e.get("position"), "joues": e.get("joues", 0),
                "points": e.get("points", 0), "bp": e.get("bp", 0), "bc": e.get("bc", 0),
                "forme": e.get("forme", ""),
                "dom": e.get("dom", {}), "ext": e.get("ext", {}),
                "clean": e.get("clean", 0), "btts": e.get("btts", 0),
                "derniers": list(reversed(hist))
            }

        matchs_affiches = []
        for match in a_venir:
            h, a = stats.get(match["home"], {}), stats.get(match["away"], {})
            hdom, aext = h.get("dom", {}), a.get("ext", {})
            attaque_h = (hdom.get("bp", 0) + moyenne_dom * 3) / (hdom.get("joues", 0) + 3)
            defense_a = (aext.get("bc", 0) + moyenne_dom * 3) / (aext.get("joues", 0) + 3)
            attaque_a = (aext.get("bp", 0) + moyenne_ext * 3) / (aext.get("joues", 0) + 3)
            defense_h = (hdom.get("bc", 0) + moyenne_ext * 3) / (hdom.get("joues", 0) + 3)
            lambda_h = max(0.15, min(4.0, (attaque_h + defense_a) / 2))
            lambda_a = max(0.15, min(4.0, (attaque_a + defense_h) / 2))
            ph, pa = proba_buts(lambda_h), proba_buts(lambda_a)
            p_dom = p_nul = p_ext = p15 = p25 = pbtts = 0.0
            for i, pi in enumerate(ph):
                for j, pj in enumerate(pa):
                    poids = pi * pj
                    if i > j:
                        p_dom += poids
                    elif i == j:
                        p_nul += poids
                    else:
                        p_ext += poids
                    if i + j >= 2:
                        p15 += poids
                    if i + j >= 3:
                        p25 += poids
                    if i > 0 and j > 0:
                        pbtts += poids
            duels = [
                x for x in joues
                if {x["home"], x["away"]} == {match["home"], match["away"]}
            ][-5:]
            matchs_affiches.append({
                "id": match["id"], "date": match["date"],
                "home": match["home"], "away": match["away"],
                "home_stats": resume_equipe(match["home"]),
                "away_stats": resume_equipe(match["away"]),
                "buts_h": round(lambda_h, 2), "buts_a": round(lambda_a, 2),
                "p_home": round(p_dom * 100, 1), "p_nul": round(p_nul * 100, 1),
                "p_away": round(p_ext * 100, 1), "p15": round(p15 * 100, 1),
                "p25": round(p25 * 100, 1), "btts": round(pbtts * 100, 1),
                "h2h": [
                    {"date": x["date"], "score": f'{x["home_score"]}-{x["away_score"]}',
                     "home": x["home"], "away": x["away"]}
                    for x in duels
                ]
            })

        print(
            f"{nom_ligue} ESPN : {len(matchs_saison)} événements, "
            f"{len(joues)} résultats terminés, {len(matchs_affiches)} matchs à venir"
        )
        return {
            "ok": True, "saison": f"{debut_saison}/{str(debut_saison + 1)[-2:]}",
            "maj": maintenant.strftime("%d/%m/%Y à %H:%M"),
            "matches": matchs_affiches,
            "classement": [{
                "position": x["position"], "nom": x["nom"], "joues": x["joues"],
                "victoires": x["victoires"], "nuls": x["nuls"], "defaites": x["defaites"],
                "bp": x["bp"], "bc": x["bc"], "diff": x["diff"],
                "points": x["points"], "forme": x["forme"]
            } for x in classement],
            "nom_ligue": nom_ligue,
            "source": "ESPN — calendrier et résultats publics",
            "source_url": "https://www.espn.com/soccer/league/_/name/" + slug,
            "officiel_url": config["officiel_url"],
            "xg_note": "Le flux public utilisé ne fournit pas de xG vérifiables."
        }
    except Exception as erreur:
        print("Données Ligue 1 indisponibles :", erreur)
        return {
            "ok": False, "erreur": str(erreur),
            "nom_ligue": nom_ligue,
            "officiel_url": config["officiel_url"]
        }


CONFIGS_FOOTBALL = {
    "ligue1": {"slug": "fra.1", "nom": "Ligue 1", "officiel_url": "https://ligue1.com/"},
    "ligue2": {"slug": "fra.2", "nom": "Ligue 2", "officiel_url": "https://ligue2.fr/"},
    "premier": {"slug": "eng.1", "nom": "Premier League", "officiel_url": "https://www.premierleague.com/"},
    "liga": {"slug": "esp.1", "nom": "Liga espagnole", "officiel_url": "https://www.laliga.com/"},
    "seriea": {"slug": "ita.1", "nom": "Serie A", "officiel_url": "https://www.legaseriea.it/"},
    "bundesliga": {"slug": "ger.1", "nom": "Bundesliga", "officiel_url": "https://www.bundesliga.com/"},
    "champions": {"slug": "uefa.champions", "nom": "Ligue des champions", "officiel_url": "https://www.uefa.com/uefachampionsleague/"}
}
FOOTBALL = {cle: charger_football_ligue(config) for cle, config in CONFIGS_FOOTBALL.items()}


PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Triplé — NHL, Football, Tennis</title>
<style>
:root{
  color-scheme:light dark;
  --bg:#f4f6f9;--card:#ffffff;--ink:#141820;--muted:#5a6475;--border:#d8dee8;
  --accent:#c8283c;--ok:#1a9a5c;--warn:#d99a1e;--bad:#d9304f;
}
@media (prefers-color-scheme:dark){
  :root{--bg:#0e1218;--card:#161c26;--ink:#eef1f6;--muted:#98a4b8;--border:#273142;}
}
*{box-sizing:border-box}
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink);margin:0;padding:16px}
.wrap{max-width:1180px;margin:auto}
header{background:var(--card);border:1px solid var(--border);border-top:5px solid var(--accent);border-radius:12px;padding:16px 20px;margin-bottom:14px}
header h1{margin:0 0 6px;font-size:26px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.meta{color:var(--muted);font-size:13px;margin:4px 0}
.legende{display:flex;gap:10px;flex-wrap:wrap;margin-top:8px;font-size:12px;color:var(--muted)}
.bar{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:12px}
.sports-nav{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 4px}.sports-nav button{border:1px solid var(--border);border-radius:8px;padding:9px 14px;background:var(--card);color:var(--ink);font-weight:700;cursor:pointer}.sports-nav button[aria-pressed="true"]{border-color:var(--accent);background:color-mix(in srgb,var(--card) 88%,var(--accent) 12%)}
select,input{font-size:15px;padding:10px 12px;border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--ink)}
select{flex:1;min-width:260px}
.grid2{display:grid;grid-template-columns:1fr;gap:14px;margin-top:14px}
.dashboard-grid{display:grid;grid-template-columns:1fr;gap:12px;align-items:start;margin:14px 0}
.dashboard-grid .signal-global,.dashboard-grid .classement{margin:0;height:100%}
.dashboard-grid .signal-global{border-width:1px}
.dashboard-grid .classement{padding:14px}
.signal-equipe{border:1px solid var(--border);border-radius:10px;padding:12px;margin:10px 0 16px;background:color-mix(in srgb,var(--card) 92%,var(--accent) 8%)}
.signal-global{border:2px solid var(--accent);border-radius:12px;padding:14px 16px;margin:18px 0 26px;background:color-mix(in srgb,var(--card) 94%,var(--accent) 6%)}
.signal-ligne{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.signal-sous-titre{font-size:14px;font-weight:700;margin:14px 0 5px}
.repos-nombre{font-size:24px;font-weight:800;display:block;margin:4px 0}
.repos-avantage{border-color:var(--ok);background:color-mix(in srgb,var(--card) 90%,var(--ok) 10%)}
.signal-puce{display:inline-flex;gap:5px;align-items:center;border:1px solid var(--border);border-radius:999px;padding:5px 9px;font-size:13px;background:var(--card)}
.classement{margin:14px 0 18px}
.classement h3{margin:0 0 8px;font-size:16px}
.classement button{display:block;width:100%;text-align:left;margin:6px 0;padding:9px 11px;border:1px solid var(--border);border-radius:8px;background:var(--card);color:var(--ink);cursor:pointer}
.classement button:hover{border-color:var(--accent)}
.team-logo{width:34px;height:34px;object-fit:contain;vertical-align:middle;flex-shrink:0}
.team-ident{display:inline-flex;align-items:center;gap:8px;font-weight:700}
.match-ident{display:flex;align-items:center;justify-content:center;gap:12px;flex-wrap:wrap;padding:12px;background:var(--card);border:1px solid var(--border);border-radius:10px;margin-bottom:12px}
.match-ident .team-ident{font-size:17px}
.info-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:8px}
.info-tile{border:1px solid var(--border);border-left:4px solid var(--accent);border-radius:8px;padding:10px;background:var(--card);font-size:14px}
.info-tile small{display:block;color:var(--muted);margin-top:6px}
@media (min-width:760px){.dashboard-grid{grid-template-columns:minmax(0,1.15fr) minmax(280px,.85fr)}}
@media (min-width:860px){.grid2{grid-template-columns:1fr 1fr}}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:14px 16px;margin-bottom:12px}
.card h2,.card h3{margin:0 0 10px;font-size:17px}
.rep{border:1px solid var(--border);border-left:4px solid var(--border);border-radius:8px;padding:10px;margin:8px 0;background:color-mix(in srgb,var(--card) 94%,var(--ink) 6%)}
.oui{border-left-color:var(--ok)}
.vieux{border-style:dashed;border-left-color:var(--warn)}
.al{color:var(--bad);font-weight:700}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:700;margin-right:6px}
.b-ok{background:#1a9a5c22;color:#1a9a5c}
.b-prob{background:#d99a1e22;color:#b87d0e}
.b-cont{background:#d9304f22;color:#d9304f}
.b-info{background:#4a7fd122;color:#4a7fd1}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{border-bottom:1px solid var(--border);padding:7px 6px;text-align:left}
th{color:var(--muted);font-weight:600}
.player{display:flex;gap:10px;align-items:center}
.avatar{width:44px;height:44px;border-radius:50%;object-fit:cover;background:var(--border);flex-shrink:0}
.g{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;font-size:13px}
.discret{opacity:.92;font-size:14px}
.discret summary{cursor:pointer;font-weight:600;color:var(--muted);padding:4px 0}
.links a{color:var(--accent);text-decoration:none;font-size:13px;margin-right:10px}
.links a:hover{text-decoration:underline}
.cotes{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
footer{color:var(--muted);font-size:12px;margin-top:20px;line-height:1.5}
@media (min-width:1200px){body{padding:28px}.wrap{max-width:1500px}.card{padding:18px 20px}.rep{padding:12px}.player{gap:14px}.avatar{width:54px;height:54px}table{font-size:15px}.grid2{gap:18px}}
</style></head><body><div class="wrap">
<header>
  <h1>Triplé Sports <span id="flags"></span></h1>
  <p class="meta">Mis à jour le __MAJ__ (heure de Paris)</p>
  <p class="meta" id="nhlTest"><b>__TEST__</b></p>
  <div class="legende" id="nhlLegend">
    <span>🔥 Buts attendus ≥ 6,2</span>
    <span>🎯 Équipe estimée à ≥ 2,5 buts</span>
    <span>⚡ Gros volume de tirs (≥ 62/m)</span>
    <span>🚨 Gardiens fragiles (&lt; 89,8 %)</span>
    <span>🧤 Meilleur gardien incertain/absent</span>
  </div>
  <div class="bar">
    <select id="sportSelect" aria-label="Choisir un sport">
      <option value="nhl">🏒 Hockey — NHL</option><option value="football">⚽ Football</option><option value="tennis">🎾 Tennis</option>
    </select>
    <select id="leagueSelect" aria-label="Choisir un championnat" style="display:none">
      <option value="ligue1">France — Ligue 1</option>
      <option value="ligue2">France — Ligue 2</option>
      <option value="premier">Angleterre — Premier League</option>
      <option value="liga">Espagne — Liga</option>
      <option value="seriea">Italie — Serie A</option>
      <option value="bundesliga">Allemagne — Bundesliga</option>
      <option value="champions">Europe — Ligue des champions</option>
    </select>
    <select id="m" aria-label="Choisir un match"></select>
  </div>
    <p class="meta">Choisis un sport, puis un championnat et un match selon le module.</p>
</header>
<div id="d"></div>
<div id="footballPanel" style="display:none"></div>
<div id="tennisPanel" style="display:none" class="card"><h2>🎾 Tennis</h2><p>Le choix Tennis est ajouté. Le module de compétitions et de statistiques sera construit ensuite avec les circuits ATP et WTA et des sources gratuites vérifiables.</p></div>
<footer id="nhlFooter">
  Estimations indicatives, jamais des certitudes. Les liens officiels des 32 équipes sont disponibles. Réseaux officiels NHL : <a href="https://x.com/LNH_FR" target="_blank" rel="noopener">X / LNH</a> · <a href="https://www.instagram.com/nhl/" target="_blank" rel="noopener">Instagram NHL</a> · <a href="https://www.youtube.com/@NHL" target="_blank" rel="noopener">YouTube NHL</a> · Sources complémentaires : <a href="https://www.cbssports.com/nhl/injuries/daily/" target="_blank" rel="noopener">CBS Sports (absences à recouper)</a> · <a href="https://www.dailyfaceoff.com/starting-goalies" target="_blank" rel="noopener">Daily Faceoff (gardiens probables)</a> · <a href="https://www.sportsnet.ca/hockey/nhl/" target="_blank" rel="noopener">Sportsnet</a>. Les publications sociales ne sont intégrées que lorsqu’elles sont réellement récupérées dans les fichiers de sources. Une absence sans motif publié reste indiquée « raison non communiquée ». Les buts incluent la prolongation et les tirs au but. Buts attendus : MoneyPuck.com. Paris réservés aux majeurs. Fixe une mise maximale. Joueurs Info Service : 09 74 75 13 13.
  __SOURCES__
</footer>
</div>
<script>
const M=__DATA__;const FOOTBALLS=__FOOTBALL__;const $=i=>document.getElementById(i);let FOOT=null;
const s=(x,k)=>x?String(x[k]).replace('.',','):'-';
const bilan=x=>x?x.v+' V sur '+x.n:'-';
const badge=st=>{
  const c=st==='CONFIRMÉ'?'b-ok':st==='PROBABLE'?'b-prob':st==='CONTRADICTOIRE'?'b-cont':'b-info';
  return `<span class="badge ${c}">${st}</span>`;
};
const avatar=(url,nom)=>url?`<img class="avatar" src="${url}" alt="${nom}" loading="lazy" onerror="this.style.display='none'">`:'';
const logo=t=>t?.nom?`<img class="team-logo" src="https://assets.nhle.com/logos/nhl/svg/${t.nom}_light.svg" alt="" loading="lazy" onerror="this.style.display='none'">`:'';
const ident=t=>`<span class="team-ident">${logo(t)}<span>${t.nom}</span></span>`;

$('m').innerHTML=M.map((m,i)=>{
  const f=(m.offensif?' 🔥':'')+(m.volume_tirs?' ⚡':'')+(m.fragile_gk?' 🚨':'')+(m.gk_absent?' 🧤':'');
  return `<option value="${i}">${m.quand} : ${m.h.nom} - ${m.a.nom}${f}</option>`;
}).join('');
const classement=[...M.keys()].sort((a,b)=>(M[b].score_signal||0)-(M[a].score_signal||0)).slice(0,5);
const classementHtml=()=>`<section id="classement" class="classement card"><h3>🏆 Classement général</h3><p class="meta">Top 5 des matchs les plus intéressants — indépendant de la sélection.</p>`+classement.map(i=>{
 const m=M[i],g=(m.signaux_globaux||[]).map(x=>x.emoji).join(' ');
 return `<button type="button" data-match="${i}">${m.quand}<br><span>${ident(m.h)} vs ${ident(m.a)}</span> <strong>(${m.score_signal||0} pts)</strong><br><small>${g||'📊 À analyser'} · ${m.h.nom} : ${m.buts_h??'-'} / ${m.a.nom} : ${m.buts_a??'-'} buts</small></button>`;
}).join('')+`</section>`;

function pois(l){const p=[Math.exp(-l)];for(let i=1;i<=20;i++)p[i]=p[i-1]*l/i;return p}

const gk=(t,o)=>`<div class="card"><h3>Gardiens ${t.nom}</h3>${t.alerte?`<p class="al">${t.alerte}</p>`:''}<p class="meta">Adversaire : ${o.nom}, ${s(o,'tp')} tirs cadrés par match</p>${(t===M[$('m').value]?.h?M[$('m').value].sv_ref_a:M[$('m').value]?.sv_ref_h)?'<p class="meta">Référence utilisée pour le calcul : 89,5 % d’arrêts (gardien non confirmé ou statistiques manquantes).</p>':''}
<details class="discret"><summary>Comment lire la présence et les statistiques ?</summary><p class="meta">Présence estimée : part des chances attribuée à chaque gardien selon ses titularisations sur les 10 derniers matchs. Chaque gardien du roster NHL reçoit un poids de base ; une titularisation récente augmente ce poids. Après un match la veille, le poids du gardien qui a joué est réduit.</p><p class="meta">Titulaire sur feuille NHL : la feuille de match consultée indique déjà le gardien. Sinon, le pourcentage reste une estimation, pas une confirmation.</p><p class="meta">Arrêts / match : moyenne sur les derniers matchs disponibles (maximum 10). % saison : pourcentage d’arrêts officiel sur la saison. Les données manquantes sont affichées « - » et ne sont pas inventées.</p></details>`+
t.fiches.map(f=>`<div class="rep ${f.sur?'oui':''}"><div class="player">${avatar(f.photo,f.nom)}<div><b>${f.nom}</b> : ${f.sur?'<span class="badge b-ok">Titulaire sur feuille NHL</span>':`<span class="meta">Présence estimée : ${f.chance} %</span>`}${f.raison?`<br><span class="al">Motif signalé : ${f.raison}</span>`:''}<br><b>${s(f,'moy')} arrêts / match</b> (10 derniers) · ${f.sv??'-'} % saison</div></div><small>${f.matchs.join(' · ')||'Pas joué récemment'}</small></div>`).join('')+`</div>`;

const defOff=t=>{
  const d=t.defenseur_off;
  if(!d)return '';
  return `<div class="rep oui"><small>Défenseur offensif à surveiller</small><div class="player" style="margin-top:4px">${avatar(d.photo,d.nom)}<div><b>${d.nom} : ${d.chance} %</b> (cote juste ${(100/Math.max(1,d.chance)).toFixed(2)})<br>${d.buts} buts sur ${d.n} matchs, ${d.tirs} tirs cadrés/match<br><small>${d.xg===null?'xG indisponibles':`Saison : ${d.reels} buts pour ${d.xg} attendus`}${d.retard?' <span class="al">sous ses buts attendus</span>':''}</small></div></div></div>`;
};

const but=t=>`<div class="card"><h3>Buteurs à surveiller — ${t.nom}</h3>`+
t.buteurs.map(b=>`<div class="rep"><div class="player">${avatar(b.photo,b.nom)}<div><b>${b.nom} : ${b.chance} %</b> (cote juste ${(100/b.chance).toFixed(2)})<br>${b.buts} buts sur ${b.n} matchs, ${b.tirs} tirs cadrés/match<br><small>${b.xg===null?'xG indisponibles':`Saison : ${b.reels} buts pour ${b.xg} attendus`}${b.retard?' <span class="al">sous ses buts attendus</span>':''}</small></div></div></div>`).join('')+defOff(t)+`</div>`;

const adverses=(h,a)=>`<div class="card discret"><details><summary>Espace discret — Joueurs adverses à surveiller (${a.nom} face à ${h.nom} & vice-versa)</summary><div class="grid2">`+
[a,h].map(t=>`<div><p><b>${t.nom}</b></p>`+t.buteurs.slice(0,4).map(b=>`<div class="rep"><div class="player">${avatar(b.photo,b.nom)}<div><b>${b.nom}</b> · ${b.chance} % (${b.tirs} tirs/m)</div></div></div>`).join('')+`</div>`).join('')+`</div></details></div>`;

const signauxEquipe=(t,items,buts)=>`<div class="signal-equipe"><b>🏒 ${ident(t)} — indicateurs de l'équipe</b><div class="signal-ligne">${(items||[]).map(x=>`<span class="signal-puce" title="${x.texte}">${x.emoji} ${x.texte}</span>`).join('')||'<span class="meta">Aucun signal particulier détecté.</span>'}${buts!==null&&buts!==undefined?`<span class="signal-puce"><strong>🥅 ${Number(buts).toFixed(1).replace('.',',')} buts estimés</strong></span>`:''}</div></div>`;
const compo=t=>`<div class="card"><h3>${t.officielle?'Effectif de match NHL détecté':'Base provisoire'} ${ident(t)}</h3><p class="meta">${t.officielle?'Effectif complet présent dans le boxscore NHL':'Dernier effectif de match connu : ce n’est pas une composition probable confirmée.'}${t.compo_heure?' · Vérifiée à '+t.compo_heure:''}</p><div class="g">${t.compo.forwards.map(n=>`<span>${n}</span>`).join('')}</div><p><b>Défense</b></p><div class="g">${t.compo.defense.map(n=>`<span>${n}</span>`).join('')}</div><div class="links" style="margin-top:8px"><a href="${t.social.x||'#'}" target="_blank" rel="noopener">X officiel ${t.nom}</a><a href="${t.social.web||'#'}" target="_blank" rel="noopener">Site officiel ${t.nom}</a></div></div>`;

const infos=d=>{
 const importance=x=>{
  const t=(String(x.texte||'')+' '+String(x.texte_en||'')).toLowerCase();
  if(/starting goalie|starting goaltender|will start|goalie confirmed|goaltender confirmed|gardien titulaire/.test(t))return 5;
  if(/ruled out|will not play|will miss|injured reserve|suspended|commotion|placed on injured reserve|long.term injured reserve/.test(t))return 5;
  if(/injury|injured|bless|day.to.day|questionable|game.time decision|absence|return to lineup|available/.test(t))return 4;
  if(/lineup|line combinations|morning skate|practice|roster/.test(t))return 3;
  return 1;
 };
 const fiables=d.filter(x=>['CONFIRMÉ','PROBABLE'].includes(x.statut));
 const a_verifier=d.filter(x=>!['CONFIRMÉ','PROBABLE'].includes(x.statut));
 const tri=(a,b)=>importance(b)-importance(a)||(['CONFIRMÉ','PROBABLE'].indexOf(a.statut)-['CONFIRMÉ','PROBABLE'].indexOf(b.statut));
 const tuile=x=>`<div class="info-tile">${badge(x.statut)}<b>${x.texte}</b><small>${x.date} · <a href="${x.url}" target="_blank" rel="noopener">${x.source}</a></small></div>`;
 return `<div class="card"><h3>Informations et recoupement — NHL / Sources</h3><p class="meta">Priorité aux gardiens, absences et suspensions, puis aux compositions. Seules les informations confirmées ou probables sont affichées directement.</p>`+
 (fiables.length?`<div class="info-grid">${fiables.sort(tri).map(tuile).join('')}</div>`:'<div class="info-tile">Aucune information confirmée ou probable suffisamment claire pour ce match.</div>')+
 (a_verifier.length?`<details class="discret" style="margin-top:10px"><summary>Autres signaux à vérifier (${a_verifier.length})</summary><p class="meta">Informations inconnues, contradictoires ou secondaires : elles ne sont pas confirmées et ne doivent pas être prises comme des faits.</p><div class="info-grid">${a_verifier.sort((a,b)=>importance(b)-importance(a)).map(tuile).join('')}</div></details>`:'')+`</div>`;
};

const face=d=>`<div class="card"><h3>Face-à-face</h3>`+(d.map(x=>`<div class="rep ${x.ancien?'vieux':''}"><small>${x.date}${x.ancien?' · SAISON PASSÉE':''}</small><br><b>${x.score}</b><br><small>${x.buteurs}</small></div>`).join('')||'<p>Aucune rencontre trouvée</p>')+`</div>`;

function voir(){
const m=M[$('m').value];if(!m){$('d').textContent='Aucun match dans les 7 prochains jours.';return}
const h=m.h,a=m.a,e=h.repos-a.repos;
const reposTexte=t=>{
 const j=t.repos??0, facteur=t.repos_bonus??1, pct=Math.round((facteur-1)*100);
 if(j===0)return 'back-to-back : fatigue légère prise en compte';
 if(j===2)return '2 jours de repos : petit avantage estimé';
 if(j>=3)return t.repos_echantillon>=4?'3+ jours : ajustement selon '+t.repos_echantillon+' matchs NHL de l’équipe':'3+ jours : neutre, historique équipe insuffisant';
 if(pct<0)return `${pct}% (fatigue)`;
 return 'neutre';
};
$('flags').innerHTML=[
  m.offensif?`<span class="badge b-prob">🔥 Buts ~${m.buts_combines??'-'}</span>`:'',
  m.h_plus25?`<span class="badge b-ok">🎯 ${h.nom} ~${m.buts_h} buts</span>`:'',
  m.a_plus25?`<span class="badge b-ok">🎯 ${a.nom} ~${m.buts_a} buts</span>`:'',
  m.volume_tirs?`<span class="badge b-info">⚡ Tirs ~${m.tirs_combines??'-'}</span>`:'',
  m.fragile_gk?'<span class="badge b-cont">🚨 Gardiens fragiles</span>':'',
  m.gk_absent?'<span class="badge b-cont">🧤 Meilleur gardien incertain/absent</span>':''
].join('');
const l=(t,x,y)=>`<tr><th>${t}</th><td>${x}</td><td>${y}</td></tr>`;
const globaux=(m.signaux_globaux||[]);
const globalHtml='<section class="signal-global"><h3>🌐 Signaux du match et des équipes</h3><div class="signal-sous-titre">⚡ Signaux globaux</div><div class="signal-ligne">'+(globaux.map(x=>'<span class="signal-puce">'+x.emoji+' '+x.texte+'</span>').join("")||'<span class="meta">Pas d’alerte globale particulière.</span>')+'</div><div class="signal-sous-titre">🏒 Indicateurs par équipe</div>'+signauxEquipe(h,m.signaux_h,m.buts_h)+signauxEquipe(a,m.signaux_a,m.buts_a)+'</section>';
$('d').innerHTML=`
<div class="dashboard-grid">${globalHtml}${classementHtml()}</div>
<div class="match-ident"><span>${ident(h)}</span><b>VS</b><span>${ident(a)}</span><small>${m.quand}</small></div>
<div class="card"><h3>${m.phase_prono==='FINAL'?'📋 Pronostic actualisé — effectifs de match détectés':'⏳ Pronostic provisoire — en attente des effectifs de match'}</h3><p class="meta">${m.phase_prono==='FINAL'?'Les effectifs complets apparaissent dans le boxscore NHL. Détection fondée sur l’état PRE/LIVE/CRIT et le nombre de joueurs présents ; ce n’est pas un champ séparé explicitement nommé « composition officielle ».':'Les effectifs de match complets ne sont pas encore détectés pour les deux équipes. Le calcul sera actualisé automatiquement à la prochaine mise à jour.'} Calcul effectué à ${m.heure_calcul} (heure de Paris).${m.phase_prono==='PARTIEL'?' Une seule équipe a publié son effectif officiel pour le moment.':''}</p></div>
<div class="card"><h3>Indice de fiabilité des données : ${m.indice_confiance??0}/100</h3><p class="meta">Indice de couverture des données disponibles, pas une probabilité que le pronostic soit juste. Il tient compte de l’historique, des statistiques gardiens, des unités spéciales et des informations recoupées.</p></div>
<div class="card"><h3>🛌 Récupération et rythme</h3><div class="info-grid">
<div class="info-tile ${h.repos>a.repos?"repos-avantage":""}"><b>${ident(h)}</b><span class="repos-nombre">${h.repos} jour(s)</span><br><b>de repos</b><br><strong>${reposTexte(h)}</strong><small>Attaque ×${String(h.repos_bonus??1).replace('.',',')} · Défense ×${String(h.repos_defense??1).replace('.',',')}</small></div>
<div class="info-tile ${a.repos>h.repos?"repos-avantage":""}"><b>${ident(a)}</b><span class="repos-nombre">${a.repos} jour(s)</span><br><b>de repos</b><br><strong>${reposTexte(a)}</strong><small>Attaque ×${String(a.repos_bonus??1).replace('.',',')} · Défense ×${String(a.repos_defense??1).replace('.',',')}</small></div>
</div><p class="meta"><strong>${h.repos===a.repos?"Repos identique pour les deux équipes.":`Avantage récupération : ${h.repos>a.repos?h.nom:a.nom} (+${Math.abs(h.repos-a.repos)} jour(s)).`}</strong></p><p class="meta">Les données NHL globales ne montrent pas d’avantage net après 3 jours ou plus. Le modèle reste neutre par défaut ; il ajuste chaque équipe seulement si au moins 4 matchs comparables de son historique officiel sont disponibles (effet plafonné à ±1,5 %).</p>
<table>${l('',h.nom+' (dom.)',a.nom+' (ext.)')}
${l('Facteur lieu (auto)',`×${String(h.coeff).replace('.',',')} <small class="meta">(${h.coeff_mode})</small>`,`×${String(a.coeff).replace('.',',')} <small class="meta">(${a.coeff_mode})</small>`)}
${l('Buts marqués, 5 derniers',s(h.cinq,'bp'),s(a.cinq,'bp'))}
${l('Buts encaissés, 5 derniers',s(h.cinq,'bc'),s(a.cinq,'bc'))}
${l('5 derniers',bilan(h.cinq),bilan(a.cinq))}
${l('Buts marqués, saison',s(h.saison,'bp'),s(a.saison,'bp'))}
${l('Buts encaissés, saison',s(h.saison,'bc'),s(a.saison,'bc'))}
${l('Sur ce terrain',bilan(h.lieu),bilan(a.lieu))}
${l('Tirs tentés cadrés, 10 derniers',s(h,'tp'),s(a,'tp'))}
${l('Tirs concédés, 10 derniers',s(h,'tc'),s(a,'tc'))}
${l('Powerplay',h.special?((h.special.pp*100).toFixed(1).replace('.',',')+' %'):'-',a.special?((a.special.pp*100).toFixed(1).replace('.',',')+' %'):'-')}
${l('Infériorité numérique',h.special?((h.special.pk*100).toFixed(1).replace('.',',')+' %'):'-',a.special?((a.special.pk*100).toFixed(1).replace('.',',')+' %'):'-')}</table><p class="meta">Les unités spéciales ajustent prudemment les buts attendus (plafond ±4 %). Référence indicative : 21 % en powerplay et 80 % en infériorité.</p></div>
<div class="grid2">${gk(h,a)}${gk(a,h)}</div>
<div class="grid2">${but(h)}${but(a)}</div>
${adverses(h,a)}
<div class="grid2">${compo(h)}${compo(a)}</div>
${infos(m.infos)}
${face(m.duels)}
<div class="card"><h3>Cotes 1 N 2 (60 minutes)</h3><div class="cotes"><input id="c0" inputmode="decimal" placeholder="${h.nom}"><input id="c1" inputmode="decimal" placeholder="Nul"><input id="c2" inputmode="decimal" placeholder="${a.nom}"></div><div id="r" style="margin-top:10px"></div></div>`;

document.querySelectorAll('#classement button').forEach(b=>b.onclick=()=>{$('m').value=b.dataset.match;voir()});
const calc=()=>{
if(!h.saison||!a.saison)return;
const moy=(t,k)=>.75*t.saison[k]+.25*t.cinq[k];
let x=(moy(h,'bp')+moy(a,'bc'))/2,y=(moy(a,'bp')+moy(h,'bc'))/2;
x*=h.coeff;y*=a.coeff;
if(h.tp&&a.tc)x=.7*x+.3*(h.tp+a.tc)/2*.105;
if(a.tp&&h.tc)y=.7*y+.3*(a.tp+h.tc)/2*.105;
const gar=t=>{let v=0,n=0;t.fiches.forEach(f=>{if(f.sv){v+=f.sv*f.chance;n+=f.chance}});return n?Math.min(1.15,Math.max(.85,1+.5*((100-v/n)/10.5-1))):1};
x*=gar(a);y*=gar(h);
x*=(h.repos_bonus??1)*(a.repos_defense??1);
y*=(a.repos_bonus??1)*(h.repos_defense??1);
const P=pois(x),Q=pois(y),r=[0,0,0];let t=0;
P.forEach((p,i)=>Q.forEach((q,j)=>{r[i>j?0:i===j?1:2]+=p*q;t+=p*q}));
$('r').innerHTML=[h.nom,'Nul',a.nom].map((n,i)=>{const p=r[i]/t,c=Number($('c'+i).value.replace(',','.'));
return `<p style="margin:4px 0"><b>${n} : ${Math.round(p*100)} %</b>, cote juste ${(1/p).toFixed(2)}${c>1&&p*c>1.05?' <span class="badge b-ok">valeur possible</span>':''}</p>`}).join('')};
['c0','c1','c2'].forEach(i=>{$(i).oninput=calc});
calc();
}
function echapper(v){
 return String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function renderFootball(){
 FOOT=FOOTBALLS[$('leagueSelect').value]||null;
 const panel=$('footballPanel');
 if(!FOOT||!FOOT.ok){
  panel.innerHTML='<div class="card"><h2>⚽ Données de cette compétition momentanément indisponibles</h2><p>La source gratuite n’a pas répondu correctement lors de cette mise à jour. Aucun pronostic ne sera inventé. Réessaie après la prochaine actualisation.</p></div>';
  return;
 }
 const matches=FOOT.matches||[], classement=FOOT.classement||[];
 const lignes=classement.map(t=>'<tr><td>'+t.position+'</td><td><b>'+echapper(t.nom)+'</b></td><td>'+t.joues+'</td><td>'+t.victoires+'-'+t.nuls+'-'+t.defaites+'</td><td>'+t.bp+':'+t.bc+'</td><td>'+(t.diff>0?'+':'')+t.diff+'</td><td><b>'+t.points+'</b></td><td>'+echapper(t.forme||'-')+'</td></tr>').join('');
 panel.innerHTML='<div class="card"><h2>⚽ '+echapper(FOOT.nom_ligue||'Football')+' '+echapper(FOOT.saison||'')+'</h2><p class="meta">Données mises à jour : '+echapper(FOOT.maj||'non précisée')+' · Source : '+echapper(FOOT.source||'')+'</p><div class="bar"><select id="footballMatchSelect" aria-label="Choisir parmi tous les matchs à venir de la compétition">'+matches.map((m,i)=>'<option value="'+i+'">'+echapper(m.date)+' — '+echapper(m.home)+' - '+echapper(m.away)+'</option>').join('')+'</select></div>'+(matches.length?'':'<p>Aucun match restant à jouer dans cette compétition.</p>')+'</div>'+
 '<div class="card"><h3>🏆 Classement '+echapper(FOOT.nom_ligue||'')+'</h3><div style="overflow-x:auto"><table><thead><tr><th>#</th><th>Équipe</th><th>J</th><th>V-N-D</th><th>BP:BC</th><th>Diff.</th><th>Pts</th><th>5 derniers</th></tr></thead><tbody>'+lignes+'</tbody></table></div></div><div id="footballMatchDetail"></div>'+
 '<div class="card"><h3>Sources et limites</h3><p class="meta">Résultats, calendrier et classement calculé : ESPN (flux public). Le site officiel est fourni comme référence.</p><p><a href="'+echapper(FOOT.officiel_url)+'" target="_blank" rel="noopener">Site officiel de '+echapper(FOOT.nom_ligue||'la compétition')+'</a> · <a href="'+echapper(FOOT.source_url)+'" target="_blank" rel="noopener">ESPN — '+echapper(FOOT.nom_ligue||'football')+'</a></p><p class="meta">Les xG, blessures, suspensions et compositions ne sont pas fournis par ce flux : ils restent indiqués comme indisponibles plutôt que supposés.</p></div>';
 if(matches.length){
  $('footballMatchSelect').addEventListener('change',e=>renderFootballMatch(Number(e.target.value)));
  renderFootballMatch(0);
 }
}
function renderFootballMatch(index){
 const m=(FOOT.matches||[])[index];
 if(!m){$('footballMatchDetail').innerHTML='';return;}
 const pct=x=>Number(x||0).toFixed(1).replace('.',',')+' %';
 const stats=(t,libelle,cote)=>'<div class="card"><h3>'+echapper(t.nom)+' — '+libelle+'</h3><p><b>Classement :</b> '+(t.position??'-')+' · <b>Points :</b> '+(t.points??'-')+' en '+(t.joues??0)+' matchs</p><p><b>Forme (5 derniers) :</b> '+echapper(t.forme||'-')+'</p><p><b>Buts :</b> '+(t.bp??'-')+' marqués · '+(t.bc??'-')+' encaissés</p><p><b>'+(cote==='dom'?'À domicile':'À l’extérieur')+' :</b> '+(t[cote]?.joues??0)+' matchs · '+(t[cote]?.bp??0)+' buts marqués · '+(t[cote]?.bc??0)+' encaissés</p><p><b>Clean sheets :</b> '+(t.clean??0)+' · <b>Matchs avec les deux équipes qui marquent :</b> '+(t.btts??0)+'</p></div>';
 const h=m.home_stats||{},a=m.away_stats||{};
 const h2h=(m.h2h||[]).length?m.h2h.map(x=>'<div class="rep"><small>'+echapper(x.date)+'</small><br><b>'+echapper(x.home)+' '+echapper(x.score)+' '+echapper(x.away)+'</b></div>').join(''):'<p class="meta">Aucune confrontation trouvée dans l’échantillon récupéré.</p>';
 const pmax=Math.max(m.p_home,m.p_nul,m.p_away);
 const alerte=pmax<48?'Affiche équilibrée selon les résultats disponibles.':m.p25>=62?'Potentiel de buts supérieur à la moyenne du modèle.':'Pas de signal statistique fort détecté.';
 $('footballMatchDetail').innerHTML='<div class="card"><h3>📊 Analyse et pronostic — '+echapper(m.home)+' / '+echapper(m.away)+'</h3><p class="meta">Estimation statistique calculée à partir des résultats de la saison, avec lissage pour limiter les extrêmes. Ce n’est pas une certitude.</p><div class="grid2"><div class="info-tile"><b>⚽ Buts estimés — '+echapper(m.home)+'</b><h2>'+Number(m.buts_h).toFixed(2).replace('.',',')+'</h2></div><div class="info-tile"><b>⚽ Buts estimés — '+echapper(m.away)+'</b><h2>'+Number(m.buts_a).toFixed(2).replace('.',',')+'</h2></div></div><h3>Probabilités 1 / N / 2</h3><div class="grid2"><div class="rep"><b>'+echapper(m.home)+' — '+pct(m.p_home)+'</b></div><div class="rep"><b>Nul — '+pct(m.p_nul)+'</b></div><div class="rep"><b>'+echapper(m.away)+' — '+pct(m.p_away)+'</b></div></div><h3>Marchés statistiques</h3><div class="grid2"><div class="rep">Plus de 1,5 but : <b>'+pct(m.p15)+'</b></div><div class="rep">Plus de 2,5 buts : <b>'+pct(m.p25)+'</b></div><div class="rep">Les deux équipes marquent : <b>'+pct(m.btts)+'</b></div><div class="rep">xG : <b>indisponible</b></div></div><div class="info-tile"><b>⚡ Signal du match</b><p>'+alerte+'</p></div></div>'+
 '<div class="grid2">'+stats(h,'Domicile','dom')+stats(a,'Extérieur','ext')+'</div><div class="card"><h3>🤝 Confrontations directes récentes</h3>'+h2h+'</div><div class="card"><h3>🚑 Blessures, suspensions et compositions</h3><p>Non disponibles de manière fiable dans le flux utilisé. Aucun joueur absent ni aucune composition ne sont affichés sans source vérifiable.</p><p><a href="'+echapper(FOOT.officiel_url)+'" target="_blank" rel="noopener">Consulter les informations officielles Ligue 1</a></p></div>';
}
function changerSport(){
 const sport=$('sportSelect').value;
 const nhl=sport==='nhl', football=sport==='football';
 $('flags').style.display=nhl?'':'none';
 $('nhlLegend').style.display=nhl?'':'none';
 $('nhlTest').style.display=nhl?'':'none';
 $('nhlFooter').style.display=nhl?'':'none';
 $('m').style.display=nhl?'':'none';
 $('d').style.display=nhl?'':'none';
 $('leagueSelect').style.display=football?'':'none';
 $('footballPanel').style.display=football?'':'none';
 $('tennisPanel').style.display=sport==='tennis'?'':'none';
 if(football)renderFootball();
}
$('sportSelect').addEventListener('change',changerSport);
$('leagueSelect').addEventListener('change',renderFootball);
$('m').onchange=voir;
voir();

changerSport();
</script></body></html>"""


os.makedirs("site", exist_ok=True)
maj = datetime.now(ZoneInfo("Europe/Paris")).strftime("%d/%m à %H:%M")
with open("site/index.html", "w", encoding="utf-8") as f:
    f.write(
        PAGE.replace("__MAJ__", maj)
        .replace("__TEST__", test)
        .replace("__DATA__", json.dumps(matchs, ensure_ascii=False))
        .replace("__FOOTBALL__", json.dumps(FOOTBALL, ensure_ascii=False))
        .replace("__SOURCES__", sources_html)
    )