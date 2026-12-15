# /compact — retomada BNO Windows BR

## Ponto atual · Windows 0.6.6 · 15/12/2026

Retomar a partir da main e do [checkpoint 0.6.6](checkpoint-066.md). O [Hermes Ninja](hermes-ninja-066.md) reúne scanner BR, formação, farm e medição. A matriz de protagonistas inclui a veste 13105204 e os arquivos de vila dos três. Para a próxima verificação de combate, obtenha os SWFs-base de luta pelo cache gerado numa partida BR e confira as esotéricas por ação e efeito. Os lotes anteriores permanecem registrados abaixo.

## Lote 05 • PC Brasil • 14/12/2026

A prioridade vigente é o cliente BR em português. Preservar os levantamentos estrangeiros para consulta histórica. O planejamento, os eventos e os testes usam somente referências brasileiras. As anotações abaixo registram etapas anteriores.

O código inclui a [Central BR](../../play/windows/central_br) e a correção de sombras do editor em `803665e`. O [executável de teste](https://github.com/W1CAPITAL/Better-Naruto-Online/commit/50e5fc8c0325714a708fbe2b0a019170be67121f) foi verificado no Windows. O pacote privado do projeto contém o EXE, a arte e os dois HTML que o launcher abre em Eventos. Para instalação existente, aplicar o ZIP de atualização sobre 0.6.2 com o cliente fechado. [Hashes e tamanhos](verification-br-063.json). A main e a distribuição pública foram preservadas.

Próximo lote visual — priorizar vínculos em falta da Garra das Águas. Conferir o objeto de cada técnica no XML PT, o projétil externo, o ponto de impacto e a cena da mesma variante. Reutilizar o comparador e os recortes em estudo. Validar em partida o que já foi integrado antes de promover a candidata. A [especificação de interface](launcher-ux-063.md) permanece no roteiro.

A Central cobre cupons, calendário BR, simulação condicional, progressão histórica, rotina manual e guias. As transcrições verificadas, a simulação de turnos e a integração de rotinas nativas seguem pendentes. No Android foram exercitados os testes de transporte, o portal e a reconstrução DEX. Continuam pendentes a primeira missão em aparelho, o diagnóstico do fechamento e uma nova versão APK. Medir FPS nativo, atraso, consumo e navegação em dispositivo real.

## Instrução curta para o Work

Retome o Better Naruto Online pela branch `feature/play-win-063-effects`, preservando a base `build/play-win-062`. Leia somente este arquivo, `docs/remake/asset-checkpoint-063.md`, o checkpoint privado do projeto e os módulos relevantes ao próximo item. Faça diff incremental da branch atual; não reanalise todo o histórico nem gere novamente artes existentes. Trabalhe por lacuna identificada, teste, salve e avance. Não confunda release, branch, arte conceitual, asset recortado, mapeado e integrado.

Base: main/release PC 0.5.5, Android 1.3.23; pacote privado PC 0.6.2 preparado pelo Work; branch 0.6.3 tem editor de efeitos e inventário, mas não build/release validada. Commit de inventário: 46c2cdc24cd826e55b08d7f6c8d8ed4994c85b08. Verifique alterações posteriores em vez de recomeçar.

Reutilize BNO-Play-0.6.2-Natal-PC.zip, BNO-Natal-0.6.2-Atualizacao.zip, BNO-Folha-0.6.2.html, BNO-Projetos-0.6.1.zip, BNO-Remake-Inventory.zip, capturas PC/Android e ferramentas OSSIA/Kaguya da Biblioteca. O acervo de artes privadas fica no projeto; não publique binários proprietários, credenciais ou sessões. O catálogo tem 57.806 caminhos e 8,34 GB declarados, não baixados integralmente. O relato anterior da 0.6.2 indica 53 panoramas, 3 sedes, 15 missões mapeadas nos primeiros capítulos, 89 IDs de fundos/13 artes, 164 poses novas, 39 IDs de atores, 63 testes e 463 recursos aplicados/restaurados. Esses números são históricos, não evidência de novos testes na 0.6.3.

Prioridade P0: recuperar pacotes e validar build; medir gargalos, corrigir travamentos e regressões; manter login, mapa, primeira missão e luta funcionais. P1: mapear e integrar os assets existentes, por versão/ID/ação/hash, com fallback e restauração. P2: auditar todas as telas, NPCs, missões, modos e eventos e implementar painel de rotina com auto/2× nativos quando disponíveis e permitidos. P3: produzir só lacunas restantes, expandir remake, testar Windows/Android e publicar apenas versões verificadas. Manter tema e recursos compatíveis ativos por padrão, respeitando opt-out e desempenho.

## Diagnóstico técnico e pendências do remake

- O fluxo atual de `automatic.py` prepara o cache antes de abrir o jogo; recursos baixados depois são tratados na abertura seguinte. Não é um resolvedor integral em tempo real. O limite de tamanho do cache e as dimensões originais impedem declarar texturas 4K nativas.
- `panorama.py` exige grade completa e conserva MapInfo/configuração original. Isso não confirma alinhamento entre arte e colisões. Validar portas, caminhos, pontes, objetos, oclusão, minimapa, NPCs e portais em cada mapa; não alterar colisão/posição do servidor.
- `festival.py` reutiliza bancos de 2/4/8/12 poses, com associação genérica de ações; pode deixar frames antigos e não é reconstrução de todas as habilidades. Corrigir ações congeladas, sprites compartilhados, efeitos sobrepostos e pivôs. Usar sequência específica por ação MME; preservar timing, camada, âncora, áudio e lógica.
- `cosmetics.py`, `motion.py`, `wardrobe.py`, `action_editor.py` e `effect_atlas.py`: aproveitar pipeline e testes existentes. Priorizar recorte de PNGs, alfa, margens, consistência de escala, movimentos/direções, efeitos separados, vínculo real e testes de rollback.
- Elenco: cinco principais (Lâmina das Trevas, Olho das Chamas, Dançarina dos Ventos, Garra das Águas e Punho de Pedra), todos os ninjas/variantes, NPCs, inimigos, invocações, criaturas, vestes, retratos. Garra Kazemaru: identidade original e jutsus de água/cura/veneno; não vento. Os seis prioritários do pacote são Boruto/Mitsuki/Sarada (substituições visuais dos modelos iniciais), Madara Edo, Sasuke Rinnegan e Naruto Seis Caminhos. As pranchas de Naruto, lobo, NPCs, ícones e eventos já existem; não repetir. Completar ciclos de movimento, animação individual, ataques, perseguições, esotéricas, cutscenes, efeitos positivos/negativos. Não usar uma única pose em todos os quadros.
- Interface: refazer HUD, força, nível, HP/vida, chakra, saúde/energia, retratos, mochila, equipamentos, itens, botões e estados, ícones, lojas, recrutamento, baús, eventos, Ilusão Infinita, Luta pelo Pódio e Fukurokumaru. Conservar valores reais, hitboxes, ações, texto dinâmico, acessibilidade e tooltips; nunca achatar o layout conceitual com números fictícios como tela funcional.
- Cutscenes: preservar áudio/duração/eventos originais, melhorar arte e sincronismo, sem simplesmente acelerar o áudio. Corrigir aparição de fundo antigo durante habilidades. As substituições de barreira e efeitos devem corresponder ao ID de destino.
- Otimização: `video/display.cpp`, `video/passes.hlsl`, `video/cadence.h`, `bno/presentation.py` e `bno/automatic.py`. Medir primeiro cliente direto, BNO sem filtros, nitidez, upscale e interpolação separadamente. Registrar FPS fonte/saída/gerados, frame time P50/P95/P99, CPU/RAM/GPU/VRAM, loading, latência de entrada e travamentos. Comparar mesma cena/resolução. Priorizar 60 FPS estáveis quando hardware permite; reduzir carga em PCs de 8 GB e GPU fraca. Evitar múltiplas cópias de quadros, reprocessamento de cache e leitura de ZIP por frame; usar cache LRU de texturas com orçamento, atlas e mipmaps quando o formato permitir, pré-carregamento limitado, workers fora da UI, filas limitadas, resolução adaptativa e redução seletiva de VFX. Não aplicar brilho global sobre personagens. Mantenha fallback direto e valide áudio e coordenadas. 4K interno/FSR não é textura 4K nativa; interpolação não aumenta FPS de simulação.
- O README atual documenta proteção contra sobrecarga (pausa FG e desligamento de filtros); aperfeiçoar com benchmark, sem remover salvaguardas. F7/F8/F9 são pausa/retomada de vídeo; F8 2×/3× **não** é o 2× oficial da luta. O modo offline A última lanterna tem velocidade própria. Não misturar os três sistemas.
- CI: rodar `python -m unittest discover -s tests -v`, `python tests/smoke.py`, build Windows conforme README, teste BnoDisplay --window-test, teste real da primeira missão e combate, validação Android. Registrar versão, comando, resultado, hash, artefatos e falhas. Só publicar main/release após validação.

## Mapa inicial de sistemas do jogo — funções e requisitos de auditoria

Legenda: D = documentado publicamente (pode ser histórico); E = evidência estática no cliente, não comportamento confirmado; V = verificar na versão/conta real. Não assumir que cada recurso esteja liberado em todo servidor ou nível. A lista é uma matriz inicial, não inventário completo de IDs e telas.

| Família | Função | O que levantar no cliente e no painel de rotina | Evidência |
|---|---|---|---|
| HUD, personagem e atributos | Perfil, força, nível/XP, HP, chakra, energia, moedas, buffs | Distinguir HP de saúde/energia, tooltip, valor dinâmico, condições e atualização | D/E/V |
| Formação, ninjas e talentos | Compor equipe, posições, habilidades, combos, invocação e esotéricas | Catálogo de ninjas/variantes, habilidades reais, custo, pré-requisitos e configuração | D/E/V |
| Mochila, itens e equipamentos | Inventário, materiais, fragmentos, equipamentos, consumíveis, pacotes | Capacidade, filtros, raridade, quantidades, efeitos, expiração e confirmação de uso | E/V |
| Progressão | Nível, estrelas, despertar, evolução, humor, descoberta/teste de habilidades, vestes | Disponibilidade, materiais, limites, consequência de mudanças | D/E/V |
| Sistemas de força | Refino, polimento, amuletos, magatamas/pedras, ajuda ninja, artefatos, Monte Myoboku, caverna, estratégia, pergaminhos, cinco chakras | Ver quais sistemas e subtelas existem na versão; custos, requisitos e recursos | D parcial/V |
| História e fases | Campanha principal, fases da história, elite, repetição/raid nativa | Registrar capítulos, fases, pré-requisitos, consumo de energia, recompensas, objetivos e botão de conclusão | D/V |
| Missões secundárias e NPCs | Diálogos, aceitar/entregar, conversar, procurar, coletar, derrotar, transportar, missões de recompensa/captura | Inventário de NPC por mapa, ID, nome, diálogo, condição, destino, rota e resultado. Não inventar lista de missões | D parcial/V |
| Navegação e transporte | Mapa-múndi, minimapa, vilas, portais, rotas, autodeslocamento nativo | Coordenadas/caminhos permitidos, interação, entrada/saída, bloqueios visuais e colisão; sem teleporte artificial | D/V |
| Diárias e check-in | Objetivos recorrentes, progresso, resgates, bônus de login | Reset e limites do servidor, elegibilidade, dependências e prêmio; não fixar horários antigos | D/V |
| Guilda | Doações, contribuição, habilidades, loja, roleta, invocações, gestão, missões | Moeda/custo, teto, permissões, prévia e confirmação, histórico. Doação automática só se autorizada e suportada | D/V |
| Transporte/escolta/saque | Missão de transporte da guilda, deslocamento, equipe e recompensa; variantes PvP | Horário, grupo, condição, rota, tentativas, perigo de PvP e resultado; não automatizar saque competitivo sem permissão | D/V |
| Sobrevivência, Sala da Abundância, Teste Shinobi | Desafios PvE para recursos e progressão | Tentativas, fases, desbloqueios, dificuldades, varredura/recompensa nativa | D/V |
| Arena, Luta pelo Pódio, Batalha dos Sábios | Combates competitivos, formação, ranking | Distinguir PvP e PvE; disponibilidade, elegibilidade, horário, participação e resultados | D/V |
| Grande Guerra Ninja, Boss Mundial, fases de grupo | Atividades de guilda, coletivas ou de chefe | Inscrição, equipe, janelas, tentativas, prêmios, permissões | D/V |
| Ilusão Infinita, Chegada do Campeão | Desafios especializados e recompensas | Testes, dificuldades, regras, ranking, limite de dano/turnos e tentativas conforme modo | D/V |
| Loja e recrutamento/baús | Itens, trocas, recursos e ninjas/fragmentos | Tipos de baú, sorteio grátis, preços, quantidade e limites; não gastar automaticamente por padrão | D/E/V |
| Eventos limitados e Fukurokumaru | Missões, pontos, troca de prêmios, roletas, consumo, recarga, ranking | Janela por servidor, moeda/recurso do evento, custo, objetivos, limites, loja, histórico, prêmio e restrições | D/E/V |
| Correio, social e recompensas | Mensagens, amigos, equipes, ranking, notificações, resgates | Anexos, disponibilidade, expiração, permissões; proteger dados de terceiros | E/V |
| Combate | Ataque, perseguição, esotérica, passiva, buffs/debuffs, automático e 2× | Separar controles nativos de FPS/reprodução BNO; confirmar estado inicial, restrições por modo, término e vitória/derrota | D parcial/V |
| Configuração e diagnóstico | Preferências do jogo, som, gráficos, logs, conexão e recuperação | Testar persistência, modo janela/tela cheia, reconexão, sem guardar credenciais | Código/V |

### Eventos publicados para a semana de 10 a 16/12/2026 (alguns até 23/12)

Anúncio oficial de 09/12 referente à atualização de 10/12 lista 19 eventos: Carteira do Naruto; Refino Limitado; Acúmulo de Refino; Caça-níqueis Louco; Gratidão do Fukurokumaru; Sete Dias de Férias; Loja Limitada de Pontos; Festival das Flores de Cerejeira; Super Festa; Recarga e Compra Limitadas; Grande Festa; Festa do Girassol; Grande Roleta de Celebração; Treino de Jutsus; Pesca Divertida; Pesca de Peixes-dourados; Teste dos Campeões; Teste de Habilidade Ninja; Recrutamento de Ninjas Limitados. Classificar cada um em missão/atividade, sorteio, troca, ranking, consumo, recarga ou híbrido. O anúncio indica que as regras exibidas no jogo prevalecem; não fixar nomes, datas, custos, prêmios ou disponibilidade no código. A nova fase limitada é Guerra do Amor, e Han [Ano Novo] foi anunciado como novo ninja. Não iniciar recargas, sorteios pagos ou compras sem autorização.

## Assistente de rotina — requisito funcional, não implementação existente

Criar um botão **Rotina automática** com configuração por perfil/servidor, progresso por atividade, seleção e pausa. O objetivo é consolidar tudo que o jogador precisa fazer, incluindo missões principais/secundárias, diárias, check-in, doação da guilda, transporte, eventos, PvE, resgates, lojas, recrutamento e batalhas.

No servidor oficial, limitar execução a mecanismos oficialmente disponibilizados e permitidos; confirmar regras do serviço antes de qualquer automação externa. Onde não houver permissão, oferecer checklist, navegação assistida, lembrete e confirmação manual; executar automação integral somente em campanha offline/ambiente autorizado. Não usar protocolos privados, injeção, alteração de memória, comandos forjados, bypass de verificação, manipulação de estado do servidor ou combate injusto. Não tratar a presença de macros no checkpoint 0.4.0 como autorização ou como módulo presente no Play atual.

- **Auto e 2×**: preferências independentes, ligadas por padrão quando o controle nativo existir e for permitido; verificar estado real ao entrar em cada batalha, não alternar cegamente; não simular velocidade pela rede, relógio ou F8 do BNO. Deixar opção desligar e retomar manualmente.
- Fila: detectar disponibilidade real, pré-requisitos, reset, horário, tentativas, energia, custo e dependências; priorizar eventos que vencem e tarefas gratuitas; evitar duplicar objetivos que contam para vários eventos. Exibir disponível, concluído, bloqueado, requer ação, falhou. Revalidar resultado e parar diante de estado desconhecido.
- Guilda e transporte: configurar teto de doação, moeda e reservas; doação/uso de itens e custos exigem autorização específica; sem gasto de cupons/lingotes por padrão. Considerar equipe e horário do servidor; manter PvP sob controle do jogador.
- Guardar progresso local, logs sem credenciais, resultado confirmado e tolerância a desconexão; botão de emergência e cancelamento; não repetir ação financeira se o resultado não estiver confirmado.
- Separar adapters de modos, regras de elegibilidade e painel visual; fazer teste unitário e testes de fluxo em offline antes de habilitar controles permitidos online. A matriz deve ser expandida a partir de observação autorizada, não de tentativa de comandos privados.

### Registro a produzir por tela/atividade

ID estável, nome PT, categoria, versão/servidor, aba/caminho, descrição, NPC/mapa, pré-requisitos, objetivo, limites/reset, custo/moeda, recompensa, controles nativos, dependências, evidência, status de arte, status de automação (nativa/permitida, assistida, offline, desconhecida), teste e última revisão. Salvar em JSON/CSV incremental, sem segredos. Auditar telas reais pós-login, registrar capturas sanitizadas e classificar observado/documentado/inferido/desconhecido. `events.json` do repo é registro HTTP de captura, não calendário de eventos do jogo. O catálogo é de arquivos, não inventário funcional. Captura de gameplay e lista completa de NPCs/missões ainda faltam; não declarar auditoria exaustiva.

## Fontes e arquivos

- `play/windows/README.md`, `docs/STATUS_DO_PROJETO.md`, `docs/ARQUITETURA_AUTORITATIVA.md`, `docs/ECONOMIA_E_PROGRESSAO.md`, `docs/remake/asset-checkpoint-063.md`.
- Site PT: https://naruto.narutowebgame.com/pt/
- Tutorial: https://naruto.narutowebgame.com/pt/strategy/tutorial
- Guias básicos: https://naruto.narutowebgame.com/pt/strategy/tutorial/guias_basicas_de_naruto_online
- Transporte (histórico): https://naruto.narutowebgame.com/pt/strategy/tutorial/como-funciona-o-transporte
- Diárias (guia histórico EN): https://naruto.narutowebgame.com/en/strategy/advance/daily_missions_system
- Guilda (guia comunitário histórico): https://forum-narutopt.narutowebgame.com/page/show-post-30660-1.html?read_only=42834361606951748
- Invocações da guilda: https://naruto.narutowebgame.com/pt/articlelist/all/invocacoes_da_guilda
- Ilusão Infinita: https://forum-narutopt.narutowebgame.com/page/show-post-57305-1.html?read_only=45499023927600392
- Atualização de 10/12/2026: https://naruto.narutowebgame.com/pt/articlelist/all/anuncio_de_manutencao_de_rotina_20261210

**Entrega por rodada:** código/asset validado ou lacuna concreta resolvida, atualizar manifesto/checkpoint, não gerar relatório repetitivo. Se ambiente, cache ou jogo real estiver inacessível, registrar bloqueio e continuar o que for possível sem inventar integração, testes ou cobertura total.


## Adendo de conhecimento (14/12/2026)

Para progressão, eventos, dicas, formação e central de rotina, consulte **[Base de conhecimento](knowledge-base-063.md)** e **[dados referenciais JSON](knowledge-reference-063.json)**. Inclui todos os níveis de desbloqueio enviados, tabelas históricas legíveis, referência da Câmara do Tesouro (85 itens), Oito Portões, Ferramentas Ninja e Cinco Elementos, fontes comunitárias e correção da Carteira oficial de 10/12/2026. Não tratar dados históricos como regras ativas. As dez imagens originais, a planilha histórica e a transcrição estão no projeto privado. Não gastar tokens repetindo a pesquisa; atualizar somente informações divergentes ou novas, consultando a versão real do jogo. Manter todas as prioridades técnicas e de remake já descritas.


## Adendo de farm, regiões e fontes audiovisuais (14/12/2026)

Ler [farm-regions-063.md](farm-regions-063.md) e [farm-regions-reference-063.json](farm-regions-reference-063.json) para qualquer tarefa de farm, metas, progressão, eventos, regionalização, dicas e rotina. Preserva toda a lista do usuário e corrige contas sem inventar garantias; inclui estimativas comunitárias, fontes oficiais, diferenças BR/EN/DE/ES e índice de vídeos Smy/DoctoR. Legendas ainda não acessadas; FR/PL/CN pendentes de verificação. Acrescenta calendário por idade/versão do servidor, fontes de renda únicas/recorrentes/variáveis, controle de custos e duplicação, recomendações e testes. Não sobrescrever requisitos visuais ou refazer trabalho; executar em lotes e consultar apenas o necessário.


## Redesign do launcher e overlay

Consultar [launcher-ux-063.md](launcher-ux-063.md) para remodelar o launcher, oito abas existentes, central ninja, desempenho, barra F6–F11, perfis e metas de FPS, layout, mapeamento de handlers e testes. Base 0.6.3 mais recente; preservar as funções existentes, diferenciar propostas, evitar controles decorativos e manter o jogo leve. Não tratar o protótipo como implementação.


## Plano mestre de execução Astra — BR

Entrada única: [execution-master-063.md](execution-master-063.md) e [execution-backlog-063.json](execution-backlog-063.json). 28 tarefas com IDs, dependências, arquivos, entregáveis e critérios de aceite. Preservar o lote 05 e o leitor BR publicado em 6e61b7f; reconciliar branches antes de gerar pacote. Inclui reaproveitamento W1/W2, desempenho, arte, UX, Central BR, rotina autorizada, Android, testes e distribuição. Página: https://chatgpt.com/space/page_48901541090c819188ba1c4e57efda7a. Documento de planejamento; não é implementação nem validação nova. Atualizar evidências e próxima tarefa a cada lote, sem repetir pesquisa ou arte.


## Hermes Ninja 0.6.5

Consultar [Hermes Ninja](hermes-ninja-065.md). Integração inicial no launcher Central BR, diagnóstico local e histórico SQLite, testes focados em branch feature/hermes-ninja-065. Preservar o código e ampliar por lacunas após CI e smoke Windows; não confundir com release ou monitoramento remoto implementado.
