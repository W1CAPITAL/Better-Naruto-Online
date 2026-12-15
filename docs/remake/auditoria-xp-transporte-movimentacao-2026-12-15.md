# Auditoria de XP, transporte, movimento e teleporte — 15/12/2026

## Resultado executivo

A captura contém evidência de várias mecânicas legítimas que ajudam a ganhar XP, encurtar deslocamentos e reduzir perdas no transporte. Elas são diferentes de alterar memória ou coordenadas no cliente:

1. **XP de personagem:** item próprio, pílulas que concedem um nível e recompensas de eventos/atividades.
2. **XP de ninjas e sistemas:** comida para XP de ninja, experiência de Myouboku, crescimento, chakra, Oito Portões e experimentos de habilidades.
3. **Deslocamento:** o cliente possui uma função oficial de Teleporte do Mapa-múndi, com usos gratuitos diários por medalha e usos por itens. A quantidade vem de parâmetros dinâmicos.
4. **Transporte:** certas missões têm navegação automática pelo link da lista de missões. Isso é auto-rota, não teleporte instantâneo nem conclusão automática.
5. **Proteção do transporte:** Licença de Transporte e Insígnia de Proteção da Aldeia da Folha são itens reais do catálogo.
6. **Velocidade:** a localização contém o texto “Aumenta a velocidade de movimento”, mas a captura não identifica o item/habilidade que ativa esse efeito. A velocidade 2× de batalha é outra função, não acelera a caminhada.
7. **Autoridade:** nível, XP, saldo, inventário e recebimento de prêmios são decididos pelo servidor. Posição é mista e speed/teleporte artificial são risco alto; não há prova de que alterar coordenadas localmente conclua uma entrega no servidor oficial.

A análise é estática sobre os pacotes/catálogos disponíveis, não um teste ao vivo de conta ou servidor.

## Proveniência e cobertura

### Arquivos analisados

| Fonte | Tamanho | Arquivos | SHA-256 |
|---|---:|---:|---|
| `BNO-Scraper-Completo.zip` | 181.095.403 bytes | 1.696 | `f42970e95e4e4c0537a47677010a476d9102287bc7635d4aa4ceea685a2d4699` |
| `BNO-Recursos-PC.zip` | 196.242.689 bytes | 1.355 | `e4230b5d874676f4b14066379caafa1eec4bbdb2c1f3ba95dda41505dedd6952` |

O ZIP chamado “Scraper Completo” não contém o jogo completo. O inventário declarado é de 57.806 caminhos e 8.344.500.149 bytes (8,34 GB), enquanto esse ZIP contém 1.696 arquivos e 180.713.829 bytes descompactados: cerca de 2,93% dos caminhos e 2,17% dos bytes declarados. O outro ZIP contém 1.355 arquivos. O pacote Scraper tem 146 identificadores de build distintos; 1.035 arquivos são de `PT_NarutoAlpha6.00Build300` e somente 25 de `PT_NarutoAlpha9.44Build300`.

### Configurações decodificadas

Os arquivos CFG são zlib-comprimidos. Os hashes abaixo distinguem o membro comprimido no ZIP do conteúdo após descompressão.

| Arquivo | Build | Bytes comprimidos | SHA-256 comprimido | SHA-256 descomprimido |
|---|---|---:|---|---|
| `config/bag/conf/CommonItemCFG.cfg` | 9.44Build300 | 113.663 | `dfa85aadd30534d74e6674a785fbd1a39675d72dfa9e3b0039a45713a9b3aec1` | `bf155ba80b318c4e956180a7203fc06c8389f15e1ffc73fff5911824f7cad7c5` |
| `config/reward/RewardItemTransferCFG.cfg` | 9.44Build300 | 214.551 | `169d231e8af4c255387ef7b80c5515919875a4cb5f3902b8404762c0e9dea0c2` | `32c60e650a03f28c0a73f95452bd57b8a272227627bd75c97fc8d653ec327213` |
| `config/activityHub/ActivityHubCFG.cfg` | 8.06Build304 | 2.620 | `1dff3a9c57571ed91a2817a9dc60a21755aed384c806192df9511825689d081b` | `bfea1317fccdf95e53373a4658c3432ee84a1393a9bf302b62dc67eec4068d1d` |
| `config/activityHub/ActivityHubDailyCFG.cfg` | 8.06Build304 | 1.364 | `4c8b8d8eec4de12c5b643a37e18f3ddfb303d2e450af4c6224e9762b48d61a16` | `564e27d9d66ba808b8769e49999c40fe308d887b5ce14f99911a1d2dab53cb62` |
| `config/task/TaskTransferCFG.cfg` | 8.49Build301 | 101.506 | `68b4fa93b4d45edcf6792d22da0b4e86bb57faba6ab14261bd8e944467e26343` | `6b5e15980ca908440ab694545e00bb6094cd13c83ce62293a99acc30b958dc10` |
| `config/i18n/TranslatedKeyCFG.cfg` | 9.43Build300 | 500.198 | `c5dca5662fb5b793d7ec3626960c7d9f6b44a3d2d1e3484955d96b307e3f56da` | `759fdeb87a6d7c3ce8fa2cd26ade7ad489bc1d5733d9e6bdbdd27a35ca90130e` |

