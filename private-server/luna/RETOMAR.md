# S1 Luna · continuidade da versão 1.5.2

## Ecos da Brasa · Vale da Vigília

- [Ecos da Brasa](https://luna-s1.corporacaow1capital.workers.dev/ecos/) usa combate em tempo real, modelos humanos animados e atlas. A conta do S1 dá acesso ao Vale. O progresso do Vale é persistido no D1 e separado do progresso do cliente anterior.
- Na Prova do Cedro, conversar com Íria inicia o treino individual com Téo no pátio. A vitória libera a patrulha. A campanha continua pelos cães de cinza, o santuário e o Zelador que invoca ecos no arco. Perfis que já passaram da introdução continuam no objetivo salvo.
- [ECOS-3D.md](ECOS-3D.md) descreve controles, hospedagem e roteiro. [ANALISE-REFERENCIAS.md](ANALISE-REFERENCIAS.md) registra os vídeos novos e a análise do ZIP. [ECOS-ARTE.md](ECOS-ARTE.md) registra modelos, créditos e prompts.

## 21/12/2026 — S1 1.5.2

- A Vigília da Brasa está em **Benefícios**. `cloudflare/vigilia.mjs` calcula o resultado de cada ação a partir do estado salvo. O D1 valida a revisão em cada turno, persiste os postos e aplica o crédito único da conclusão na mesma atualização. Aplique `vigilia.sql` depois de `hall.sql`.
- A força da formação é calculada pelos mesmos atributos do jogo antes da primeira conexão de presença e recalculada em salvamentos subsequentes. A correção de dados legados atualizou somente o campo de força de um perfil. A conferência contou 2 de 2 perfis salvos com força.
- A revisão das referências cobriu a linha do tempo inteira dos dois MP4, com decodificação completa e revisão visual por amostragem. O vídeo do mobile é útil para comparar combate, cenas de missão, presença no mapa e recompensas. A gravação de Elden Ring mostra a edição de aparência no começo, a rota guiada nas primeiras áreas, chefes opcionais com recuperação entre golpes e a importância dos postos de descanso. O APK e o XAPK passaram na leitura de diretórios e na verificação de integridade. Nenhum recurso desses pacotes faz parte desta entrega.
- A Vigília é a primeira campanha original com turnos no servidor. O combate Flash antigo ainda resolve os golpes no cliente. Para uma campanha extensa, priorize o motor comum autoritativo, depois exploração e mapas originais, elenco e animações de combate, progressão e atividades sociais. A Vigília usa uma interface própria e três duelos solo. Ela ainda não usa as formações e as técnicas do elenco existente.

## 21/12/2026 — S1 1.5.0

- O arquivo de NPCs servido ao cliente e o catálogo do adaptador usam a mesma transformação em `world_data.field_xml`. `wild.field_party` mantém o líder e agrupa reforços da região. A Floresta do País do Fogo tem o Grupo da Brasa e seu líder tem um intervalo de reação de duas rodadas na segunda fase. Cenários de combate de campo usam a região.
- `routines.py` usa o mesmo motor PvE e o pagamento registrado pelo Worker. Os tipos 71 e 72 têm cotas separadas em D1 e dispensam migração. O tipo 73 é patrulha. A fila precisa do jogo aberto. Missões narrativas sem rota automatizada continuam manuais.
- Referências de design para o próximo capítulo original. No vídeo mobile, 0:52–1:00 separa a preparação do efeito, o ataque e o retorno à formação. Em 3:39–3:47, o combate da escola mantém o local da missão. No vídeo de Elden Ring, os trechos entre 74:45 e 74:53 e entre 91:17 e 91:25 mostram derrota punitiva e a importância do espaço e do ritmo antes do impacto. O capítulo novo pode unir patrulhas fixas, um atalho aberto após o primeiro chefe e pontos de descanso que garantem o bônus carregado.
- O próximo passo de infraestrutura é hospedar o cálculo dos turnos e a progressão no S1. Hoje a Cloudflare ainda recebe o resultado do motor PvE do cliente. A dupla existente resolve os turnos no Worker. Use arte, personagens, texto e cenários originais no conteúdo novo.

## 21/12/2026 — S1 1.4.9

- `POST /v1/players` autentica a sessão e projeta o diretório do D1 em páginas de 100, sem enviar login, posições ou save. A força é o último valor publicado pelo cliente junto do save. Ainda não há cálculo independente da força pelo servidor. Não há migração SQL.
- `POST /v1/online` consulta sockets do S1 com sessão válida, em páginas de oito. O mapa continua recebendo posições só da própria cena. As instâncias privadas não entram na lista de posições.
- Verificar com `node --test cloudflare/test-worker.mjs` e os testes de `test_presence`, `test_gameplay` e `test_profiles`. O teste isolado com três conexões cobriu troca de posições, dupla, isolamento e desconexão. Conferir no Flash com duas contas reais simultâneas.

## 21/12/2026 — S1 1.4.8

- `native_fight.py` envia o campo 16 da equipe local nas duas mensagens de abertura se Auto estiver ligado. A escolha persiste em `state.auto_battle`. Perfis sem preferência começam em Auto. Em PvE, a primeira esotérica apta tem prioridade após ações manuais, abertura e combos. Custo, controle, recargas e chakra continuam valendo. O teto de entrada vem de `combat.enemyOpeningCap`.
- Night Guy usa a passiva 21001944 e a ação 21001948. A faixa é `(pos % 100) // 3`, com preferência pela linha à frente e recurso à do agressor se estiver vazia. `no_revive` bloqueia ressurreição imediata, retardada e de Kabuto. Persistência usa chance de 30% e retorna com 40% de vida como regra de equilíbrio do Luna. Sinal Ceifeiro, Firmeza, cura, esquiva e postura têm regras próprias. Restam habilidades do catálogo sem implementação individual.
- `village.launcher_ready` aceita qualquer um dos recibos anteriores. O Worker recusa alterações de um recibo gravado na revisão vigente. O benefício de 150 cupons do Salão tem um registro próprio no D1.
- `cloudflare/coop.mjs` usa os sockets autenticados de `LiveChat` para o Guardião. No mesmo mapa, use `/dupla Nome`, `/dupla aceitar` e uma ação por jogador. O estado das rodadas existe só no servidor enquanto durar a partida. O protocolo de presença usa o mesmo canal para comunicar posições e saídas. O HTTP anterior continua disponível. As mensagens de combate da dupla ficam fora do histórico.
- Worker publicado `909f665a-edaa-4cce-8d5f-d34718d1f73e`. Catálogo remoto validado com `liveParty=1`. O servidor recusou conexões sem sessão. Testes em perfil temporário com recursos locais passaram, 178 de Python e 19 do Worker. Na simulação dos 540 andares antes do último ajuste das marionetes, 539 tiveram esotéricas inimigas. O líder do 476 tem recarga de entrada e os três apoios só têm Armadura. O teste adicional com três WebSockets via Wrangler local terminou em quatro rodadas e o terceiro jogador não recebeu dados da dupla.
- Próxima validação em duas contas reais do S1. Verificar presença em repouso, troca de mapa, comando da dupla e animações no Flash. O encontro cooperativo atual usa o chat do jogo. Faltam a arena cooperativa animada e a migração do cálculo de cada ação PvE para o servidor. O Teste Shinobi em grupo continua com aliados simulados. A simulação integral do mundo, invasões opcionais, santuários, bot persistente entre máquinas, itens com passivas e clima continuam na fila.

## 21/12/2026 — S1 1.4.7

- `bno_media.DAMAGED_SHEETS` compara caminho e SHA-256 de 14 folhas com defeito. No lobo 19000301, a folha da luta tinha uma faixa de cor. O mapa conserva o mod. Verificar novas revisões antes de atualizar a lista. Os arquivos instalados do pacote permanecem intactos.
- `LocalProtocol.map_controls` fica desativado desde o início da luta até o pedido de visão ou movimento no mapa depois do resultado. Regressões em test_content.py e test_festival.py incluem resposta tardia, F9/F10, confirmação, PING e saída. O teste HTTP de test_bno.py percorre as recompensas das três atividades e o resgate legado. O caminho 10191137 usa o ícone compartilhado 10100040.
- `zero_four.frames` escolhe o atlas de combate pelo look salvo. Os testes de perfis comparam ações, símbolos, imagens e ocultação das vestes. Documentação de arte em [ARTES-ZERO.md](ARTES-ZERO.md).
- `wild.BossGuard` usa os alvos e as ações do combate nativo. Uma marcação a cada duas rodadas pode ser respondida por esotérica. Não interromper perseguições com a fala de marcação. A segunda fase é decidida na próxima marcação com vida do chefe em 50% ou menos. Só vale para chefes de campo e do Teste Shinobi. `world.hunt` separa bônus transportado, sequência e bônus perdido na região. O retorno à Folha ou o banho credita uma vez. O saldo normal fica protegido. Falha de confirmação de vitória não derruba o bônus.
- O Worker continua responsável pelo registro da luta online e pelo prêmio base. A simulação e o cálculo do adicional de caça estão no adaptador do jogador. Pendente mover a validação integral das ações para o serviço e tratar a recuperação de uma confirmação perdida. Os testes usam banco temporário. Conferir no Flash após reinício o resultado contra o lobo, o retorno dos atalhos, as vestes em movimento e o balão de marcação.

## 21/12/2026 — S1 1.4.6

- Os kits entram em preload. O resgate em village.py usa os marcadores luna_launcher_gift e luna_welcome_bonus. Testar conta nova, complemento legado e mochila no limite sem apagar os marcadores de produção.
- O HUD preserva a chamada original do Jardim. garden.py responde à viagem 199451 e às consultas do HomePlugin. Conferir no Flash a cena 2015099, o retorno à origem, os visitantes, a árvore e o banho. Amigos, loja de presentes e despacho precisam de integração adicional.
- O criador deixa de enviar zero para a veste da Zero Four. Conferir traje de banho e yukata no mapa. As duas opções ainda usam o conjunto de combate padrão. Verificar a atualização do visual na janela já aberta.

## 21/12/2026 — S1 1.4.5 publicada

- [Atualização do S1 1.4.5](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/tag/luna-s1-v1.4.5) em [b8d578d](https://github.com/W1CAPITAL/Better-Naruto-Online/commit/b8d578d976f65dd7f4456040f2f5612959600707). [Build e publicação](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/50814533579) aprovados. O instalador e o ZIP responderam com HTTP 200. O atualizador 1.4.4 e o catálogo da Cloudflare confirmaram a versão 1.4.5 e o SHA-256 do ZIP `092e83842a5bafcb6a20a41bfbe87d6b55b3ce3b374a3c648529b9d65d33a3da`.
- Passaram 161 testes Python e 17 do Worker. A simulação da fase dos lobos verificou a entrada, a migração, o movimento, as três vitórias e um resultado final. Na fase 2416 o teste do portal simulou o fim de cada combate. Não houve verificação visual ao vivo no Flash após a publicação.
- No registro da sessão anterior a ação do Guy e sua confirmação estavam separadas por 650 segundos. A versão nova transmite 1 segundo. Uma janela que ficou aberta na versão anterior precisa ser reiniciada e aceitar a atualização para carregar o código.

## Combate e entradas

Na versão 1.4.4 a passiva 21001946 parava na segunda ação de abertura. O contador de DialoguePlayer avança uma vez por segundo. Agora os dois campos de duração valem 1. O protocolo ainda exige a confirmação de cada ação. A ausência de confirmação continua sem conceder vitória.

A migração de posição ocorre em LocalProtocol.preload para instâncias anteriores à revisão 3. Preserva o retorno, a Saúde e os dois roteiros de introdução. A fase 2026 usa grupos 106 e 118, depois 107 e 119 e por fim 101. A fase 2416 começa em 2416001 e conserva a instância após o portal 126. Os pontos das outras fases usam a grade caminhável e as referências de cada sala. A verificação das 287 entradas em perfil temporário não cobre a execução completa de cada roteiro.

O cliente ajusta o enquadramento das arenas e descarta apenas a revisão ciano da folha 11000251. Se houver mapa completo instalado, a primeira visita pode usar esse terreno enquanto o próximo pacote baixa. Os testes específicos estão em test_gameplay.py e test_bno.py.

## Verificação de 21/12/2026

- [Publicação 1.4.4](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/tag/luna-s1-v1.4.4) gerada em [e4b01f2](https://github.com/W1CAPITAL/Better-Naruto-Online/commit/e4b01f2a4539b139e9ad0275e1c605a42a2489f9). A [compilação Windows e publicação](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/50807256117) passaram. O ZIP público de 516904587 bytes teve SHA-256 `2363529625aaa54dd29aa751822210469e42b98d03efc6988ca919173d4a09fe`. O executável público respondeu com 550562816 bytes.
- O Worker do S1 usa a migração aditiva `battles.sql`. O catálogo oferece o lançamento público anterior quando a API está sem cota e o próximo manifesto ainda não saiu. Conferidos o catálogo, o acesso sem login recusado pelo endpoint de combate e a seleção de 1.4.4 a partir de 1.4.3.
- 157 testes Python com os dados de desenvolvimento e 17 do Worker com SQLite em memória. O ensaio entre Python e Worker recusou um pedido de vitória após derrota e confirmou uma vitória no Teste Shinobi, avanço ao segundo andar e solicitação de gravação. Foram usados perfis temporários. Não houve partida entre PCs pela internet.
- O ZIP da publicação foi extraído pelo atualizador na instalação de desenvolvimento. O índice foi validado, as 26 dependências básicas e as 475 imagens do criador foram encontradas. O programa do desktop e o da pasta do jogo passaram em `--check`. A confirmação do instalador oficial em uma instalação limpa ainda requer teste com Windows e UAC.

## Limites para a próxima sessão

O servidor calcula os atributos adversários, emite um identificador por combate, verifica o turno e os valores finais informados e libera os prêmios básicos uma vez. A simulação, danos, itens específicos e parte da progressão ainda dependem do cliente. Uma perda da resposta após confirmar o combate no D1 pode impedir o crédito local. Priorize recuperação de recibo vinculada ao perfil, controle de repetição e testes de falha de rede antes de considerar o sistema autoritativo. O instalador traz o índice e os pacotes dos mods. A pré-carga do restante depende da disponibilidade do CDN e de espaço livre.

Trabalhe em `private-server/luna` na versão atual de `main`. A revisão anterior do GitHub era `24f0392` (1.4.2). Parte das correções de dezembro existia apenas na cópia de desenvolvimento. A integração preserva os caminhos BNO e Kaguya da 1.4.2 e recupera o roteiro da escola, prêmios, animações, eventos, regras de alvo e visuais da Zero Four.

## Reprodução em outro computador

Em um checkout limpo com Python 3.12 e Node 24, execute a partir desta pasta

```sh
node --test cloudflare/test-worker.mjs
python -B -X utf8 -m unittest discover -s offline-bootstrap -p test_cloud.py
python -B -X utf8 -m unittest discover -s offline-bootstrap -p test_updates.py -k manifest -k downgrade -k rollback -k profile -k reset
```

Os testes portáteis usam perfis sintéticos. No Windows, para a suíte de integração, use a instalação BR compatível com os catálogos e mapas, o índice verificado e o pacote de mídia. A partir de `offline-bootstrap`, rode `python -B -X utf8 run.py --check` e `python -B -X utf8 -m unittest discover -v`. Os testes que dependem de capturas privadas precisam de fixtures locais. Nunca envie perfis, tokens, banco, logs, binários do cliente ou a pasta de recursos do jogador ao Git.

## Onde está o estado

- O Worker S1 e o D1 mantêm contas, revisões, saldos, compras, salão, guildas e recibos. A presença usa a cena e o chat usa WebSocket. A conta online independe de outro jogador ligado.
- O cliente ainda executa o adaptador Flash, a simulação das batalhas e parte da progressão em Python. `accounts.py` exporta um perfil assinado. Em `cloudflare/accounts.mjs`, o S1 verifica a revisão, o saldo e, para `journey=2`, o histórico de fases e recibos. Isso ainda não comprova cada ação de combate. Preservar o histórico antigo sem cobrar de novo.
- `/v1/content` abastece preços, parâmetros de combate e terrenos. `/v1/updates` consulta GitHub Releases e, se a API falhar, verifica o manifesto do lançamento público. O instalador inclui o índice, a biblioteca BNO e Kaguya e Python. Em uma máquina limpa, o jogador precisa confirmar o assistente do fornecedor. Recursos adicionais vêm do CDN conforme o uso.

## Publicar e validar

1. Confira `VERSION`, `offline-bootstrap/updater.py`, o título em `LunaSetup.cs` e `RELEASE.md`. A publicação de uma nova versão em main aciona `.github/workflows/luna-s1-release.yml`. Windows testa, compila, verifica o EXE e testa a extração do ZIP. A etapa seguinte valida SHA-256 e publica os dois pacotes e os respectivos metadados.
2. O Worker tem implantação independente. Use a configuração privada da instância com os bindings corretos e preserve as variáveis. Aplique também a migração aditiva `cloudflare/battles.sql` antes de ativar o Worker 1.4.4. A tabela mantém o último confronto por perfil. O cliente envia HP final, o servidor valida equipe, turno, vida e uso único do recibo, sem reexecutar os golpes. A versão 1.4.3 foi publicada em 3b6f356. A versão 1.4.4 também corrige a abertura do instalador oficial pelo Windows e as cinco posições das magatamas. Confira os dois endpoints depois da publicação e compare versão, nomes, tamanhos e hashes com o GitHub.
3. Teste em Windows limpo sem Python global. Entre com duas contas de teste em máquinas distintas, valide chat, mudança de mapa, salvamento e reconexão. No segundo PC o primeiro deve estar desligado. Uma compilação verde sozinha não confirma esse fluxo.

## Próximas verificações

1. **Escola**. Teste 2031, duas lutas e o encerramento da segunda com o diálogo final interrompido. Confira a volta ao mapa, missão 10021, saldo de 80 fragmentos do Sasuke e ausência de crédito em dobro. Reabrir uma sessão antiga com as quatro condições de vitória deve recuperar a saída. A sala corresponde a 30104. Verifique AUTO e alterações manuais no cliente.
2. **Progressão**. Conferir tipo e posição de cada magatama, limites por peça e receitas de Despertar com origem dos materiais no catálogo. Comparar recompensa mostrada, entregue e retroativa. Conferir o salão F9, os sete dias, a arte de Itachi e o tamanho do banner nativo.
3. **Combate**. Confrontar ações, passivas, invocados, imunidades, efeitos e alvos nas duas equipes com o catálogo. Priorizar Kabuto, Orochimaru e o main personalizado. Validar Zero Four em Desenvolver, diálogo e onsen. Conferir chakra e rodadas até o turno 10.
4. **Hospedagem**. Migrar o restante da simulação com estado autoritativo por sessão, repetição segura de ações e testes de reconexão. Manter os dados necessários ao jogo fora da máquina do desenvolvedor. Não confundir teste do Worker com partida completa.
