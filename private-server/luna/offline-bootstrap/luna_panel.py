"""In-game Luna HUD. The S1 supplies data only, never executable markup."""
import json


def render(key,config):
    tabs=config.get('tabs') or ['hall','loja','skills']
    return (PANEL.replace('__TABLIST__',json.dumps(tabs)).replace('__PANELKEY__',key)).encode('utf8')


PANEL=r"""
<style>
#luna,#luna *{box-sizing:border-box}
#luna{position:fixed;top:0;bottom:0;right:0;left:0;display:none;align-items:center;justify-content:center;
background:rgba(4,12,23,.59);z-index:99;font:600 14px 'Segoe UI',sans-serif;color:#fff7db}
#luna.open{display:flex}
#scroll{width:900px;max-width:96vw;height:570px;max-height:93vh;display:flex;flex-direction:column;
background:linear-gradient(120deg,#193c50,#11283e 55%,#102030);border:2px solid #e2b366;outline:3px solid #41291f;
box-shadow:0 0 0 6px #bc8955,0 15px 55px #000;border-radius:9px;overflow:hidden}
#luna header{background:linear-gradient(95deg,#39201fe6,#8a3c24c4),url('/luna/garden.jpg') center 45%/cover;
height:72px;flex:none;display:flex;align-items:center;border-bottom:2px solid #e4bd79;padding:0 19px}
#luna h1{margin:0 8px;color:#fff4c8;text-shadow:1px 2px #431a0f;font:bold 26px Georgia,serif}
#luna b,#luna strong{color:#ffce72}
#balance{margin-left:auto}
#luna button,#luna select,#luna input{font:inherit;color:#ffeac6;background:#133448;border:1px solid #a58051;cursor:pointer;border-radius:4px;padding:7px 12px}
#luna button:hover,#luna button:focus{filter:brightness(1.22);border-color:#fff6a4}
#luna button:disabled{opacity:.55;cursor:default;filter:none}
#luna .gold,#luna .on{background:linear-gradient(#ffe49a,#efa64e);color:#422416;border:1px solid #fff1b6;box-shadow:0 2px 0 #743824;font-weight:700}
#luna #dismiss{font:bold 24px Georgia;background:#9b301d;border:2px solid #ffe28f;border-radius:50%;padding:0;width:33px;height:33px;margin-left:16px}
#luna nav{display:flex;padding:11px 19px 6px;flex:none}
#luna nav button{flex:1;margin-right:6px}
#shelf{overflow:auto;flex:1;padding:8px 19px}
#shelf::-webkit-scrollbar{width:10px}#shelf::-webkit-scrollbar-thumb{border-radius:6px;background:#c49960}
#luna footer{min-height:40px;color:#ffdfa0;background:#0d1f2b;padding:10px 20px;border-top:1px solid #426070}
#luna .line{display:flex;align-items:center;min-height:55px;padding:5px 12px;border:1px solid #446075;
background:linear-gradient(105deg,#21485c,#122d42);margin-bottom:5px;border-radius:5px}
#luna .name{flex:1;min-width:110px;margin:0 12px}
#luna small{font-size:12px;color:#badbe1;display:block}
#luna .line button{width:115px}
#luna input{width:67px;padding:7px 4px;margin:0 10px;cursor:text}
#luna .ico{width:42px;height:42px;object-fit:contain;border:1px solid #edbf6f;background:radial-gradient(#77552c,#241820);border-radius:6px}
#luna .week{display:flex;margin-bottom:12px}
#luna .day{flex:1;text-align:center;padding:6px;background:#0c2233;border:1px solid #38586c;margin:0 2px;border-radius:5px}
#luna .day.now{box-shadow:inset 0 0 14px #b64c0f;background:#61321d;border-color:#ffcf68}
#luna .day img{display:block;width:30px;height:30px;margin:auto}
#luna .qty{min-width:128px;text-align:right}
#luna .line select{width:48%;text-overflow:ellipsis}
#luna .line.skill{min-height:66px;flex-wrap:wrap}
#luna .skill small{width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-top:4px}
#luna .desc{color:#cae5e9;font-size:12px;padding:5px 0}
#luna #book{margin-bottom:8px}
#luna #book button{float:right}
#luna #book select{margin-right:12px}
#luna #reset{margin-right:8px}
#flashNotice{position:fixed;pointer-events:none;top:16%;left:50%;transform:translateX(-50%);z-index:3;
display:none;color:#ffe3a0;font:700 17px 'Segoe UI';padding:6px 18px;border-top:1px solid #ffbe59;border-bottom:1px solid #cb7634;
background:linear-gradient(90deg,transparent,#112235eb 10%,#112235eb 90%,transparent);text-shadow:1px 2px #000}
#flashNotice img{width:34px;height:34px;vertical-align:middle;margin-right:10px}
#lunaDock{position:fixed;left:12px;top:119px;display:none;align-items:center;z-index:2}
#lunaDock button{background:none;border:none;padding:0;width:69px;cursor:pointer;color:#fff5d2;
 font:700 12px 'Segoe UI';text-shadow:-1px 1px 1px black,1px -1px 1px black,1px 1px 2px black,-1px -1px 2px black}
#lunaDock img{width:37px;height:37px;padding:3px;display:block;margin:auto;object-fit:contain;
 background:radial-gradient(#3286a1,#091f35 69%);border-radius:50%;border:2px solid #d6ac52;
 box-shadow:0 0 0 2px #312118,0 2px 6px #0009,inset 0 1px 4px #fff8}
#lunaDock button:hover img{filter:brightness(1.28);box-shadow:0 0 12px #ffe579}
#lunaDock #fold{width:22px;height:26px;font-size:19px;border:1px solid #d4ab58;background:#0b2e45dc;border-radius:6px}
#lunaDock.fold button:not(#fold){display:none}
#luna .retreat{height:100%;position:relative;background-size:cover;background-position:center;border-radius:8px;overflow:hidden}
#luna .figure{height:100%;width:38%;background-repeat:no-repeat;background-size:300% auto;background-position-y:top}
#luna .dialogue{position:absolute;bottom:12%;right:3%;width:60%;background:#0b1e33f2;padding:22px;border:1px solid #f2cb7d;border-radius:8px}
#luna .dialogue button{margin:10px 5px 0 0}
@media(max-width:700px){#luna header{height:54px}#luna h1{font-size:18px}#luna button{padding:6px}#luna{font-size:12px}#balance{font-size:11px}#luna .line{flex-wrap:wrap}}
</style>
<aside id="lunaDock" aria-label="Atalhos do S1"></aside>
<section id="luna" role="dialog" aria-modal="true" aria-label="Painel do S1">
<article id="scroll"><header><img src="/luna/moon.png" width="50" height="50"><h1 id="headline"></h1>
<span id="balance"></span><button id="dismiss" aria-label="Fechar">×</button></header>
<nav id="sections"></nav><div id="shelf"></div><footer id="hint" role="status"></footer></article></section>
<div id="flashNotice"></div>
<script>
(function(){
var key='__PANELKEY__',tabs=__TABLIST__,titles={hall:'Salão de Benefícios',loja:'Mercado',guild:'Loja da guilda',skills:'Técnicas',garden:'Jardim'};
var $=function(id){return document.getElementById(id)},root=$('luna'),shelf=$('shelf'),busy=false,active='',last='',fade;
function el(parent,type,txt,cls){
 var n=document.createElement(type);n.className=cls||'';n.textContent=txt||'';parent.appendChild(n);return n;
}
function btn(parent,label,action,cls){var b=el(parent,'button',label,cls);b.onclick=action;return b}
function icon(parent,id,skill){
 var n=el(parent,'img','','ico');n.alt='';n.onerror=function(){n.onerror=null;n.src='/luna/moon.png'};
 n.src=(skill?'/assets/skill/40/':'/assets/bag/item/')+Number(id)+'.png';return n;
}
function note(s){$('hint').textContent=s}
function close(){root.className='';$('lunaGame').focus()}
$('dismiss').onclick=close;
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&root.className){e.preventDefault();close()}});
function show(data){
 if(active==='garden'){
   var area=el(shelf,'div','','retreat'),figure=el(area,'div','','figure'),speech=el(area,'div','','dialogue');
   $('headline').textContent=data.spring?'Onsen':'Jardim';
   area.style.backgroundImage='url(/luna/'+(data.spring?'onsen':'garden')+'.jpg)';
   figure.style.backgroundImage='url(/luna/resort.png)';
   figure.style.backgroundPositionX=data.spring?'100%':data.column?'50%':'0%';
   el(speech,'b','Zero Four');el(speech,'p',data.dialog);
   btn(speech,'Conversar',function(){send('garden talk')},'gold');
   btn(speech,data.spring?'Descansar':'Servir chá',function(){send(data.spring?'garden rest':'garden tea')});
   btn(speech,data.spring?'Voltar ao jardim':'Ir ao onsen',function(){send(data.spring?'garden back':'garden spring')});
   note('Afinidade com Zero Four: '+data.bond+' / 100');return;
 }
 $('balance').textContent=data.money===undefined?'Nível '+data.level:data.money+' ryos     /     '+data.coupons+' cupons     /     '+data.gold+' lingotes';
 var shop=active==='loja'||active==='guild';
 if(active==='skills'){skills(data);return}
 if(!shop){
   var week=el(shelf,'div','','week');
   data.weekly.forEach(function(amount,i){
     var card=el(week,'div','Dia '+(i+1),'day'+(i===data.slot?' now':''));
     icon(card,11100002);el(card,'b','+'+amount);
   });
 }
 data.rows.forEach(function(row){
   var line=el(shelf,'div','','line');
   icon(line,shop?row.id:11100002);
   var name=el(line,'div',row.title,'name');
   if(!shop){
     el(name,'small',row.count+' de '+row.total);
     el(line,'strong','+'+row.coupons+' cupons').style.marginRight='20px';
     var avail=!row.taken&&row.count>=row.total;
     btn(line,row.taken?'Resgatado':avail?'Resgatar':'Pendente',function(){send('hall '+row.id+' '+data.day)},avail?'gold':'').disabled=!avail;
   }else{
     el(name,'small',row.cost+' por unidade');
     var total=el(line,'b',row.cost,'qty'),qty=el(line,'input');
     qty.type='number';qty.min=1;qty.max=row.count;qty.value=row.count?1:0;qty.disabled=!row.count;qty.setAttribute('aria-label','Quantidade de '+row.title);
     var buy=btn(line,row.count?'Comprar':'Indisponível',function(){
       if(buy.textContent!=='Confirmar'){buy.textContent='Confirmar';note('Confirmar '+qty.value+' × '+row.title+' por '+total.textContent+'?');return}
       send(active+' '+row.id+' '+qty.value);
     },row.count?'gold':'');
     buy.disabled=!row.count;
     qty.oninput=function(){
       buy.textContent='Comprar';buy.disabled=!qty.checkValidity()||!Number(qty.value);
       var amount=parseInt(row.cost,10)*Number(qty.value),unit=row.cost.split(' ')[1];
       total.textContent=buy.disabled?'Máx. '+row.count:amount+' '+(unit==='cupom'&&amount>1?'cupons':unit);
     };
   }
 });
 note(data.message||(shop?'Escolha a quantidade. Confira o total antes de confirmar.':'Prêmios diários às 00:00 UTC. O bônus de boas-vindas é único por conta.'));
}
function skills(data){
 var book=el(shelf,'div','','');book.id='book';
 var clan=el(book,'select'),chosen=[],save=btn(book,'Equipar técnicas',function(){
   send('skills '+data.index+' '+chosen.map(function(s){return s.value}).join(' '));
 },'gold');
 data.clans.forEach(function(c,i){clan.add(new Option(c,i,false,i===data.index))});
 clan.onchange=function(){send('skills '+clan.value)};
 el(book,'span','Clã • Nv. '+data.level);
 ['special','normal','chase','passive','passive'].forEach(function(kind,i){
   var line=el(shelf,'div','','line skill'),pic=icon(line,11100002),name=el(line,'div',['Esotérica','Ataque comum','Perseguição','Passiva','Passiva ou perseguição'][i],'name');
   var info=el(name,'small'),select=el(line,'select'),desc=el(line,'small');chosen.push(select);
   if(i>=2)select.add(new Option('Sem técnica',0));
   data.rows.forEach(function(r){
     if(r.kind!==kind&&!(i===4&&r.kind==='chase'))return;
     var opt=new Option('Nv. '+r.unlock+'   '+r.title,r.id,false,data.selected[i]===r.id);
     opt.disabled=r.unlock>data.level;select.add(opt);
   });
   function change(){
     var r=data.rows.filter(function(x){return x.id===Number(select.value)})[0];
     pic.onerror=function(){pic.onerror=null;pic.src='/luna/moon.png'};
     pic.src=r?'/assets/skill/40/'+Number(r.icon_id)+'.png':'/luna/moon.png';
     info.textContent=r?r.source+(i===0?' • '+r.cost+' chakra • Recarga '+r.cd:''):'';
     desc.title=desc.textContent=r?r.desc:'';
   }
   select.onchange=change;change();
 });
 note(data.message||'Escolha as técnicas do seu clã. Passe o mouse sobre a descrição para ler mais.');
}
function send(command){
 if(busy)return;
 busy=true;var section=command.split(' ')[0],pos=section===active?shelf.scrollTop:0;
 active=section;root.className='open';$('headline').textContent=titles[section];
 $('sections').textContent='';$('balance').textContent='';shelf.textContent='';
 tabs.forEach(function(k){btn($('sections'),titles[k],function(){send(k)},k===section?'on':'')});
 note('Consultando o S1...');
 fetch('/panel',{method:'POST',headers:{'X-Luna-Panel':key},body:command}).then(function(r){return r.json()}).then(function(data){
    busy=false;if(data.error){note(data.error);btn(shelf,'Voltar',function(){send(section==='guild'?'hall':section)},'gold');return}
    show(data);shelf.scrollTop=pos;
 }).catch(function(){busy=false;note('Sem confirmação. Consulte o saldo antes de tentar novamente.')});
}
window.lunaHall=function(){send('hall');return true};
window.lunaGarden=function(){send('garden');return true};
window.lunaStore=function(){send('guild');return true};
window.lunaMarket=function(){send('loja');return true};
window.lunaClose=function(){if(root.className){close();return true}return false};
window.lunaTechnique=function(id,art,label){
 var banner=$('flashNotice');clearTimeout(fade);
 banner.textContent='';icon(banner,art,true);el(banner,'span',label);banner.style.display='block';
 fade=setTimeout(function(){banner.style.display='none'},1400);
};
var pending=false,dock=$('lunaDock');
[['hall','Benefícios','/luna/moon.png'],['guild','Loja guilda','/assets/bag/item/10800005.png'],
 ['skills','Técnicas','/assets/skill/40/21007204.png'],['garden','Jardim','/assets/bag/item/10800036.png']].forEach(function(a){
 if(a[0]!=='garden'&&tabs.indexOf(a[0])<0)return;
 var b=btn(dock,'',function(){send(a[0])});b.title=titles[a[0]];
 var pic=el(b,'img');pic.onerror=function(){pic.onerror=null;pic.src='/luna/moon.png'};pic.src=a[2];
 el(b,'span',a[1]);
});
var fold=btn(dock,'‹',function(){dock.classList.toggle('fold');fold.textContent=dock.className?'›':'‹'});
fold.id='fold';fold.title='Recolher ou mostrar atalhos';
setInterval(function(){
 if(document.hidden||pending||root.className)return;
 pending=true;
 fetch('/luna/notice').then(function(r){return r.json()}).then(function(state){
   pending=false;dock.style.display=state.map?'flex':'none';
   var row=state.action;if(!row||row[0]===last)return;
   last=row[0];window.lunaTechnique(row[1],row[2],row[3]);
 }).catch(function(){pending=false});
},400);
})();
</script>"""
