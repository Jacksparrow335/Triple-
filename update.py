const l=(t,x,y)=>`<tr><th>${t}</th><td>${x}</td><td>${y}</td></tr>`;
$('d').innerHTML=`<div class="rep ${e?'oui':''}"><b>${e?'Plus reposé : '+(e>0?h:a).nom+' (+'+Math.abs(e)+' j)':'Repos égal'}</b><br>${h.nom} : ${h.repos} j, ${a.nom} : ${a.repos} j</div>
<table>${l('',h.nom+' (dom.)',a.nom+' (ext.)')}
${l('Buts marqués, 5 derniers',s(h.cinq,'bp'),s(a.cinq,'bp'))}
${l('Buts encaissés, 5 derniers',s(h.cinq,'bc'),s(a.cinq,'bc'))}
${l('5 derniers',bilan(h.cinq),bilan(a.cinq))}
${l('Buts marqués, saison',s(h.saison,'bp'),s(a.saison,'bp'))}
${l('Buts encaissés, saison',s(h.saison,'bc'),s(a.saison,'bc'))}
${l('Sur ce terrain',bilan(h.lieu),bilan(a.lieu))}
${l('Tirs tentés cadrés, 10 derniers',s(h,'tp'),s(a,'tp'))}
${l('Tirs concédés, 10 derniers',s(h,'tc'),s(a,'tc'))}</table>
${gk(h,a)}${gk(a,h)}${but(h)}${but(a)}${compo(h)}${compo(a)}
<h3>Face-à-face</h3>${face(m.duels)}
<h3>Cotes 1 N 2 (60 minutes)</h3><div class="g"><input id="c0" inputmode="decimal" placeholder="${h.nom}"><input id="c1" inputmode="decimal" placeholder="Nul"><input id="c2" inputmode="decimal" placeholder="${a.nom}"></div><div id="r"></div>`;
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
return `<p><b>${n} : ${Math.round(p*100)} %</b>, cote juste ${(1/p).toFixed(2)}${c>1&&p*c>1.05?' (valeur possible)':''}</p>`}).join('')};
['c0','c1','c2'].forEach(i=>$(i).oninput=calc);calc()}
$('m').onchange=voir;voir();
</script></body></html>"""


os.makedirs("site", exist_ok=True)
maj = datetime.now(ZoneInfo("Europe/Paris")).strftime("%d/%m à %H:%M")
with open("site/index.html", "w", encoding="utf-8") as f:
    f.write(
        PAGE.replace("__MAJ__", maj)
        .replace("__TEST__", test)
        .replace("__DATA__", json.dumps(matchs, ensure_ascii=False))
    )

print(len(matchs), "matchs")
