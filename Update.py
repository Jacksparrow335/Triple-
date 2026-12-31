import json, os, time, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

API = "https://api-web.nhle.com/v1/"
TEAMS = "ANA BOS BUF CAR CBJ CGY CHI COL DAL DET EDM FLA LAK MIN MTL NJD NSH NYI NYR OTT PHI PIT SEA SJS STL TBL TOR UTA VAN VGK WPG WSH".split()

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

games, gardiens = {}, {}
for t in TEAMS:
    for g in get(f"club-schedule-season/{t}/now")["games"]:
        if g["gameType"] == 2:  # saison régulière
            games[g["id"]] = g
    try:
        liste = get(f"club-stats/{t}/now")["goalies"]
        liste.sort(key=lambda x: -x.get("gamesStarted", 0))
        gardiens[t] = [f'{x["lastName"]["default"]} : {x.get("gamesStarted", 0)} titul., {100 * x.get("savePercentage", 0):.1f} % arrêts' for x in liste[:2]]
    except Exception:
        gardiens[t] = ["non disponible"]
    time.sleep(0.5)

games = sorted(games.values(), key=lambda g: g["startTimeUTC"])
joues = [g for g in games if g["gameState"] in ("OFF", "FINAL")]
today = datetime.now(ZoneInfo("America/New_York")).date()
fin = today + timedelta(days=7)
avenir = [g for g in games if g not in joues and today <= date.fromisoformat(g["gameDate"]) < fin]

def side(g, t):
    home = g["homeTeam"]["abbrev"] == t
    moi, lui = (g["homeTeam"], g["awayTeam"]) if home else (g["awayTeam"], g["homeTeam"])
    return home, moi.get("score", 0), lui.get("score", 0), lui["abbrev"]

def stats(liste, t):
    if not liste:
        return None
    r = [side(g, t) for g in liste]
    return {"n": len(r), "v": sum(a > b for _, a, b, _ in r),
            "bp": round(sum(x[1] for x in r) / len(r), 2),
            "bc": round(sum(x[2] for x in r) / len(r), 2)}

