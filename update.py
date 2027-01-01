import csv
import io
import json
import math
import os
import re
import time
import urllib.request
from urllib.parse import quote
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
    url = "https://www.nhl.com/news/nhl-lineup-projections-2026-27-season"
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0 (compatible; TripleNHL/2.0)"}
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
            status_i = next((i for i, x in enumerate(bloc) if x.lower() == "status report"), None)
            if status_i is None:
                continue
            paragraphes = []
            for x in bloc[status_i + 1:]:
                if x.lower() in ("fantasy coverage", "related content", "latest news"):
                    break
                if len(x) > 55:
                    paragraphes.append(x)
            if paragraphes:
                resultats[debut] = paragraphes[:10]
        date_source = next((x for x in lignes if re.fullmatch(
            r"(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}", x
        )), "Date non indiquée")
        return lignes, resultats, date_source
    except Exception as e:
        print("Actualités NHL.com indisponibles :", e)
        return [], {}, "Date non disponible"


def charger_social_local():
    if os.path.exists("social_feeds.json"):
        try:
            with open("social_feeds.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print("social_feeds.json illisible :", e)
    return {}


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
    return "INFO NHL"


def traduire_fr(texte):
    """Traduit une phrase anglaise NHL.com en français (repli propre si échec)."""
    if not texte:
        return texte
    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            "?client=gtx&sl=en&tl=fr&dt=t&q=" + quote(texte)
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
        return "".join(seg[0] for seg in data[0] if seg[0])
    except Exception:
        return texte


def extraire_raison_absence(texte, nom_gardien, equipe_abbrev=None, prenom_complet=None):
    """Extrait la raison d'absence d'un gardien en limitant les homonymes NHL.

    1) Priorité au nom complet ("Prénom Nom") si connu.
    2) Si seul le nom de famille apparaît dans la phrase, exige un indice
       d'équipe ou de poste (goalie/goaltender/netminder/gardien/start/backup).
    """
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
        "crease", "will start", "expected to start", "starter"
    )

    motifs = [
        ("lower-body", "Blessure bas du corps"),
        ("bas du corps", "Blessure bas du corps"),
        ("upper-body", "Blessure haut du corps"),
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

        # Anti-homonyme : si on n'a que le nom de famille, on vérifie le contexte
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
                for x in blocs[debut][:8]:
                    items.append({
                        "statut": classer_info_nhl(x),
                        "texte": traduire_fr(x),
                        "texte_en": x,
                        "source": "NHL.com — rapport de statut",
                        "date": date_source,
                        "url": "https://www.nhl.com/news/nhl-lineup-projections-2026-27-season"
                    })
                break

    for t in abbrevs:
        for entree in social_data.get(t, []):
            txt = entree.get("texte", "")
            if txt.startswith("Référentiel officiel"):
                continue
            items.append({
                "statut": entree.get("statut", classer_info_nhl(txt)),
                "texte": txt,
                "texte_en": txt,
                "source": entree.get("source", f"Compte officiel {t}"),
                "date": entree.get("date", date_source),
                "url": entree.get("url", SOCIAL_TEAMS.get(t, {}).get("x", "#"))
            })

    return items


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


games, stats_g, anciens = {}, {}, {}
ids_equipe = {}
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
    except Exception:
        pass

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
    actuel = equipe(box(g["id"]), t)[0] if proche else {}
    compo = actuel if actuel.get("forwards") else dernier
    hier = passes and (
        date.fromisoformat(g["gameDate"])
        - date.fromisoformat(passes[-1]["gameDate"])
    ).days == 1

    # Texte élargi : infos du match (EN + FR) + ensemble des lignes NHL.com du jour
    texte_match = "\n".join(
        x.get("texte_en", "") + "\n" + x.get("texte", "")
        for x in infos_match
    )
    texte_global_nhl = "\n".join(donnees_nhl[0]) if donnees_nhl[0] else ""

    fiches = []
    for p in compo.get("goalies", []):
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

        raison = extraire_raison_absence(texte_match, nom_g, t, prenom_complet)
        if not raison and texte_global_nhl:
            raison = extraire_raison_absence(texte_global_nhl, nom_g, t, prenom_complet)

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
        for p in compo.get("goalies", [])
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
        raison_meilleur = extraire_raison_absence(texte_match, nom, t, complet)
        if not raison_meilleur and texte_global_nhl:
            raison_meilleur = extraire_raison_absence(texte_global_nhl, nom, t, complet)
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

    return {
        "buteurs": buteurs,
        "alerte": alerte,
        "gk_absent": gk_absent,
        "fiches": fiches,
        "compo": joueurs,
        "officielle": compo is actuel and bool(actuel),
        "tp": moyenne([r[1] for r in recents]),
        "tc": moyenne([r[2] for r in recents]),
        "social": SOCIAL_TEAMS.get(t, {})
    }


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
    repos = (
        date.fromisoformat(g["gameDate"])
        - date.fromisoformat(avant[-1]["gameDate"])
    ).days - 1 if avant else 9

    return {
        "nom": t,
        "repos": repos,
        "saison": stats(passes, t),
        "cinq": stats(passes[-5:], t),
        "lieu": stats([x for x in passes if side(x, t)[0] == home], t),
        **detail(t, g, passes, infos_match)
    }


matchs = []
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

    offensif = False
    if fh["saison"] and fa["saison"]:
        total_buts_attendus = (
            (fh["saison"]["bp"] + fa["saison"]["bc"]) / 2
            + (fa["saison"]["bp"] + fh["saison"]["bc"]) / 2
        )
        offensif = total_buts_attendus >= 6.2

    matchs.append({
        "quand": heure.strftime("%d/%m %H:%M"),
        "h": fh,
        "a": fa,
        "duels": duels,
        "infos": infos_match,
        "offensif": offensif,
        "gk_absent": fh["gk_absent"] or fa["gk_absent"]
    })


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

    for t in (h, a):
        _, bp, bc, _ = side(g, t)
        hist.setdefault(t, []).append((bp, bc))

forts = [ok for p, ok in res if p >= 0.6]
pc = lambda v: (
    f"{round(100 * sum(v) / len(v))} % ({len(v)} matchs)"
    if v else "pas assez de matchs"
)
test = (
    "Test sur les matchs joués (buts seuls, sans gardiens ni tirs) : "
    f"favori gagnant {pc([ok for _, ok in res])} ; "
    f"favori annoncé à 60 % ou plus : {pc(forts)}."
)


PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Triplé NHL</title>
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
.bar{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:12px}
select,input{font-size:15px;padding:10px 12px;border-radius:8px;border:1px solid var(--border);background:var(--card);color:var(--ink)}
select{flex:1;min-width:260px}
.grid2{display:grid;grid-template-columns:1fr;gap:14px;margin-top:14px}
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
</style></head><body><div class="wrap">
<header>
  <h1>Triplé NHL <span id="flags"></span></h1>
  <p class="meta">Mis à jour le __MAJ__ (heure de Paris)</p>
  <p class="meta"><b>__TEST__</b></p>
  <div class="bar"><select id="m"></select></div>
</header>
<div id="d"></div>
<footer>
  Estimations indicatives, jamais des certitudes. Les informations d’effectif croisent le rapport NHL.com et les comptes officiels des 32 équipes lorsqu'ils sont fournis ; PROBABLE ne signifie pas confirmé et CONTRADICTOIRE signale un désaccord entre sources. Les buts incluent prolongation et tirs au but. Expected goals : MoneyPuck.com. Paris réservés aux majeurs. Fixe une mise maximale. Joueurs Info Service : 09 74 75 13 13.
</footer>
</div>
<script>
const M=__DATA__;const $=i=>document.getElementById(i);
const s=(x,k)=>x?String(x[k]).replace('.',','):'-';
const bilan=x=>x?x.v+' V sur '+x.n:'-';
const badge=st=>{
  const c=st==='CONFIRMÉ'?'b-ok':st==='PROBABLE'?'b-prob':st==='CONTRADICTOIRE'?'b-cont':'b-info';
  return `<span class="badge ${c}">${st}</span>`;
};
const avatar=(url,nom)=>url?`<img class="avatar" src="${url}" alt="${nom}" loading="lazy" onerror="this.style.display='none'">`:'';

$('m').innerHTML=M.map((m,i)=>{
  const f=(m.offensif?' 🔥':'')+(m.gk_absent?' 🧤':'');
  return `<option value="${i}">${m.quand} : ${m.h.nom} - ${m.a.nom}${f}</option>`;
}).join('');

function pois(l){const p=[Math.exp(-l)];for(let i=1;i<=20;i++)p[i]=p[i-1]*l/i;return p}

const gk=(t,o)=>`<div class="card"><h3>Gardiens ${t.nom}</h3>${t.alerte?`<p class="al">${t.alerte}</p>`:''}<p class="meta">En face : ${o.nom}, ${s(o,'tp')} tirs cadrés par match</p>`+
t.fiches.map(f=>`<div class="rep ${f.sur?'oui':''}"><div class="player">${avatar(f.photo,f.nom)}<div><b>${f.nom}</b> : ${f.sur?'titulaire annoncé':`<span class="meta">${f.chance} % de chance</span>`}${f.raison?`<br><span class="al">Raison : ${f.raison}</span>`:''}<br><b>${s(f,'moy')} arrêts / match</b> (10 derniers) · ${f.sv??'-'} % saison</div></div><small>${f.matchs.join(' · ')||'Pas joué récemment'}</small></div>`).join('')+`</div>`;

const but=t=>`<div class="card"><h3>Buteurs à tenter ${t.nom}</h3>`+
t.buteurs.map(b=>`<div class="rep"><div class="player">${avatar(b.photo,b.nom)}<div><b>${b.nom} : ${b.chance} %</b> (cote juste ${(100/b.chance).toFixed(2)})<br>${b.buts} buts sur ${b.n} matchs, ${b.tirs} tirs cadrés/match<br><small>${b.xg===null?'xG indisponibles':`Saison : ${b.reels} buts pour ${b.xg} attendus`}${b.retard?' <span class="al">sous ses buts attendus</span>':''}</small></div></div></div>`).join('')+`</div>`;

const adverses=(h,a)=>`<div class="card discret"><details><summary>Espace discret — Joueurs adverses à surveiller (${a.nom} face à ${h.nom} & vice-versa)</summary><div class="grid2">`+
[a,h].map(t=>`<div><p><b>${t.nom}</b></p>`+t.buteurs.slice(0,4).map(b=>`<div class="rep"><div class="player">${avatar(b.photo,b.nom)}<div><b>${b.nom}</b> · ${b.chance} % (${b.tirs} tirs/m)</div></div></div>`).join('')+`</div>`).join('')+`</div></details></div>`;

const compo=t=>`<div class="card"><h3>${t.officielle?'Compo publiée':'Compo probable'} ${t.nom}</h3><p class="meta">${t.officielle?'':'Joueurs du dernier match, '}classés par temps de jeu.</p><div class="g">${t.compo.forwards.map(n=>`<span>${n}</span>`).join('')}</div><p><b>Défense</b></p><div class="g">${t.compo.defense.map(n=>`<span>${n}</span>`).join('')}</div><div class="links" style="margin-top:8px"><a href="${t.social.x||'#'}" target="_blank" rel="noopener">X officiel ${t.nom}</a><a href="${t.social.web||'#'}" target="_blank" rel="noopener">Site officiel ${t.nom}</a></div></div>`;

const infos=d=>`<div class="card"><h3>Infos & recoupement — NHL.com / Réseaux officiels</h3>`+
(d.length?d.map(x=>`<div class="rep">${badge(x.statut)}${x.texte}<br><small>${x.date} · <a href="${x.url}" target="_blank" rel="noopener">${x.source}</a></small></div>`).join(''):'<div class="rep">Aucune information officielle publiée pour cette affiche dans le rapport NHL.com du jour. Le site ne devine pas les absences.</div>')+`</div>`;

const face=d=>`<div class="card"><h3>Face-à-face</h3>`+(d.map(x=>`<div class="rep ${x.ancien?'vieux':''}"><small>${x.date}${x.ancien?' · SAISON PASSÉE':''}</small><br><b>${x.score}</b><br><small>${x.buteurs}</small></div>`).join('')||'<p>Aucune rencontre trouvée</p>')+`</div>`;

function voir(){
const m=M[$('m').value];if(!m){$('d').textContent='Aucun match dans les 7 prochains jours.';return}
const h=m.h,a=m.a,e=h.repos-a.repos;
$('flags').innerHTML=(m.offensif?'<span class="badge b-prob">🔥 Potentiel offensif</span>':'')+(m.gk_absent?'<span class="badge b-cont">🧤 Meilleur gardien incertain/absent</span>':'');
const l=(t,x,y)=>`<tr><th>${t}</th><td>${x}</td><td>${y}</td></tr>`;
$('d').innerHTML=`
<div class="card"><div class="rep ${e?'oui':''}"><b>${e?'Plus reposé : '+(e>0?h:a).nom+' (+'+Math.abs(e)+' j)':'Repos égal'}</b> — ${h.nom} : ${h.repos} j, ${a.nom} : ${a.repos} j</div>
<table>${l('',h.nom+' (dom.)',a.nom+' (ext.)')}
${l('Buts marqués, 5 derniers',s(h.cinq,'bp'),s(a.cinq,'bp'))}
${l('Buts encaissés, 5 derniers',s(h.cinq,'bc'),s(a.cinq,'bc'))}
${l('5 derniers',bilan(h.cinq),bilan(a.cinq))}
${l('Buts marqués, saison',s(h.saison,'bp'),s(a.saison,'bp'))}
${l('Buts encaissés, saison',s(h.saison,'bc'),s(a.saison,'bc'))}
${l('Sur ce terrain',bilan(h.lieu),bilan(a.lieu))}
${l('Tirs tentés cadrés, 10 derniers',s(h,'tp'),s(a,'tp'))}
${l('Tirs concédés, 10 derniers',s(h,'tc'),s(a,'tc'))}</table></div>
<div class="grid2">${gk(h,a)}${gk(a,h)}</div>
<div class="grid2">${but(h)}${but(a)}</div>
${adverses(h,a)}
<div class="grid2">${compo(h)}${compo(a)}</div>
${infos(m.infos)}
${face(m.duels)}
<div class="card"><h3>Cotes 1 N 2 (60 minutes)</h3><div class="cotes"><input id="c0" inputmode="decimal" placeholder="${h.nom}"><input id="c1" inputmode="decimal" placeholder="Nul"><input id="c2" inputmode="decimal" placeholder="${a.nom}"></div><div id="r" style="margin-top:10px"></div></div>`;

const calc=()=>{
if(!h.saison||!a.saison)return;
const moy=(t,k)=>.75*t.saison[k]+.25*t.cinq[k];
let x=(moy(h,'bp')+moy(a,'bc'))/2,y=(moy(a,'bp')+moy(h,'bc'))/2;
x*=1.05;y*=.95;
if(h.tp&&a.tc)x=.7*x+.3*(h.tp+a.tc)/2*.105;
if(a.tp&&h.tc)y=.7*y+.3*(a.tp+h.tc)/2*.105;
const gar=t=>{let v=0,n=0;t.fiches.forEach(f=>{if(f.sv){v+=f.sv*f.chance;n+=f.chance}});return n?Math.min(1.15,Math.max(.85,1+.5*((100-v/n)/10.5-1))):1};
x*=gar(a);y*=gar(h);
if(h.repos===0){x*=.95;y*=1.05}if(a.repos===0){y*=.95;x*=1.05}
const P=pois(x),Q=pois(y),r=[0,0,0];let t=0;
P.forEach((p,i)=>Q.forEach((q,j)=>{r[i>j?0:i===j?1:2]+=p*q;t+=p*q}));
$('r').innerHTML=[h.nom,'Nul',a.nom].map((n,i)=>{const p=r[i]/t,c=Number($('c'+i).value.replace(',','.'));
return `<p style="margin:4px 0"><b>${n} : ${Math.round(p*100)} %</b>, cote juste ${(1/p).toFixed(2)}${c>1&&p*c>1.05?' <span class="badge b-ok">valeur possible</span>':''}</p>`}).join('')};
['c0','c1','c2'].forEach(i=>{$(i).oninput=calc});
calc();
}
$('m').onchange=voir;
voir();
</script></body></html>"""


os.makedirs("site", exist_ok=True)
maj = datetime.now(ZoneInfo("Europe/Paris")).strftime("%d/%m à %H:%M")
with open("site/index.html", "w", encoding="utf-8") as f:
    f.write(
        PAGE.replace("__MAJ__", maj)
        .replace("__TEST__", test)
        .replace("__DATA__", json.dumps(matchs, ensure_ascii=False))
    )