**Cuidado com versão:** as tabelas de itens, atividades, missões e textos vêm de builds diferentes. Elas provam que as mecânicas existem nessas fontes, mas não estabelecem que todos os valores, requisitos ou eventos continuam iguais no servidor BR atual.

## XP: itens e sistemas identificados

### XP do personagem principal

| ID | Item | Efeito descrito |
|---|---|---|
| `11400005` | Experiência da Personagem Principal | Item de experiência usado nas tabelas de recompensa. |
| `18190001` | Pílula de nível básica | Preenche a barra de XP e sobe 1 nível; utilizável nos níveis 10–59. |
| `18190002` | Pílula de nível média | Preenche a barra de XP e sobe 1 nível; utilizável nos níveis 10–79. |
| `18190003` | Pílula de nível avançada | Preenche a barra de XP e sobe 1 nível; utilizável nos níveis 10–99. |
| `10800074` | Pílula de Experiência | O catálogo registra o item, mas a descrição/efeito não foi recuperado na entrada disponível. |

As pílulas de nível são itens reais descritos em `CommonItemCFG.cfg`; não são uma instrução para editar o nível localmente. O uso, a posse, o intervalo permitido e a concessão do nível precisam ser confirmados pelo servidor.

### XP de ninjas e outras progressões

| ID | Item/sistema | Efeito descrito |
|---|---|---|
| `10190318` | Comida | Aumenta a experiência dos ninjas. |
| `11700006` | Experiência dos Ninjas | Entrada de item presente no catálogo; descrição adicional não recuperada. |
| `10190618` | Experiência do Monte Myouboku | Usada no treino do Kata do Sapo para aumentar a força. |
| `10190746` | Presente de 100 de Experiência do Monte Myouboku | Presente de experiência Myouboku. |
| `10198134` | Experiência de crescimento | Necessária para elevar o Pergaminho de Crescimento. |
| `10800059` | Pílula de Prática dos Oito Portões | Concede 1.000 pontos de Prática dos Oito Portões. |
| `10190259` | Elixir | Consumido em experiências/práticas de habilidades de ninjas comuns. |
| `10190262` | Elixir de Proteção Avançado | Consumido em experiências/práticas de habilidades de ninjas fortes. |
| `10190028` | Medalha de Teste VIP | Concede experiência de Medalha Chuunin por 10 dias. |

### Experiência de chakra

A tabela contém cordas de chakra para cinco elementos e chakra geral. Cada família tem três qualidades:

- Comum: 5 pontos de experiência.
- Boa: 25 pontos de experiência.
- Ótima: 50 pontos de experiência.

IDs:
- Fogo: `10190583`–`10190585`.
- Relâmpago: `10190586`–`10190588`.
- Água: `10190589`–`10190591`.
- Vento: `10190592`–`10190594`.
- Terra: `10190595`–`10190597`.
- Geral: `10190598`–`10190600`.

Esses pontos pertencem à progressão de chakra, não à barra de nível do personagem.

## Fontes de XP encontradas em atividades

Os dois arquivos ActivityHub são do build 8.06Build304.

### Atividades diárias

| Atividade | Condição indicada | Recompensa relevante |
|---|---|---|
| Sala da Abundância | Nível ≥23 | A tabela lista 4 Comidas (`10190318`), que aumentam XP dos ninjas. O Teste de Experiência aparece às terças, quintas, sábados e domingos; o Teste Recompensado aparece às segundas, quartas, sextas e domingos. |
| Missões de Captura | Nível ≥55; até 5 prêmios/dia | 4 itens de XP do personagem (`11400005`) e 5 mapas do tesouro. |
| Exame Ninja | Nível ≥35; 10 perguntas | 1 item de XP do personagem (`11400005`) e 4 Selos da Lua. |
| Chegada do Campeão | Nível ≥39; 6 prêmios/semana | Selos da Lua, Medalhas da Guilda e Tecido Bom; não há XP do personagem na lista de recompensa desta tabela. |

### Atividades do hub