def fiche(t, g, home):
    passes = [x for x in joues if t in (x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"])]
    avant = [x for x in games if t in (x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"]) and x["gameDate"] < g["gameDate"]]
    repos = (date.fromisoformat(g["gameDate"]) - date.fromisoformat(avant[-1]["gameDate"])).days - 1 if avant else 9
    return {"nom": t, "repos": repos, "saison": stats(passes, t), "cinq": stats(passes[-5:], t),
            "lieu": stats([x for x in passes if side(x, t)[0] == home], t), "gardiens": gardiens[t]}

matchs = []
for g in avenir:
    h, a = g["homeTeam"]["abbrev"], g["awayTeam"]["abbrev"]
    heure = datetime.fromisoformat(g["startTimeUTC"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Paris"))
    duels = [f'{x["gameDate"]} : {x["homeTeam"]["abbrev"]} {x["homeTeam"].get("score", 0)}-{x["awayTeam"].get("score", 0)} {x["awayTeam"]["abbrev"]}'
             for x in joues if {x["homeTeam"]["abbrev"], x["awayTeam"]["abbrev"]} == {h, a}]
    matchs.append({"quand": heure.strftime("%d/%m %H:%M"), "h": fiche(h, g, True), "a": fiche(a, g, False), "duels": duels})

PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Triplé</title>
<style>:root{color-scheme:light dark}body{font:16px/1.4 system-ui;max-width:440px;margin:auto;padding:14px}
h1{border-bottom:5px solid #c8283c}select,input{width:100%;box-sizing:border-box;font-size:16px;padding:9px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{border-bottom:1px solid #8886;padding:6px 3px;text-align:left}
.rep{border:2px solid #8886;border-radius:8px;padding:10px;margin:10px 0}.oui{border-color:#1a9a5c}
.g{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}</style></head><body>
<h1>Triplé NHL</h1><p>Mis à jour le __MAJ__ (heure de Paris)</p><select id="m"></select><div id="d"></div>
<p><small>Estimations non testées, jamais des certitudes. Les buts incluent prolongation et tirs au but. Blessés non pris en compte. Paris réservés aux majeurs. Fixe une mise maximale. Joueurs Info Service : 09 74 75 13 13.</small></p>
<script>
const M=__DATA__;const $=i=>document.getElementById(i);
const s=(x,k)=>x?String(x[k]).replace('.',','):'-';
const bilan=x=>x?x.v+' V sur '+x.n:'-';
$('m').innerHTML=M.map((m,i)=>`<option value="${i}">${m.quand} : ${m.h.nom} - ${m.a.nom}</option>`).join('');
function pois(l){const p=[Math.exp(-l)];for(let i=1;i<=20;i++)p[i]=p[i-1]*l/i;return p}
function voir(){
const m=M[$('m').value];if(!m){$('d').textContent='Aucun match dans les 7 prochains jours.';return}
const h=m.h,a=m.a,e=h.repos-a.repos;
const l=(t,x,y)=>`<tr><th>${t}</th><td>${x}</td><td>${y}</td></tr>`;
$('d').innerHTML=`<div class="rep ${e?'oui':''}"><b>${e?'Plus reposé : '+(e>0?h:a).nom+' (+'+Math.abs(e)+' j)':'Repos égal'}</b><br>${h.nom} : ${h.repos} j, ${a.nom} : ${a.repos} j</div>
<table>${l('',h.nom+' (dom.)',a.nom+' (ext.)')}
${l('Buts marqués, 5 derniers',s(h.cinq,'bp'),s(a.cinq,'bp'))}
${l('Buts encaissés, 5 derniers',s(h.cinq,'bc'),s(a.cinq,'bc'))}
${l('5 derniers',bilan(h.cinq),bilan(a.cinq))}
${l('Buts marqués, saison',s(h.saison,'bp'),s(a.saison,'bp'))}
${l('Buts encaissés, saison',s(h.saison,'bc'),s(a.saison,'bc'))}
${l('Sur ce terrain',bilan(h.lieu),bilan(a.lieu))}
${l('Gardiens',h.gardiens.join('<br>'),a.gardiens.join('<br>'))}</table>
<h3>Confrontations cette saison</h3><p>${m.duels.join('<br>')||'Aucune'}</p>
<h3>Cotes 1 N 2 (60 minutes)</h3><div class="g"><input id="c0" inputmode="decimal" placeholder="${h.nom}"><input id="c1" inputmode="decimal" placeholder="Nul"><input id="c2" inputmode="decimal" placeholder="${a.nom}"></div><div id="r"></div>`;
const calc=()=>{
if(!h.saison||!a.saison)return;
const moy=(t,k)=>(t.saison[k]+t.cinq[k])/2;
let x=(moy(h,'bp')+moy(a,'bc'))/2,y=(moy(a,'bp')+moy(h,'bc'))/2;
if(h.repos===0){x*=.95;y*=1.05}if(a.repos===0){y*=.95;x*=1.05}
const P=pois(x),Q=pois(y),r=[0,0,0];let t=0;
P.forEach((p,i)=>Q.forEach((q,j)=>{r[i>j?0:i===j?1:2]+=p*q;t+=p*q}));
$('r').innerHTML=[h.nom,'Nul',a.nom].map((n,i)=>{const p=r[i]/t,c=Number($('c'+i).value.replace(',','.'));
return `<p><b>${n} : ${Math.round(p*100)} %</b>, cote juste ${(1/p).toFixed(2)}${c>1&&p*c>1.05?' (valeur possible)':''}</p>`}).join('')};
['c0','c1','c2'].forEach(i=>$(i).oninput=calc);calc()}
$('m').onchange=voir;voir();
</script></body></html>"""

os.makedirs("site", exist_ok=True)
maj = datetime.now(ZoneInfo("Europe/Paris")).strftime("%d/%m à %H:%M")
with open("site/index.html", "w", encoding="utf-8") as f:
    f.write(PAGE.replace("__MAJ__", maj).replace("__DATA__", json.dumps(matchs, ensure_ascii=False)))
print(len(matchs), "matchs")
