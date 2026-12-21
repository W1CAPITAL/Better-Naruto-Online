import {maps} from './regions.mjs';

// Member prices, in coupons per unit. This table is also used at checkout.
export const guildShop={
  10800005:9,10830001:7,10800003:6,10840001:4,10600009:1,
  12300008:2,12300009:4,12300010:9,12300006:4,12300007:3,
  40701101:3,40702101:3,40703101:3,40704101:3,40705101:3
};

export function content(request) {
  if(request.method!=='GET')return new Response(null,{status:405});
  return Response.json({
    schema:1,revision:'d7851c233939042de0ae2ac83d08dd3345fd7865', maps,
    hud:[40,26,34], freePlay:true, guildShop, batch:99,
    tabs:['hall','guild','loja','skills'],
    liveParty:1,playerDirectory:1,
    combat:{attack:100,special:200,chase:90,burn:3,control:2,area:65,enemyOpeningCap:40,persistenceChance:30},
    targets:{21008503:3,21003317:4,21003318:4,21003327:2,21003367:7,21003368:7,21003347:12,21003386:7},
    effects:{40100013:'burn',40120013:'burn',40200013:'burn',40000010:'disabled',
      40000006:'disabled',40000008:'disabled',40000007:'sealed',40000004:'paralysis'},
    dialog:{
      garden:['Deixei uma xícara à sua espera. Quer ficar um pouco sob as cerejeiras?',
        'Quando o vento vira, as pétalas desenham a corrente do lago. Foi aqui que aprendi a ler uma emboscada.',
        'Viu os alvos lá atrás? Acertei o do meio de olhos fechados. Agora é sua vez.'],
      spring:['A água está na temperatura certa. Deixe o treino do lado de fora.',
        'Lá da ponte só se vê a névoa. Aqui dá para ouvir a cachoeira atrás das rochas.',
        'Na próxima missão, você cuida da frente e eu cubro a retaguarda. Combinado?']
    }
  },{headers:{'Cache-Control':'public, max-age=120'}});
}