| Atividade | Recompensa de XP do personagem na tabela |
|---|---|
| Invasão da Nove Caudas | 4 itens `11400005`, além de Ryos e Selos do Sol. |
| Perguntas Miau Miau | 2 itens `11400005`, além de Ryos e Selos do Sol. |
| Transporte e Saque | A lista exibe Contribuição da Guilda, Ryos e Cupons; não aparece item de XP do personagem nesta tabela antiga. |

A descrição do Transporte e Saque exige guilda, diz que a atividade é diária, que o transporte pode sofrer saques e que se pode pedir reforço a membros da guilda. Não confundir ausência de XP nessa tabela 8.06 com ausência de XP em qualquer missão/versão.

### Missões e XP

O schema de `TaskTransferCFG.cfg` contém campos `rewardExp`, `rewardMoney`, `rewardTicket`, `rewardByRobber`, `rewardBySupport`, `autoReceive`, `autoFinish`, `canImmediatelyFinish` e `receiveDeductYuanbao`.

Isso prova que o cliente possui campos para XP/dinheiro, recompensas por saque/apoio, recebimento automático e condições de finalização imediata ou dedução de Yuanbao. **Não prova** que uma missão de transporte específica permita conclusão instantânea gratuita. Os valores por registro não foram decodificados nesta rodada; não inventar quantidades de XP ou custos.

### Bônus, recuperação e amizade

A tabela de tradução 9.43 contém textos para:
- XP em dobro em Missões Diárias, no Baú de Atividade e em raids de fases.
- Bônus de 20%, 50% e 100% de XP ao completar fases, em diferentes textos/benefícios.
- Recuperar XP perdido de missões diárias, missões de recompensa, Baú de Atividade, Treino Diário e Treino Semanal, com gasto de moeda.
- Recuperar experiência usando Ryos em uma das telas.
- Experiência de amizade obtida por regar, enviar amigos, combate em grupo e envio de presentes; amizade nível 5 ou superior pode dar prêmio adicional em fase de grupo.
- Tesouro de Experiência: textos dizem que abre no nível 30 e restringem a entrada quando o nível do jogador ultrapassa o nível da fase.

São textos localizados do cliente. Não foram associados a todos os handlers/condições e não provam que cada bônus ou recuperação esteja ativo hoje no BR.

Há também textos de “Acelerar Prática” e de aceleração que gasta cupons/lingotes e concede pontos de experiência. O contexto sugere progressões/práticas internas, não aumento de velocidade de caminhada. O alvo exato e os custos não foram identificados.

## Transporte, saque e itens úteis

### Itens

| ID | Item | Uso descrito |
|---|---|---|
| `10190196` | Licença de Transporte | Cada licença permite retirar uma missão de transporte SS. |
| `13500002` | Insígnia de Proteção da Aldeia da Folha | A descrição diz que se obtém 1 ao perder um transporte por saque (máximo 1/dia). Ao escolher “Escolta de Segurança” e gastar 1 insígnia, se o transporte for saqueado não há perdas. |

### Recompensa atual documentada em dezembro de 2026

O anúncio oficial de manutenção de 10/12/2026 informa que, durante o evento **Recrutamento de Ninjas Limitados (10–16/12)**, completar fases de história/elite, missões de captura ou transporte concede Chaves do Baú, até 10 por dia. As chaves abrem baús, geram pontos e esses pontos podem ser trocados por fragmentos de ninjas e outros itens. É uma fonte temporária de recompensa ligada ao transporte, não XP direto.

### Auto-rota versus teleporte

O arquivo `TaskTransferCFG.cfg` (8.49Build301) contém oito missões de escolta cujo texto instrui o jogador a clicar no link da lista de missões para ir automaticamente ao destino:
- `600014` — País das Ondas.
- `600042` — Cidade Tanzaku.
- `600074` — Aldeia da Chuva.
- `600101` — Barreira dos Cinco Selos.
- `600131` — Deserto do País do Vento.
- `600166` — Templo do Fogo.
- `600216` — Norte da Aldeia da Areia.
- `600246` — Litoral da Aldeia da Chuva.

Isso é **navegação automática até o destino** usando a mecânica do cliente, não teleporte instantâneo e não conclusão automática da missão.

### Teleporte oficial do Mapa-múndi

A tabela de tradução 9.43 contém:
- “Teleporte do Mapa-múndi” e “Ativar a função de teleporte no mapa-múndi”.
- Texto dizendo que o teleporte pode ser feito gastando os itens correspondentes.
- Textos para Medalha Jounin, Chuunin e Genin com usos gratuitos por dia e usos adicionais por itens.

Os valores aparecem como parâmetros (`%1`, `%2`), portanto a quantidade de usos depende de valores dinâmicos. A captura não revela a cota exata nem os itens consumidos. Há também uma mensagem genérica “Transporte sendo realizado, não se pode realizar esta ação”; ela sugere restrições durante um transporte ativo, mas não foi possível provar que essa mensagem se refere especificamente ao teleporte do Mapa-múndi.

