# Farm de cupons, inteligência regional e fontes audiovisuais — BNO 0.6.3

14/12/2026. Complemento incremental ao compact e à base de conhecimento existentes. Não é motor implementado, nem autorização para automação proibida. Dados numéricos referenciais em `farm-regions-reference-063.json`. O JSON diferencia observação, estimativa, cálculo e regra a confirmar.

## 1. Farm enviado pelo usuário — preservar e reconciliar

| Fonte | Fórmula enviada | Valor enviado | Aritmética | Condição |
|---|---|---:|---:|---|
| Mensal pequeno | 300 + 50×30 | 1800 | 1800 | benefício pago; distinguir preço de prêmio inicial |
| Mensal grande | 600 + 100×30 | 3600 | 3600 | benefício pago; elegibilidade e acumulação a verificar |
| Invocação da guilda | 80×2×4 | 640 | 640 | guilda, agenda, participação e recompensa |
| Martelinho | 20×30 | 1050 | 600 | evento rotativo; +50 por gasto de 10 informado, mas não confirmado nem somado |
| Medalha | 20×30 + 4×20 | 680 | 680 | benefício pago; condição a verificar |
| Saque | 50×30 | 1500 | 1500 | resultado competitivo condicionado; sem execução autônoma |
| Jardim nível 6 | 13×30 | 390 | 390 | nível/rendimento a verificar |
| Ilusão Infinita | 600×4 | 2500 | 2400 | ranking variável, três abas na referência histórica |
| Festival dos Ninjas | 100 | 100 | 100 | evento rotativo; verificar sobreposição com Martelinho |
| Check-in | 250 | 250 | 250 | condicionado aos dias de presença |
| Launcher | 100×4 | 400 | 400 | elegibilidade semanal |
| Lanterna | 40×7 | 280 | 280 | evento rotativo |
| Sagração da Primavera | 100 | 100 | 100 | nome/edição e regras a verificar |
| Prêmio online | 10×30 | 300 | 300 | tempo online elegível |
| Treino de Jutsu | 20×7 | 140 | 140 | evento rotativo; anúncio de 10/12 lista 30 cupons entre prêmios, frequência a confirmar |

Somatório das parcelas informadas: 13730; corrigindo as duas multiplicações: 13180. Os totais fornecidos 14830/8750 (free) não fecham com as parcelas. Excluindo apenas mensal pequeno/grande e medalha: 7650 pelas parcelas escritas ou 7100 com multiplicações corrigidas. Isso NÃO é piso free: participação, ranking, rotação, custos e dupla contagem ainda precisam ser resolvidos. O texto também menciona a opção de gastar 10 para mais 50 no Martelinho, não comprovada nesta sessão. Não somar ao cenário base.

Extras citados: prêmio de recarga, Tesouro da Sorte, ovos dourados; variáveis: roleta da guilda, colheita de temporada, Cúpula, Câmara do Tesouro Sennin, Miau Miau quando acertar. Não confundir câmara de compras com evento Sennin. Preservar a evidência original.

## 2. Referências de renda e planejamento

