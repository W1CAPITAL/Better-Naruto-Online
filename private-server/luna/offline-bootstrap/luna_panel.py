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
#luna .day img{display:block;width:40px;height:40px;margin:7px auto}
#luna .weekHero{background:linear-gradient(90deg,#140c15d9,#25102424),url('/luna/garden.jpg') center 45%/cover;padding:23px 20px;border:1px solid #b28350;border-radius:6px;margin-bottom:12px;color:#fff3cd}
#luna .weekHero b{display:block;font:700 23px Georgia;color:#fff3cd;text-shadow:1px 1px 3px #000;margin-bottom:4px}
#luna .week .day{min-width:85px;position:relative;padding:12px 3px;background:linear-gradient(160deg,#28445c,#0d2337 80%);border:1px solid #537287}
#luna .week{overflow:auto}
#luna .week .now{background:linear-gradient(#874520,#412331);border-color:#ffce72}
#luna .week .claimed{border-color:#539788;background:#163936}
#luna .week .claimed b,#luna .week .claimed small{color:#89ecd1}
#luna .week .day b{display:block;font-size:17px;margin-bottom:10px}
#luna .week .day button{font-size:12px;padding:5px}
#luna .week .day small{padding:5px 0}
#luna .week .day:last-child{border-color:#e7b163}
#luna .vig-trail{display:flex;gap:5px;margin:0 0 9px}
#luna .vig-trail span{flex:1;text-align:center;padding:7px 4px;font-size:12px;border-bottom:2px solid #4e687b;color:#c2d5e2}
#luna .vig-trail .current{border-color:#ffc375;color:#ffdda4}
#luna .vig-arena{position:relative;isolation:isolate;overflow:hidden;min-height:232px;
display:grid;grid-template-columns:1fr 1fr;grid-template-rows:auto 1fr auto;align-items:end;gap:12px;padding:16px 22px;
border:1px solid #a87a52;background:radial-gradient(ellipse at 55% 25%,#ffad5e77,transparent 47%),
linear-gradient(180deg,#122c41,#4c2d3b 52%,#201c2a 53%,#291b1d);color:#fff1d7}
#luna .vig-arena:before{content:'';position:absolute;inset:49% -24% -60%;z-index:-1;transform:perspective(240px) rotateX(41deg);transform-origin:50% 0;
background:repeating-linear-gradient(0deg,transparent 0 25px,#a16d5354 25px 27px),repeating-linear-gradient(90deg,transparent 0 57px,#a16d5354 57px 59px)}
#luna .vig-arena.stage1{background-color:#f07f45;background-blend-mode:soft-light,normal}
#luna .vig-arena.stage2{background:radial-gradient(ellipse at 55% 27%,#ffc67ca0,transparent 51%),linear-gradient(#1e1733,#703936 51%,#2f2027 52%,#1e1726)}
#luna .vig-arena.resolving .vig-unit.enemy{animation:vig-hit .35s ease-out}
@keyframes vig-hit{0%{transform:translateX(0)}30%{transform:translateX(7px);filter:brightness(1.35)}100%{transform:translateX(0)}}
@media(prefers-reduced-motion:reduce){#luna .vig-arena.resolving .vig-unit.enemy{animation:none}}
#luna .vig-hd{grid-column:span 2;align-self:start}
#luna .vig-hd b{display:block;font:700 24px Georgia;margin-bottom:4px}
#luna .vig-hd span{font-size:13px;color:#fce2bc}
#luna .vig-unit{padding:10px 12px;background:#0d1521da;border:1px solid #6a727b;border-radius:5px;align-self:end}
#luna .vig-unit.enemy{border-color:#b16b4e}
#luna .vig-unit .track{height:6px;background:#35252d;margin:6px 0}
#luna .vig-unit .track div{height:100%;background:#65d4a8;transition:width .25s ease-out}
#luna .vig-unit.enemy .track div{background:#f19175}
#luna .vig-tell{grid-column:span 2;background:#2f1717eb;padding:8px 12px;border-left:3px solid #f0a365;align-self:end}
#luna .vig-actions{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:12px 0 5px}
#luna .vig-log{font-size:12px;color:#d8e0e8;padding-top:4px}
#luna .route{cursor:pointer;min-height:45px}
#luna .route input{width:18px;height:18px;accent-color:#d89743}
#luna .jobs{display:flex;align-items:center;justify-content:space-between;margin:6px 0}
#luna .feed{background:#101b28;padding:6px 12px;border-left:3px solid #f0b44f;margin:4px 0}
#luna .jobs button{padding:6px 12px}
#fightInfo{pointer-events:none;position:fixed;z-index:3;top:14%;left:1%;width:98%;font:700 13px 'Segoe UI',sans-serif;color:#fff2cf;text-shadow:1px 1px 2px #000}
#fightInfo .wounds{position:absolute;left:0;max-width:28%}
#fightInfo .foe{left:auto;right:0;text-align:right}
#fightInfo .wounds div{padding:4px 9px;margin-bottom:3px;background:#281019dd;border-left:3px solid #f07169}
#fightInfo .guard{max-width:380px;margin:auto;background:linear-gradient(90deg,transparent,#100e19ed 12%,#100e19ed 88%,transparent);text-align:center;padding:5px 25px;color:#ffe2a1}
#fightInfo .meter{height:4px;margin:5px auto;background:#583c36}
#fightInfo .meter div{height:4px;background:#ffc455;transition:width .2s}
#fightInfo .danger{color:#ffa68c}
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
@media(max-width:700px){#luna header{height:54px}#luna h1{font-size:18px}#luna button{padding:6px}#luna{font-size:12px}#balance{font-size:11px}#luna .line{flex-wrap:wrap}}
</style>
<aside id="lunaDock" aria-label="Atalhos do S1"></aside>
<section id="luna" role="dialog" aria-modal="true" aria-label="Painel do S1">
<article id="scroll"><header><img src="/luna/moon.png" width="50" height="50"><h1 id="headline"></h1>
<span id="balance"></span><button id="dismiss" aria-label="Fechar">×</button></header>
<nav id="sections"></nav><div id="shelf"></div><footer id="hint" role="status"></footer></article></section>
<div id="flashNotice"></div><div id="fightInfo"></div>
<script>
(function(){
var key='__PANELKEY__',tabs=__TABLIST__,titles={hall:'Salão de Benefícios',loja:'Mercado',guild:'Loja da guilda',skills:'Técnicas'};
titles.week='Pacote de 7 dias';titles.runs='Expedições';titles.vigilia='Vigília da Brasa';
tabs=tabs.slice();tabs.splice(1,0,'week','runs','vigilia');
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
function close(){stopRun();root.className='';$('lunaGame').focus()}
$('dismiss').onclick=close;
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&root.className){e.preventDefault();close()}});
function show(data){
 if(active==='vigilia'){vigilia(data);return}
 $('balance').textContent=data.money===undefined?'Nível '+data.level:data.money+' ryos     /     '+data.coupons+' cupons     /     '+data.gold+' lingotes';
 var shop=active==='loja'||active==='guild';
 if(active==='skills'){skills(data);return}
 if(active==='runs'){routes(data);return}
 if(active==='week'){
   var prize=data.rows.filter(function(it){return it.id==='login'})[0];
   var hero=el(shelf,'div','','weekHero');
   el(hero,'b','Dia '+(data.slot+1)+' de 7   •   '+(prize.taken?'Prêmio recebido':'Seu prêmio está pronto'));
   el(hero,'span','Volte por sete dias para completar o ciclo e ganhar '+data.weekly.reduce(function(a,b){return a+b},0)+' cupons.');
   var week=el(shelf,'div','','week');
   data.weekly.forEach(function(amount,i){
     var claimed=i<data.slot||i===data.slot&&prize.taken;
     var today=i===data.slot&&!claimed;
     var card=el(week,'div','Dia '+(i+1),'day'+(claimed?' claimed':today?' now':''));
     icon(card,11100002);el(card,'b','+'+amount);
     if(today)btn(card,'Resgatar',function(){send('week login '+data.day)},'gold');
     else el(card,'small',claimed?'✓ Recebido':'A seguir');
   });
   el(shelf,'div','Cada resgate avança um dia. Se faltar, você conserva os dias já concluídos. Após o sétimo, começa um novo ciclo.','line');
   note(data.message||'Um resgate por conta a cada dia. O próximo dia começa às 21h de Brasília.');
   return;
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
function vigilia(data){
 $('balance').textContent=data.status==='fighting'?'Rodada '+data.turn:'Salvo no S1';
 var trail=el(shelf,'div','','vig-trail');
 data.places.forEach(function(place,i){el(trail,'span',place,i===data.stage?'current':'')});
 var arena=el(shelf,'div','','vig-arena stage'+data.stage+(data.log.some(function(line){
   return line.indexOf('Inimigo sofreu')===0;
 })?' resolving':''));
 var header=el(arena,'div','','vig-hd');
 el(header,'b',data.encounter.area);
 el(header,'span',data.encounter.story);
 function unit(label,hp,max,detail,cls){
   var card=el(arena,'div','','vig-unit '+cls);
   el(card,'b',label+' · '+hp+'/'+max+' PV');
   el(el(card,'div','','track'),'div').style.width=(100*hp/max)+'%';
   el(card,'span',detail);
 }
 if(data.status==='fighting'){
   unit('Sua equipe',data.playerHP,100,'Vigor '+data.vigor+'/4','');
   unit(data.encounter.enemy,data.hp,data.encounter.hp,'Postura '+data.poise+'/'+data.encounter.poise,'enemy');
   var tips={cut:'Aparar interrompe o corte e quebra postura.',wave:'Esquive para evitar a onda.',
     delay:'O Arauto atrasa o golpe. Esquive.',open:'Use Executar para aproveitar a abertura.'};
   el(arena,'div',data.warning.name+' · '+tips[data.warning.type],'vig-tell');
 }else{
   var message={rest:'Posto liberado. Mira recupera sua vida e seu vigor ao seguir viagem.',
     fallen:'Tente novamente a partir deste posto.',
     finished:'A Vigília voltou a tocar. Prêmio de primeira conclusão · '+data.prize+' cupons.'};
   el(arena,'div',message[data.status],'vig-tell');
 }
 var names={attack:'Atacar +2 vigor',technique:'Técnica −2 vigor',parry:'Aparar −1 vigor',dodge:'Esquivar −1 vigor',
   execute:'Executar',continue:'Descansar e avançar',retry:data.status==='finished'?'Recomeçar':'Tentar novamente'};
 var controls=el(shelf,'div','','vig-actions');
 data.actions.forEach(function(move){btn(controls,names[move],function(){send('vigilia '+data.rev+' '+move)},move==='execute'||move==='continue'?'gold':'')});
 data.log.forEach(function(line){el(shelf,'div',line,'vig-log')});
 note('Seu progresso fica no S1 e pode ser retomado em outro computador.');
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
var running=0,runTimer;
function stopRun(){running++;clearTimeout(runTimer)}
function routes(data){
 var checks=[],lv=data.level;
 var top=el(shelf,'div','','jobs');
 var all=btn(top,'Marcar todas',function(){checks.forEach(function(c){if(!c.disabled)c.checked=true})});
 var label=el(top,'label','Ciclos ');
 var qty=el(label,'input');qty.type='number';qty.min=1;qty.max=10;qty.value=1;
 var launch=btn(top,'Iniciar fila',start,'gold');
 var stop=btn(top,'Parar',function(){stopRun();lock(false);note('Fila parada. A ação enviada ainda pode terminar.');});stop.disabled=true;
 var receipt=el(shelf,'div','','feed');
 receipt.textContent='Nv. '+lv+'    •    Saúde '+data.health+'    •    Uma tentativa por atividade em cada ciclo';
 var rows=[
  ['mission','Missões',10800005,'Próxima entrega ou grupo de inimigos. Entrada na fase custa 5 ou 10 de Saúde.'],
  ['exam','Teste Shinobi',40701101,'A partir do andar '+data.floor+'   •   Magatamas, XP e ryos'],
  ['xp','Tesouro de Experiência',10800037,(3-data.day.xp)+'/3 disponíveis    •    '+(45000+1350*lv)+' XP e 8 runas por vitória'],
  ['rich','Sala da Abundância',11000001,(3-data.day.rich)+'/3 disponíveis    •    '+(60000+2000*lv)+' ryos e '+(20+Math.floor(lv/5))+' runas por vitória'],
  ['farm','Farm',10600009,'Patrulha de combate    •    XP, ryos e runas de treino'],
  ['events','Eventos',10800005,'Resgata uma meta da Trilha dos Sapos ou da Folha. Sem prêmio pronto, faz uma patrulha.']
 ];
 rows.forEach(function(row){
   var line=el(shelf,'label','','line route');
   var c=el(line,'input');c.type='checkbox';c.value=row[0];
   if(data.day[row[0]]>=3)c.disabled=true;
   checks.push(c);icon(line,row[2]);
   el(el(line,'div',row[1],'name'),'small',row[3]);
 });
 function lock(flag){launch.disabled=all.disabled=qty.disabled=flag;stop.disabled=!flag}
 function start(){
   var queue=[],n=Number(qty.value);
   if(!Number.isInteger(n)||n<1||n>10){note('Escolha de 1 a 10 ciclos.');return}
   for(var i=0;i<n;i++)checks.forEach(function(c){
      if(c.checked&&!c.disabled&&(!(c.value in data.day)||data.day[c.value]+i<3))queue.push(c.value);
   });
   if(!queue.length){note('Marque uma atividade disponível.');return}
   var token=++running,total=queue.length;lock(true);
   function step(){
     if(token!==running||!onMap||active!=='runs'||!root.className)return;
     if(!queue.length){lock(false);note('Fila concluída. Abra Expedições para atualizar os limites e os prêmios.');return}
     var mode=queue.shift();note((total-queue.length)+' / '+total+'    •    Equipe em expedição…');
     fetch('/panel',{method:'POST',headers:{'X-Luna-Panel':key},body:'runs '+mode})
       .then(function(r){return r.json()}).then(function(reply){
         if(token!==running)return;
         if(reply.error){lock(false);note(reply.error);return}
         if(reply.won&&mode in data.day)data.day[mode]++;
         $('balance').textContent=reply.money+' ryos    /    Saúde '+reply.health+'    /    Nv. '+reply.level;
         receipt.textContent=reply.message;
         if(!reply.won){lock(false);note('Derrota. Revise a formação e tente novamente.');return}
         if(!queue.length){step();return}
         note('Próxima atividade em 6 segundos. Fechar o painel interrompe a fila.');
         runTimer=setTimeout(step,6000);
       }).catch(function(){if(token===running){lock(false);note('Fila interrompida. Confira o saldo antes de tentar novamente.')}});
   }
   step();
 }
 note('A equipe luta em modo automático. A fila para ao fechar este painel ou em caso de derrota.');
}
function send(command){
 if(busy||!onMap)return;
 stopRun();
 busy=true;var section=command.split(' ')[0],pos=section===active?shelf.scrollTop:0;
 active=section;root.className='open';$('headline').textContent=titles[section];
 $('sections').textContent='';$('balance').textContent='';shelf.textContent='';
 tabs.forEach(function(k){btn($('sections'),titles[k],function(){send(k)},k===section?'on':'')});
 note('Consultando o S1...');
 fetch('/panel',{method:'POST',headers:{'X-Luna-Panel':key},body:command.replace(/^week/,'hall')}).then(function(r){return r.json()}).then(function(data){
    busy=false;if(!onMap||!root.className)return;
    if(data.error){note(data.error);btn(shelf,'Voltar',function(){send(section==='guild'?'hall':section)},'gold');return}
    show(data);shelf.scrollTop=pos;
 }).catch(function(){busy=false;note('Sem confirmação. Consulte o saldo antes de tentar novamente.')});
}
window.lunaHall=function(){send('hall');return true};
window.lunaWeek=function(){send('week');return true};
window.lunaStore=function(){send('guild');return true};
window.lunaMarket=function(){send('loja');return true};
window.lunaClose=function(){if(root.className){close();return true}return false};
window.lunaTechnique=function(id,art,label){
 var banner=$('flashNotice');clearTimeout(fade);
 banner.textContent='';icon(banner,art,true);el(banner,'span',label);banner.style.display='block';
 fade=setTimeout(function(){banner.style.display='none'},1400);
};
var pending=false,onMap=false,dock=$('lunaDock'),previousFight='';
function combat(data){
 var next=JSON.stringify(data||null);if(next===previousFight)return;previousFight=next;
 var panel=$('fightInfo');panel.textContent='';if(!data)return;
 var sides=[el(panel,'div','','wounds'),el(panel,'div','','wounds foe')],g=data.guard,mark='';
 data.effects.forEach(function(r){
   if(g&&g.marked===r[3])mark=r[1];
   if(r[2].length)el(sides[r[0]],'div',r[1]+'  ·  '+r[2].join('  /  '));
 });
 if(g){
   var bar=el(panel,'div','FASE '+g.phase+'    •    POSTURA '+g.posture+'/60    •    VIGOR '+g.vigor+'/3','guard');
   el(el(bar,'div','','meter'),'div').style.width=(100*g.posture/60)+'%';
   var response=g.response==='parry'?'Aparado':g.response==='dodge'?'Esquiva preparada':'';
   if(!g.posture)el(bar,'div','Postura quebrada! Use uma esotérica no chefe.');
   else if(g.due){
     el(bar,'div',(g.ritual?'Ritual':g.attack||'Golpe pesado')+' · rodada '+g.due+(mark?' · '+mark:''),'danger');
     el(bar,'div',response||(g.ritual?'Interrompa o ritual com uma esotérica.':'Esotérica no chefe para aparar ou em outro inimigo para esquivar.'));
   }
 }
}
function mapState(visible){
 onMap=!!visible;
 dock.style.display=onMap?'flex':'none';
 if(!onMap&&root.className)close();
}
[['hall','Benefícios','/luna/moon.png'],['guild','Loja guilda','/assets/bag/item/10800005.png'],
 ['skills','Técnicas','/assets/skill/40/21007204.png']].forEach(function(a){
 if(tabs.indexOf(a[0])<0)return;
 var b=btn(dock,'',function(){send(a[0])});b.title=titles[a[0]];
 var pic=el(b,'img');pic.onerror=function(){pic.onerror=null;pic.src='/luna/moon.png'};pic.src=a[2];
 el(b,'span',a[1]);
});
var fold=btn(dock,'‹',function(){dock.classList.toggle('fold');fold.textContent=dock.className?'›':'‹'});
fold.id='fold';fold.title='Recolher ou mostrar atalhos';
setInterval(function(){
 if(document.hidden||pending)return;
 pending=true;
 fetch('/luna/notice').then(function(r){return r.json()}).then(function(state){
   pending=false;mapState(state.map);combat(state.combat);
   var row=state.action;if(!row||row[0]===last)return;
   last=row[0];window.lunaTechnique(row[1],row[2],row[3]);
 }).catch(function(){pending=false;mapState(false)});
},400);
})();
</script>"""