## Velocidade de movimento versus velocidade de batalha

A localização 9.43 contém o texto “Aumenta a velocidade de movimento”, mas não encontramos o item, habilidade, buff ou handler que o aciona no pacote disponível. Estado: **indício sem vínculo confirmado**.

A mesma tabela contém “Clique para trocar para a velocidade de jogo dupla”, além de mensagens que proíbem acelerar determinadas batalhas. Isso é velocidade de reprodução/combate, não velocidade de caminhada no mapa.

Não há evidência de que alterar velocidade por memória, relógio local ou coordenadas faça o servidor oficial aceitar uma entrega antecipada. Não foi executado speedhack, teleporte artificial, injeção de pacotes ou teste de exploração.

## O que já existe no BNO, mas é apenas local

- `play/windows/bno/training.py`: treino offline com velocidade 1×/2×/3×, teleporte por clique direito no mapa de treino, XP/moedas próprios e dados locais próprios em SQLite dentro do diretório de dados do usuário.
- `local-admin/world.py`: mundo de desenvolvimento independente, banco SQLite próprio, velocidade local de 0,5× a 4× e teleporte entre três mapas de teste com validação de limites. O README declara explicitamente que não é patch do Naruto Online nem implementa seu protocolo.
- `local-admin/README.md` declara servidor HTTP somente em loopback, banco local e ausência de integração com o protocolo/conta do Naruto Online. A campanha offline `A Última Lanterna` tem estado e controles próprios.

Esses recursos não aceleram nem teleportam o personagem da conta oficial.

## O que é autoritativo e o que falta validar

O documento `docs/ARQUITETURA_AUTORITATIVA.md` estabelece:
- Nível/XP/evolução: servidor.
- Consulta e recebimento de recompensas: servidor valida.
- Saldo/moedas/inventário: servidor.
- Posição: mista; o cliente move e o servidor pode validar posição/tempo.
- Teleporte e speed artificial: risco alto, dependem da validação do servidor.

O relatório de captura PC é da tela de login; não há captura de protocolo pós-login que comprove como o servidor BR valida movimento durante transporte. Não foi testado em conta real se o teleporte do Mapa-múndi fica disponível durante transporte, se o auto-route de cada missão ainda funciona em 9.44, nem se o servidor concede XP/recompensas após cada caminho.

## Próximo lote de investigação seguro

1. Capturar, por sessão normal, as telas e respostas do cliente para Missões Diárias, Sala da Abundância, Tesouro de Experiência, Experiência do personagem, prática dos ninjas, Myouboku, Oito Portões, amizade e recuperação de XP.
2. Capturar uma missão de transporte normal e registrar somente: tela inicial, scroll, destino indicado, botão de auto-rota, uso permitido de teleporte oficial, resultado da entrega e recompensa exibida pelo servidor.
3. Comparar a mesma captura com a build 9.44 e atualizar o inventário dos recursos ausentes.
4. Decodificar os valores dos registros `TaskTransferCFG` para documentar `rewardExp`, `rewardByRobber`, `rewardBySupport` e condições de finalização.
5. Mapear a string “Aumenta a velocidade de movimento” até o buff/item/handler real.
6. Manter speed/teleporte artificial em sandbox local; não alterar conta, cliente em produção, saldo, recompensa ou regras do servidor oficial.

## Fontes oficiais e internas

- [Anúncio oficial de manutenção de 10/12/2026](https://naruto.narutowebgame.com/pt/articlelist/all/anuncio_de_manutencao_de_rotina_20261210) — evento Recrutamento de Ninjas Limitados, transporte e até 10 chaves/dia.
- [Como funciona o Transporte](https://naruto.narutowebgame.com/pt/strategy/tutorial/como-funciona-o-transporte) — guia de 2016; usar como histórico, não como regra atual.
- [Daily Missions System](https://naruto.narutowebgame.com/en/strategy/advance/daily_missions_system) — guia de 2016; XP e moedas de missões diárias.
- [Economia e progressão](../ECONOMIA_E_PROGRESSAO.md).
- [Arquitetura autoritativa](../ARQUITETURA_AUTORITATIVA.md).
- Relatório Play 11/12/2026, mantido no acervo privado da Biblioteca (não commitado no repositório).

## Estado

Auditoria estática realizada. Nenhum servidor, conta, saldo, transporte ou recompensa foi alterado. Nenhum teste de exploração foi realizado. A auditoria não cobre o catálogo inteiro: os dois ZIPs são amostras pequenas e misturam 146 builds. Os próximos itens permanecem pendentes até haver captura pós-login autorizada e dados de build coerente.