- [Guia de Cupons Fixos do fórum PT](https://forum-narutopt.narutowebgame.com/page/show-post-54164-1.html), postagem principal datada de 06/01/2025, com respostas antigas: check-in, tempo online, launcher, transporte/saque, Jardim (amizade e árvore), Martelinho, férias, treino de jutsus, lanterna, Ajuda Ninja, invocação/roleta da guilda, sobrevivência, temporada, quiz, câmara Sennin, tabuleiro, Ilusão e Cúpula. Amizade gera recompensas únicas por marcos, não receita mensal perpétua. O guia menciona 80 cupons por duas escoltas SS concluídas, mais 50 por saque SS bem-sucedido. Não tratar vitória ou saque como garantido. Horário e valores atuais a confirmar.
- [NarutoWiki: Cupons Todo Mês](https://narutowiki.com.br/m%C3%AAs), página recuperada em 14/12/2026: estima 12368 base e 3100 variáveis para 28 dias. Com benefícios pagos estima 17468/20568; com Carteira 57168/60268. São projeções comunitárias, apesar do rótulo de garantia da página. Há inconsistências na lanterna (50/dia vs 280) e treino (20/semana vs 140); não importar regras nem usar como valor prometido. Ilusão e eventos dependem de disponibilidade/ranking. O JSON conserva os subtotais para conciliação, não para execução.
- [Guia Ilusão Infinita](https://forum-narutopt.narutowebgame.com/page/show-post-54270-1.html), 19/07/2022: três testes especializados em perseguição, esotérica e ataque comum; nível 52 para todas as abas, desafios/raids, limite de turnos, energia e recompensas por ranking de cada aba. A tabela histórica está no JSON. Verificar versão atual. Planejador de formação deve considerar habilidades reais, crescimento por turno, frequência de ações, suporte, controle adversário, chakra, sobrevivência, clones e disponibilidade de ninjas. Não recomendar gastar recursos em ninja só pelo retorno teórico de ranking.
- [WPG Project](https://wpgproject.com/naruto/eventos): comparação de eventos e rotação comunitária de quatro semanas. Unidade interna PF=250 cupons é convenção do projeto, não preço oficial. Usar como comparação de hipóteses, não copiar base privada.
- [Nota BR 10/12/2026](https://naruto.narutowebgame.com/pt/articlelist/notice/anuncio_de_manutencao_de_rotina_20261210): Carteira confirmada por anúncio: 39700 cupons somando quatro carteiras e todos os resgates por 15500 lingotes. Treino de Jutsus lista 30 cupons entre prêmios desta edição; frequência de recebimento requer confirmação. [Fórum da mesma semana](https://forum-narutopt.narutowebgame.com/page/show-post-57984-1.html?read_only=45621666662035442) acrescenta detalhes de idade do servidor; conferir cada evento no cliente.
- [Nota anterior 03/12](https://naruto.narutowebgame.com/pt/articlelist/all/anuncio_de_manutencao_de_rotina_20261203) e [26/11](https://naruto.narutowebgame.com/pt/articlelist/all/anuncio_de_manutencao_de_rotina_20261126): conservar histórico por ciclo, sem tratar eventos expirados como ativos. [Cancelamento anunciado em outubro](https://forum-narutopt.narutowebgame.com/page/show-post-57941-1.html?read_only=89231724868926377): Festival dos Ninjas/Martelinho ausente por conflito; compensação discutida não era prêmio confirmado. Novo servidor pode ter calendário exclusivo.

## 3. Perfil por região, servidor e idade

| Família | Evidência | Particularidade |
|---|---|---|
| BR/PT | https://naruto.narutowebgame.com/pt/articlelist/notice/anuncio_de_manutencao_de_rotina_20261210 | Calendário BR, eventos condicionados à abertura/fusão e à versão. |
| Global EN | https://forum-narutoen.narutowebgame.com/page/show-post-58734-1.html?sort=desc | UK, HK, NY, LA possuem relógios e janelas de manutenção próprias. [Fusão 08/12](https://naruto.narutowebgame.com/articlelist/all/server_merge_updates_december_8th781084932636645897253927107467102836). |
| DE | https://forum-narutode.narutowebgame.com/page/search-thread?data=Aktionen | Nota de 10/12 anuncia mudanças de Might Dai e efeito de Névoa além de Han Ano Novo; não equivalentes à nota BR. Faixas de Carteira DE de 24/09 também diferem. |
| ES | https://naruto.narutowebgame.com/es/articlelist/all/anuncio_de_la_fusion_12151077926910610447229833510163102 | Fusão programada para 15/12; ainda futura em 14/12. Validar Espanha/LATAM separadamente. |
| FR/PL/CN | https://www.pcgamingwiki.com/wiki/Naruto_Online | Referência secundária de versões existentes; disponibilidade atual, calendário, regras e conteúdo ainda não auditados. CN/Tencent não é o mesmo produto que Naruto Online Mobile. |

Schema de perfil: game_edition, publisher, region, locale, cluster, server_id, merge_group, opened_at, server_clock, timezone, build, resource_manifest_hash, level_cap, unlocked_systems, feature_flags, active_event_ids, observed_at. Não inferir servidor pela língua, não compartilhar saldos/sessões, não copiar números entre regiões. Preservar timezone do servidor e mudanças de horário; timestamps UTC para armazenamento. Regras por vigência, versão, idioma, servidor e idade do servidor. Resolver aliases de nomes locais por ID verificado; nenhum ID fictício.

## 4. Vídeos e guias — índice de pesquisa, não transcrições inventadas

- [Smy / @smynarutoonline](https://www.youtube.com/channel/UCot3FXnFsH25ycQHyI3ljvw): série Free 2024 e guia de início; [índice secundário](https://socialdiscovery.app/pt/youtube/channel/smy) registra vídeos de novembro de 2026, incluindo saga do zero, pedras, invocações, vestes, progressão e eventos. Usuário informa antigo nome Van Crazy; relação histórica ainda não confirmada.
- [DoctoR 424 2.0 / @docnaruto](https://www.youtube.com/channel/UCOhsSZ_NGJ-8PYoK3upycfQ): canal sobre estratégia. Vídeos identificados do DoctoR 424: [Ilusão Infinita, 13/05/2025](https://www.youtube.com/watch?v=gktsThW1QlA); [Árvore da Folha, 27/04/2024](https://www.youtube.com/watch?v=aqLbBPOiws8). Não confundir a conta 2.0 com a origem de todos os vídeos.
- [Nexus, notas do cliente](https://www.narutoonlinenexus.com/patch-notes), 07/12/2026: referência comunitária de cliente multirregional, não autorização para copiar código ou distribuir assets; observar ideias de UX, performance e acessibilidade, validar independentemente.

Metadados, títulos e descrições foram consultados; áudio e legendas integrais não estavam disponíveis. Próximo Work: quando autorizado e acessível, obter legendas pelas funções oficiais; indexar vídeo, data, capítulo, timestamp, região, versão, tema, evidência visual, dica resumida em texto próprio, condições e contradições. Não publicar transcrições integrais de terceiros; não inventar frases/timestamps; não misturar opinião, conta de exemplo ou promoção com regra do jogo. Priorizar vídeos recentes sobre conta free, servidor novo, rotinas, farm, eventos, força, Ilusão, formação e interfaces; atualizar apenas novidades relevantes. Preservar todo material original já arquivado.

## 5. Implementação — integração de conhecimento no aplicativo

A. Painel **Farm e metas**: calendário de 7/28/30/31 dias configurável, objetivos gratuitos/benefícios pagos separados, receita bruta, custos em cada moeda, saldo líquido por moeda, fontes únicas vs recorrentes, metas (ninja/força/materiais), progresso confirmado, projeção conservadora e cenário variável. Exigir frequência/quantidade/eligibilidade evidenciadas; se faltarem, estado desconhecido, não zero nem valor garantido. Guardar histórico de resgate e evitar contar duas vezes prêmios ligados ao mesmo objetivo. Não converter cupons/lingotes/ryos em dinheiro sem dados e contexto. Ranking, aleatoriedade e participação são categorias independentes. Mostrar prazos de expiração e perdas de resgate.

B. Enciclopédia e recomendação contextual: inventário de todas as abas, níveis, missões principais e secundárias, NPCs, modos e eventos; vínculos aos materiais de progressão e guias existentes. Recomendações de formação, atributos e gasto por meta, com evidências, ganho marginal, custo de oportunidade, reservas, desbloqueio e disponibilidade. Atualizar modelos de eventos semanalmente por servidor/versão; não instalar recomendações históricas como regras. Uma atividade que satisfaz vários objetivos gera uma só ação sugerida e várias recompensas somente se o jogo confirmar.

C. Rotinas: separar agenda/assistência informativa de execução; preferências de automático e 2× NATIVOS quando disponíveis e autorizados, doação da guilda com moeda/teto autorizado, transporte normal, diário, Jardim, treino, resgates, eventos, correio e recrutamento gratuito. Não executar automação externa proibida, gameplay competitivo autônomo, bypass, injeção, comandos privados ou falsificação de recompensas. Para tarefas sem permissão comprovada, checklist e orientação manual; execução integral em ambiente offline/autorizado. Gasto ou consumo irreversível requer autorização, sem cupons/lingotes por padrão. Botão parar, recuperação e verificação de resultado, proteção contra duplicação e gastos repetidos; sem polling excessivo. Não misturar velocidade de vídeo BNO com batalha.

D. Validar: casos de calendário, resets, servidor recém-aberto, fusão, histórico expirado, prêmios sobrepostos, mês diferente de 28 dias, custo e moeda, prêmio parcial, ranking desconhecido, gasto não autorizado, regras DE vs BR, ausência de legenda, quebra de compatibilidade. Não tocar em servidor. Testes unitários offline, fixtures datadas, e testes de UI/integração com permissão.

## 6. Ordem para o Work — sem gastar tokens com o passado

1. Ler `compact-work-063.md` e este adendo somente quando relevante, mais inventário de assets e checkpoint privado. Verificar HEAD/diff desde o último commit. Não repetir análise ou gerar nova arte por padrão.
2. Recuperar 0.6.2 e validar branch 0.6.3, medir gargalos do cliente (FPS real vs saída, RAM/GPU/CPU, frame time, loading) e priorizar estabilidade do PC fraco e Android. Manter backups, fallback e capacidade de restaurar.
3. Integrar artes existentes por ID/hash/ação; só produzir lacunas comprovadas. Completar movimentos, ninjas/variantes/NPCs/inimigos, jutsus, mapas caminháveis, cutscenes, efeitos e UI completa com dados originais. Veste Kazemaru da Garra das Águas, natal por padrão, 4K adaptativo e meta 60 FPS conforme hardware.
4. Construir catálogo versionado, painel de farm/objetivos, planejador de formação/progressão e fontes regionais. Em paralelo à descoberta, registrar modos efetivos e lacunas, sem prometer auditoria total.
5. Integrar rotinas nativas/permitidas e ambiente offline de teste; validar diferenças regionais, comportamento real e permissões. Testar EXE/APK em ambiente real; publicar após aprovação dos critérios de qualidade, mantendo arte privada separada.
6. Entregar alterações concretas, evidência, testes e checkpoint único a cada lote. Não criar relatórios repetidos, não gastar tokens regenerando o contexto ou fazer nova pesquisa ampla quando o registro basta.

**Estado neste adendo:** pesquisa e referência estruturada, sem implementação funcional, sem testes novos no jogo e sem release. Não afirmar que todas as fontes/servidores foram auditados ou todos os vídeos assistidos.
