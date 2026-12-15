# BNO — plano mestre executável para o modo Work/Astra

**Data:** 14/12/2026 • **Escopo vigente:** BR/PT • **Versão de referência:** 0.6.3 privada

## Atualização de continuidade — auditoria BR mais recente

Durante a preparação deste relatório, o Work publicou o [commit 6e61b7f](https://github.com/W1CAPITAL/Better-Naruto-Online/commit/6e61b7f546d13a7ea35ae6003b4472168dbdbd55), posterior ao snapshot inicial. A feature passou a ter 5 commits exclusivos e o build permanece com 3, na comparação consultada. **Usar o HEAD mais recente, não retroceder ao snapshot inicial.**

A [auditoria de recursos BR](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/6e61b7f546d13a7ea35ae6003b4472168dbdbd55/play/windows/central_br/README.md) já localiza 179 caminhos de batalha observados e 627 opções de unidade ou veste, incluindo referências compartilhadas e grupo separado de técnicas sem dono confirmado. Não construir outro leitor de ZIP nem repetir a pesquisa. Reutilizar `play/windows/central_br/audit.html`, `build_audit.py` e `verify_audit.py`. Artefato privado: BNO-Conferir-Recursos-BR.html, 697343 bytes, SHA-256 `3adf871a30b5bfb61f40d35422ae64c02addaa3658bce020ca18a17a5d61f2bf`.

| Identificador | Referências localizadas | Modelo de luta no ZIP observado |
|---|---:|---|
| Garra das Águas 10000101 | 6/17 | Sim |
| Olho das Chamas 10000201 | 8/21 | Sim |
| Vento 10000301 | 3/19 | Não |
| Relâmpago 10000401 | 2/18 | Não |
| Terra 10000501 | 5/19 | Não |
| Naruto inicial 11000101 | 2/4 | Não |
| Sasuke inicial 11000201 | 2/5 | Não |
| Sakura inicial 11000301 | 5/8 | Não |
| Madara Edo 11011721 | 0/5 | Não |
| Sasuke Rinne 11000281 | 0/5 | Não |
| Naruto dos Seis Caminhos 11012141 | 0/6 | Não |

Ausência no ZIP observado não é inexistência no jogo. Caminho presente não é arte integrada: conferir build, formato e SHA-256. Os 627 itens não são contagem de ninjas exclusivos. As tarefas BNO-002/007/009/010/011/017 passam a consumir esta auditoria existente; somente ampliar lacunas confirmadas. Executar, a partir de play/windows, conforme README e com as fontes privadas autorizadas:

```sh
python central_br/build_audit.py PT pacote063/Elenco.csv BNO-Recursos-PC.zip saida/BNO-Conferir-Recursos-BR.html
python central_br/verify_audit.py saida/BNO-Conferir-Recursos-BR.html BNO-Recursos-PC.zip
```

Fonte: [checkpoint visual atualizado](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/6e61b7f546d13a7ea35ae6003b4472168dbdbd55/docs/remake/asset-checkpoint-063.md) e [manifesto](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/6e61b7f546d13a7ea35ae6003b4472168dbdbd55/docs/remake/verification-br-063.json). O registro informa testes da exportação real, caminho PT sintético, rejeição de caminho EN, ZIP inválido e CSV. Não foram reexecutados nesta sessão.

Este documento é a fila de execução consolidada. Não é um novo projeto, uma promessa de release nem comprovação de testes realizados nesta sessão. Ele substitui a necessidade de reanalisar conversas, mas não substitui os checkpoints e fontes originais. O arquivo companheiro `execution-backlog-063.json` contém 28 tarefas estruturadas. Trabalhe incrementalmente. A prioridade BR registrada no lote 05 prevalece sobre os levantamentos multirregionais anteriores.

## 0. Comando de retomada

Leia este plano, o JSON da fila, o início do compact e o manifesto de verificação. Compare HEADs atuais com o snapshot abaixo; execute BNO-001 e BNO-002 primeiro. Se a execução estiver bloqueada por plataforma/arquivo, registre a limitação e avance nos itens independentes. Não gere arte nem reconstrua pacote já registrado. Após cada lote, atualize a tarefa, checkpoint e evidências. Não invente testes, dados, permissões, regras ou resultados.

## 1. Baseline real e recuperação

| Elemento | Estado registrado |
|---|---|
| main | 3d9d3abb7683d0991ce264bf4a28e4775c21d8f5 |
| feature/play-win-063-effects | 881a9a16304ddf58304ed344ac741ac4b37764eb |
| build/play-win-063 | 0e33b3fb4460223a6e56389c78a088cb0ca798bb |
| Merge-base | 18d587324a76240b973e4be21fc7fb0e58cf39ac |
| Divergência | Feature 4 commits à frente e 3 atrás do build, na comparação consultada |
| Release pública | Windows 0.5.5 / Android 1.3.23 (14/12/2026) |
| Candidata privada | Windows 0.6.3; EXE de teste e 77 testes registrados |
| Migração privada | 467 recursos ativos, 458 preservados, 9 atualizados; zero gravações de mídia na reabertura |
| Restauração | 667 arquivos com hashes de origem; 1945 arquivos de conteúdo idêntico nos pacotes completo e atualizado |
| Efeitos | 342 imagens nos 4 modelos de Água/Fogo + 53 em 4 arquivos externos |
| Kazemaru | 44 poses e 19 recortes VFX em staging, fora do cache automático |
| Cena | Devastação Planetária 1080p, 199 quadros, 256 pacotes de áudio |
| Central BR | HTML local, dados manuais, calendário, farm, progressão, guias e comparação; incompleta |
| Pendência crítica | desempenho/primeira missão e batalha Windows real; primeira missão e fechamento em Android real |

Origem: [compact](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/compact-work-063.md), [inventário](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/asset-checkpoint-063.md), [manifesto](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/verification-br-063.json), [comparação de branches](https://github.com/W1CAPITAL/Better-Naruto-Online/compare/0e33b3fb4460223a6e56389c78a088cb0ca798bb...881a9a16304ddf58304ed344ac741ac4b37764eb), [release](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/tag/play-win-0.5.5-android-1.3.23). Os 77 testes e os hashes são evidência histórica do Work, não reexecução deste relatório. Os 53 panoramas, 89 IDs de fundos/13 artes, 164 poses e 39 IDs de atores da 0.6.2 também são históricos; não somar às contagens novas sem deduplicação.

### Pacotes privados — conferir SHA-256 antes de abrir

| Arquivo | Bytes | SHA-256 registrado |
|---|---:|---|
| BetterNarutoOnline.exe | 24414417 | b09f7c3f35f3da0b92d66c843b0e14edfb3959ec84ed4e3f2b6dbaefd9da9611 |
| BNO-0.6.3-Atualizar-062.zip | 37012181 | 0f9e0c7c2797f3c2c811cacc23d9ddca70ffa579f46b52f79bf5188cfb7be1ab |
| BNO-Play-0.6.3-Natal-PC.zip | 429522756 | 4ef05150c97e8f79ab1239c289a431ee9322345fb7532b826185a77c0a3017b6 |
| BNO-Estudio-0.6.3.zip | 8177368 | b02e53d5e58f4ad0d2114f5ac2bbcac8f460827e03f07bfe78e55bb59dba39d2 |
| Central-BR.html | 317838 | 40320f3d4863c4736a6141d179467524a26a668a00e65c4ad6d813ed2127f |
| BNO-Jutsus-0.6.3.html | 2873426 | 97555b3a0c60ef3093d73f269821f275f0aad5a9602678e2e607d7b365c7760c |
| Jutsus.csv | 10534 | 3c4eff3daedcc34088f8403c1e04f5de91ab9204beead5925f5c091dd28e1b3d |
| Kazemaru.zip | 289077 | 73b5922278a9fcd4a8652bb3b4f3902c8e47777e7ddc7d3742ecef58ddf138b1 |

Os bytes/hashes vieram do manifesto, não de nova inspeção dos ZIPs. Buscar arquivos no [checkpoint visual privado](https://chatgpt.com/space/page_b6aeb8e7a6a481918bea9574d16452ef) e Biblioteca. Não baixar o catálogo de 8,34 GB às cegas; 57.806 caminhos declarados não equivalem a recursos locais nem a sistemas do jogo.

### Git: início seguro

- Verificar git status, fetch, rev-parse e merge-base; preservar trabalho não commitado do usuário. Inspecionar diffs exclusivos a partir da base, em especial launcher.py, motion.py, central_br, testes e documentação.

- Abrir branch de integração a partir do HEAD confirmado. Resolver conflitos por conteúdo e regressão, não pelo horário do commit. Não editar a main nem publicar releases durante reconciliação.

- Se o HEAD mudou após este relatório, o novo HEAD e evidência real têm precedência. Registrar os commits reconciliados no ledger.

## 2. Arquitetura e reaproveitamento seletivo dos cinco repositórios

A arquitetura é incremental: manter launcher Python/Tkinter, auxiliar Windows C++/D3D11 e shaders existentes, SQLite/arquivos locais, Central BR HTML e cliente AIR/Android. Nomes abaixo são domínios de responsabilidade, não novos processos obrigatórios. Não migrar o projeto para Next.js/Electron. Não trazer dados jurídicos, WhatsApp, Supabase de escritório, credenciais, serviços pagos, IA pesada nem simulação 3D para a partida. Reutilização de código exige licença/proveniência e teste; preferir funções puras e equivalentes locais.

| Origem inspecionada | Evidência e escolha | Destino |
|---|---|---|
| PredictLM | [Render optimizer](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/simulation/minecraft-render-optimizer.ts) contém perfis e controle adaptativo por amostras. [Performance fabric](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/simulation/minecraft-performance-fabric.ts) é catálogo de referências, não DLSS/FSR nativo. Portar somente controle puro e calibrar em medições BNO. | BNO-005 |
| SheetsPredict | [Device Profile](https://github.com/W2CAPITAL/SheetsPredict/blob/9dbf5a5e7918288d3c8e74d46e6f14cd639c45ea/lib/device-profile.js) classifica por RAM/núcleos e ajusta lotes; [Needle Router](https://github.com/W2CAPITAL/SheetsPredict/blob/9dbf5a5e7918288d3c8e74d46e6f14cd639c45ea/lib/needle-router.js) privilegia dados locais; [testes de deltas](https://github.com/W2CAPITAL/SheetsPredict/blob/9dbf5a5e7918288d3c8e74d46e6f14cd639c45ea/tests/instant-updates.test.js) verificam padrão de atualização. Adaptar sem copiar valores web para GPU. | BNO-006/007/021 |
| LexisPredict | [LIDX](https://github.com/W1CAPITAL/LexisPredict/blob/7e780f3de56aea89b6c81689365db4046067178e/docs/LIDX-LOCAL.md), [leitor](https://github.com/W1CAPITAL/LexisPredict/blob/7e780f3de56aea89b6c81689365db4046067178e/src/lib/lidx-local.ts) e [worker](https://github.com/W1CAPITAL/LexisPredict/blob/7e780f3de56aea89b6c81689365db4046067178e/src/workers/lidx-local.worker.ts) oferecem leitura parcial e progresso. Manter gzip atual; índice local de metadados apenas se medida justificar. | BNO-007/023 |
| Infinitum | [Fila](https://github.com/W1CAPITAL/Infinitum/blob/adb3749688ba4b4298835637bc6e332b5fc8673d/lib/lexis-company-queue.mjs), [calendário](https://github.com/W1CAPITAL/Infinitum/blob/adb3749688ba4b4298835637bc6e332b5fc8673d/lib/infinitum-calendar.mjs), [temas](https://github.com/W1CAPITAL/Infinitum/blob/adb3749688ba4b4298835637bc6e332b5fc8673d/lib/crm-themes.mjs), [contraste](https://github.com/W1CAPITAL/Infinitum/blob/adb3749688ba4b4298835637bc6e332b5fc8673d/lib/appearance-settings.mjs), [desktop](https://github.com/W1CAPITAL/Infinitum/blob/adb3749688ba4b4298835637bc6e332b5fc8673d/desktop/README.md). Adaptar agenda, fila, tokens e atualização verificada; não copiar stack, regras judiciais ou canal de assinatura. | BNO-014/021/024 |
| PredictLM | [Math](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/deterministic-math-engine.ts), [Evidence Graph](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/research/evidence-graph.ts), [Knowledge Fabric](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/fusion/knowledge-fabric.ts), [Run Ledger](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/agent-runtime/run-ledger.ts), [Token Budget](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/token-budget.ts). Fórmulas determinísticas, grafo de evidência, estado e deduplicação. Similaridade não é comprovação; hash simples não é assinatura. | BNO-019/022/028 |
| SyncCRM | [Mapeamento](https://github.com/W1CAPITAL/SyncCRM/blob/c537008ad642081fedfce6934a4825ad603e0e54/src/ai/flows/intelligent-sheet-mapping.ts), [monitor](https://github.com/W1CAPITAL/SyncCRM/blob/c537008ad642081fedfce6934a4825ad603e0e54/src/ai/flows/sheet-structure-monitor.ts), [métricas](https://github.com/W1CAPITAL/SyncCRM/blob/c537008ad642081fedfce6934a4825ad603e0e54/src/lib/metrics-engine.ts). Usar ideias de schema/diff, não os prompts dependentes de OpenRouter nem lógica jurídica. | BNO-023 |
| PredictLM, opcional | [Local Motion](https://github.com/W1CAPITAL/predictlm/blob/fe56a55c9358048043911b3eabe184e372ffb51b/src/lib/media/local-motion.ts) exporta mídia via canvas. Usar só como referência de prévia, não reconstrução MME. IA local opcional fora de jogo após benchmark. | BNO-026 |

### Contratos técnicos propostos

**AssetRecord:** region, client_build, resource_path, original_id, variant_id, action_id, frame_or_layer, original_sha256, replacement_sha256, source, rights_status, dimensions, anchor, duration, dependencies, state, evidence_ref. Não preencher ID por semelhança. Guardar backups e operações reversíveis.
**RuleRecord:** region, cluster, server_id/age, locale, build, system, canonical_key, prerequisites, reset_timezone, valid_from/until, limits, cost[{currency,amount}], reward[{currency,amount,condition,type}], confidence/status, source_url, retrieved_at, observed_at, evidence_ref. Valor desconhecido é null, não zero.
**PerformanceSample:** platform, build, hardware, scene, resolution, refresh_hz, profile, capture_fps, output_fps, generated_fps, frame_ms_p50/p95/p99, cpu, ram_bytes, gpu, vram_bytes, input_latency_ms, loading_ms, observed_at; cada medida tem método e unidade, indisponível fica null.
**RoutineEntry:** local_task_id, server_key, rule_ref, availability, deadline, dependencies, cost_limit, reservation, native_capability, state, result_evidence, attempt, run_id. Não gravar estado oficial fictício. Recomendação e execução são camadas separadas.
**TaskLedger:** task_id, status, input_hashes, commit, artifacts, commands, tests, benchmark_before/after, limitations, next_task_id. Não guardar senha, cookie, token, conta ou captura sensível.

## 3. UX, desempenho e escopo funcional

- **Launcher:** Início com Jogar/Continuar e estado real; Online com sessão original, recuperação, log e janela; Central Ninja; Estúdio visual e música (mapas, ninjas, retratos, vestes, jutsus, comparação e restauração); Desempenho; Offline A última lanterna; Biblioteca; Instalação; Atualizações; Configurações. Tokens Festival da Folha conforme `launcher-ux-063.md`. Sem campos decorativos ou status inventado; feature indisponível desativada com motivo.

- **Overlay:** Direto/Leve, perfis visuais e meta 30/45/60/90/120/livre, FSR1/RCAS, FG, 4K interno, contraste, HUD, comparação. F6 remaster/efeitos, F7 pausa de imagem, F8 velocidade de retomada 2×/3×, F9 ao vivo, F10 alternar filtros, F11 tela cheia. Preservar teclado e cliques, mostrar medidas efetivas, sair só do BNO sem encerrar jogo. 4K interno não é textura nativa; saída interpolada não é FPS de simulação; 2× de vídeo, campanha offline e luta oficial são três coisas distintas.

- **Desempenho:** manter proteções atuais de sobrecarga; sem filtros globais que esquentem a pele dos personagens, múltiplas cópias de frames e reprocessamento de ZIP a cada frame. Perfil adaptativo reduz escala/FG/custo conforme causa medível. 60 FPS reais de apresentação como meta em hardware capaz; 90/120 como metas selecionáveis, não garantias. Em PC de 8 GB/GPU fraca, priorizar estabilidade, fallback e baixa latência. Proposta inicial de aceitação: 0 crashes durante roteiro reproduzível de teste, sem regressão crítica em FPS/latência/memória na comparação equivalente; metas quantitativas adicionais fixadas depois do baseline, não inventar números. Não forçar 4K em PC fraco.

- **Visual:** reconstruir arte e animações, não colorir globalmente. Tema natalino compatível ativo por padrão; opção restaurar/desativar. Todos os principais, ninjas e variantes, NPCs, inimigos, invocações, trajes, mapas caminháveis, efeitos e interfaces. Arte existente primeiro; manter metadados e direitos. Preservar habilidades, tempo, colisões e estado original. O pipeline local não altera lógica, atributos, chances, recompensas, posições do servidor.

- **Sistemas:** HUD/personagem/nível/atributos; formação/talentos; mochila/equipamentos; progressão/estrelas/despertar/humor/vestes; refino/polimento/amuletos/magatamas/caverna/estratégia/portões internos/cinco chakras/ajuda ninja/Myouboku/artefatos/pergaminhos; ferramentas e elementos; história/elite/NPCs e secundárias; jardim/diárias/benefícios/check-in; guilda/doações/roleta/invocação/loja/transporte; Sobrevivência/Teste Shinobi/Abundância; Arena/Pódio/Sábios/Guerra Ninja/chefes/grupo; Ilusão Infinita/Chegada dos Campeões; recrutamento/baús/lojas; Fukurokumaru e eventos; correio/social/recompensas; diagnóstico e configurações. Cobrir somente sistemas efetivamente observados, sem declarar auditoria de todos os NPCs/IDs antes de completar a matriz.

- **Central BR:** planejar, consultar e explicar, sem inferir saldo real. Rotina online limitada a recursos nativos/autorizados; tarefas não permitidas ficam como orientação manual. Auto/2× nativo apenas se disponível/permitido, confirmar estado. Sem automação competitiva autônoma, bypass, injeção, comando privado ou gastos sem autorização. Modo offline/autorizado pode ter execução integral. Botão de parar, estado desconhecido impede repetição perigosa, logs locais sem credenciais.

- **Economia:** usar as tabelas históricas já arquivadas (39 níveis, 85 itens de Câmara do Tesouro, caverna, magatamas, amuletos, vestes, afinidade e refino) como referência; não instalar regras antigas. Farm do usuário: 13.730 soma escrita, 13.180 aritmética corrigida; 14.830/8.750 eram alegações não comprovadas. Carteira BR 10/12/2026: 39.700 cupons para 15.500 lingotes se todos os resgates forem realizados, conforme anúncio arquivado; não reutilizar após expiração. Separar custo/receita por moeda, ranking, sorteio, recorrência e prêmio único. Preservar fontes oficiais e guias Smy/DoctoR; legendas não acessadas até este snapshot, sem inventar transcrições. As demais regiões não alimentam cálculos ativos.

## 4. Fila de execução com critérios de aceite

Status inicial de cada item abaixo: **pendente de execução pelo Astra**. Isso não significa que seu módulo de origem inexista. Antes de implementar, conferir o estado atual, aproveitar implementação já feita, reduzir o diff e marcar como verificado se houver evidência suficiente. Tarefas podem ser divididas em subtarefas pelo inventário; não repetir o levantamento. Dependências são gates técnicos, não obrigação de aguardar teste real quando um trabalho offline independente é viável.

### BNO-001 · P0 — Reconciliação das branches

**Dependências:** nenhuma  
**Arquivos de partida:** `feature/play-win-063-effects`, `build/play-win-063`, `play/windows/launcher.py`, `play/windows/bno/motion.py`, `play/windows/central_br/`, `docs/remake/`  
**Executar:** Criar branch de integração a partir do HEAD mais recente, identificar merge-base, comparar alterações de ambos os lados e preservar correções de sombras, editor, Central BR, recortes, testes e manifesto privado. Não resetar, forçar push nem publicar main. Se o HEAD mudou, refazer apenas o diff incremental.

**Entregar:** Diff revisado, origem de cada patch e commit de integração; conflitos resolvidos sem perda de funcionalidade.

**Aceite:** Testes de movimento, ator, jutsu e launcher; verificar arquivos presentes nos dois lados; nenhuma regressão em relação aos checkpoints.

### BNO-002 · P0 — Recuperar a candidata e verificar proveniência

**Dependências:** BNO-001  
**Arquivos de partida:** `docs/remake/verification-br-063.json`, `docs/remake/asset-checkpoint-063.md`, `projeto privado / Biblioteca`  
**Executar:** Localizar BNO-Play-0.6.3-Natal-PC.zip, atualização 062, Estudio 0.6.3, Central-BR.html, BNO-Jutsus-0.6.3.html, Jutsus.csv e Kazemaru.zip. Conferir tamanhos e SHA-256 antes de extrair; usar diretório de trabalho isolado, impedir caminhos relativos maliciosos, guardar originais. Usar 0.6.2 só como origem de migração/rollback.

**Entregar:** Manifesto de artefatos reais e inventário por estado, sem copiar binários privados para GitHub.

**Aceite:** Hashes coincidem ou discrepâncias são explicitamente bloqueadas. A ausência de algum arquivo não apaga os demais nem justifica gerar tudo novamente.

### BNO-003 · P0 — Baseline reproduzível Windows

**Dependências:** BNO-001  
**Arquivos de partida:** `play/windows/README.md`, `play/windows/video/display.cpp`, `play/windows/video/cadence.h`, `play/windows/bno/presentation.py`, `play/windows/tests/`  
**Executar:** Rodar testes existentes em ambiente suportado; medir mesmo cenário com cliente direto, integrado sem processamento, nitidez, FSR, FG, 4K e combinação. Registrar hardware/driver/resolução/Hz, versão, tempo de abertura, FPS fonte/saída/gerados, frame times, CPU/RAM/VRAM quando medidos e latência. Usar captura autorizada e sem credenciais.

**Entregar:** CSV/JSON baseline por cenário, logs sanitizados, comandos e resultados. Se não houver Windows/GPU/jogo, registrar bloqueio e executar testes offline possíveis.

**Aceite:** Repetir mesma cena e configuração; reportar p50/p95/p99, unidades, origem e valores ausentes; não confundir WARP sintético com benchmark real.

### BNO-004 · P0 — Diagnosticar e preservar primeira missão e recuperação Android

**Dependências:** BNO-001  
**Arquivos de partida:** `play/androidwork/README.md`, `play/androidwork/test.sh`, `play/androidwork/PlayTest.java`, `play/androidwork/mobile-1.3.23.patch`, `play/mobile/`  
**Executar:** Preservar a distinção entre falhas de inicialização e exceções recuperáveis depois do descritor de mapa. Inspecionar logs do aparelho, cadeia login/portal/mapa/primeira missão, carregamento e fechamento. Reproduzir somente em ambiente permitido; reduzir exceções repetidas e manter diagnóstico acessível. Não alterar sessão por tentativa cega nem reutilizar cookies.

**Entregar:** Correção pequena, teste de regressão e protocolo de teste em aparelho com diagnóstico.

**Aceite:** Login, seleção, mapa, primeira missão, saída e reentrada, rede perdida/restaurada, logs, exportação de metadados e instalação/atualização sem regressão; se faltar aparelho, manter gate pendente.

### BNO-005 · P0 — Controlador adaptativo de gráficos

**Dependências:** BNO-003  
**Arquivos de partida:** `play/windows/video/display.cpp`, `play/windows/video/passes.hlsl`, `play/windows/video/cadence.h`, `play/windows/bno/presentation.py`  
**Executar:** Adaptar função pura de perfis do PredictLM ao pipeline existente, sem importar Minecraft. Usar medição real de tempo de captura/render/apresentação; alvos independentes 30/45/60/90/120/sem limite, histerese, cooldown, fallback direto. Reduzir primeiro custo de filtros/escala/FG conforme causa medida; recuperar qualidade gradualmente; manter watchdog existente.

**Entregar:** Controlador testável, estados e razões de downgrade, perfil automático opcional e métricas.

**Aceite:** Testes com séries sintéticas estáveis, picos, sobrecarga e recuperação; sem oscilação contínua; não aumentar latência ou quebrar coordenadas; comparar antes/depois.

### BNO-006 · P0 — Orçamento de dispositivo e fila de recursos

**Dependências:** BNO-003  
**Arquivos de partida:** `play/windows/bno/resources.py`, `play/windows/bno/inventory_view.py`, `play/windows/bno/studio.py`, `play/windows/launcher.py`  
**Executar:** Adaptar classificação do SheetsPredict a RAM/núcleos/capacidades efetivamente detectadas; limites ajustáveis de workers, filas, thumbnails e prévias. Ler/decodificar fora da UI, cancelar ao sair, aplicar resultados no thread correto. Não inferir VRAM pela RAM; não usar thresholds web como números de GPU.

**Entregar:** Perfil de dispositivo local, fila limitada e cancelável, indicadores reais de atividade.

**Aceite:** UI responsiva durante scan grande; carga concorrente limitada; cancelamento não corrompe catálogo; métricas antes/depois e fallback para hardware desconhecido.

### BNO-007 · P0 — Índice e cache incremental

**Dependências:** BNO-002, BNO-006  
**Arquivos de partida:** `play/windows/bno/resources.py`, `play/windows/scripts/build_index.py`, `play/windows/bno/cache_export.py`, `play/windows/bno/cosmetics.py`, `play/windows/bno/automatic.py`  
**Executar:** Manter catálogo gzip atual; usar estratégia LIDX de leitura parcial quando justificada por perfil. Acrescentar índice local pesquisável SQLite se o gargalo justificar, com ID/caminho/versão/hash/ação/origem/estado. SHA-256 de conteúdo e mtime apenas como pista; invalidar alterações, evitar leitura integral e varredura por frame. Usar transações e recuperação de falha; não confundir referências com arquivos baixados.

**Entregar:** Índice incremental com migração, relatórios de acerto/erro, fila de exportação e cache com orçamento.

**Aceite:** Reabertura sem mudanças não regrava mídia; alteração pontual invalida só dependentes; teste de ZIP truncado, versão incompatível, cancelamento, falta de disco e restauração.

### BNO-008 · P0 — Segurança de aplicação visual e rollback

**Dependências:** BNO-002, BNO-007  
**Arquivos de partida:** `play/windows/bno/automatic.py`, `play/windows/bno/cosmetics.py`, `play/windows/bno/wardrobe.py`, `play/windows/bno/jutsu.py`, `play/windows/tests/test_cosmetics.py`  
**Executar:** Preservar aplicação local fora do gameplay, cache ocioso, hash original esperado e banco arte.sqlite3. Tema Natal ativo por padrão onde compatível e opt-out disponível. Downloads novos prevalecem; processar no próximo ponto seguro. Não alterar arquivos de lógica/servidor nem acessar dados privados.

**Entregar:** Manifesto por recurso, backup íntegro, rollback/diagnóstico e tratamento de incompatibilidade.

**Aceite:** Teste idempotente, migração 0.6.2→0.6.3, restauração por hash, falha no meio da escrita, versão nova, instalação sem artes, opt-out persistente.

### BNO-009 · P1 — Inventário visual de cobertura

**Dependências:** BNO-002, BNO-007  
**Arquivos de partida:** `docs/remake/asset-checkpoint-063.md`, `play/windows/actor_atlas.py`, `play/windows/effect_atlas.py`, `play/windows/bno/action_editor.py`  
**Executar:** Inventariar arte existente por ID/variante/mapa/ação/frame/camada/hash e pacote. Separar referência, recortado, mapeado, integrado localmente, teste automatizado, teste visual em jogo e rejeitado. A lista de 57.806 caminhos não é cobertura funcional. Conferir os ZIPs OSSIA/Kaguya e outras referências autorizadas sem copiá-los integralmente.

**Entregar:** Manifesto de cobertura e lacunas por família, sem duplicações; registrar origem e direito de uso.

**Aceite:** Não contar nova ilustração repetida como nova cobertura; cada recurso integrado tem vínculo real e evidência.

### BNO-010 · P1 — Garra das Águas / Kazemaru e técnicas individuais

**Dependências:** BNO-008, BNO-009  
**Arquivos de partida:** `play/windows/bno/motion.py`, `play/windows/bno/jutsu.py`, `play/windows/bno/action_editor.py`, `play/windows/central_br/`, `docs/remake/verification-br-063.json`  
**Executar:** Começar por modelos PT 10000101 e 13104401, sem refazer 115 imagens por modelo já registradas. Rever 44 poses/19 recortes Kazemaru, XML/MME original, âncoras, direções, sombra, duração, áudio, VFX por ação e impacto. Mapear somente IDs confirmados. Resolver projétil externo ausente da Bomba Gigante do Tubarão e demais lacunas comprovadas. Manter Água/cura/veneno, não trocar para Vento.

**Entregar:** Atlas e pacotes compatíveis por variante; comparador de jutsus e tabela de ações completas/parciais.

**Aceite:** Testes de âncora, alpha, bordas, ID/hash, ordem de frames, dano/efeitos originais preservados, animação e movimento fluidos; observação em batalha real quando disponível.

### BNO-011 · P1 — Cinco principais e catálogo de ninjas

**Dependências:** BNO-009, BNO-010  
**Arquivos de partida:** `play/windows/bno/festival.py`, `play/windows/bno/motion.py`, `play/windows/bno/wardrobe.py`, `play/windows/bno/action_editor.py`  
**Executar:** Reutilizar efeitos já feitos do Olho das Chamas 10000201/13104402 (56 imagens por modelo) e demais pranchas. Priorizar completar os cinco principais, depois Boruto/Mitsuki/Sarada nas substituições planejadas, Madara Edo, Sasuke Rinnegan, Naruto Seis Caminhos; depois demais ninjas e variantes, sem modificar mecânicas. Manter estado real de vestes e identidade.

**Entregar:** Lista por ator e ações: idle, andar/correr, preparar/atacar, impacto, recuperação, receber dano, esquiva quando existente, derrota/vitória, perseguição, esotérica, passivas visuais e direção.

**Aceite:** Nenhum ator marcado completo sem as ações reais da variante; sem quadros congelados, pivô deslocado, troca de identidade não intencional ou VFX cortado.

### BNO-012 · P1 — Mapas, cenários e NPCs caminháveis

**Dependências:** BNO-008, BNO-009  
**Arquivos de partida:** `play/windows/bno/panorama.py`, `play/windows/bno/scene.py`, `play/windows/scripts/terrain.py`, `docs/remake/asset-checkpoint-063.md`  
**Executar:** Reutilizar 53 panoramas/89 IDs de fundos históricos onde confirmados. Inventariar vilas, interiores, sedes, mapas de capítulo, elite, evento e combate; preservar grade, MapInfo, saídas, caminhos, posição de NPC, oclusão, minimapa e colisões do original. Completar apenas áreas ausentes/defeituosas. Usar pranchas NPC e inimigos existentes, separar camadas e animações.

**Entregar:** Manifesto mapa→tiles/camadas/rotas/versão, lista de NPCs e inimigos, testes de navegação.

**Aceite:** Percorrer rotas válidas, portais e pontes sem obstáculos invisíveis novos, testar resoluções e câmera; fundo não volta ao antigo indevidamente durante habilidades.

### BNO-013 · P1 — Efeitos de combate, estados e cutscenes

**Dependências:** BNO-010, BNO-011  
**Arquivos de partida:** `play/windows/bno/jutsu.py`, `play/windows/bno/motion.py`, `play/windows/bno/cosmetics.py`, `docs/remake/verification-br-063.json`  
**Executar:** Preservar os 342 quadros de água/fogo e os 53 de quatro arquivos externos já documentados; distinguir ação compartilhada de técnica única. Catalogar projéteis, impacto, área, barreiras, buffs/debuffs, cura, controle e passivas por evento. Devastação Planetária 1080p mantém 199 quadros e 256 pacotes de áudio no registro; validar cena antes de ampliar. Reutilizar áudio original quando autorizado, manter timing e eventos. Remasterização 4K nativa onde formato/hardware permitirem, alternativa adaptativa.

**Entregar:** Tabela ação→corpo/VFX/cena/áudio, lacunas e cenas substituídas com hashes e teste.

**Aceite:** Sem troca de fundo incorreta, halos invasivos, cores que mascaram estados, dessincronização, queda excessiva de FPS ou alteração da lógica.

### BNO-014 · P1 — Design system do launcher

**Dependências:** BNO-001, BNO-003  
**Arquivos de partida:** `docs/remake/launcher-ux-063.md`, `play/windows/launcher.py`, `play/windows/bno/core.py`  
**Executar:** Adaptar tokens/validação de contraste do Infinitum para Festival da Folha; Segoe UI, cores existentes, navegação recolhível, texto legível e arte local reaproveitada. Implementar por etapas dentro de Tkinter, sem migrar para Electron/Next. Preservar SettingsStore e handlers. Preparar telas: Início, Online, Central Ninja, Estúdio, Desempenho, Offline, Biblioteca, Instalação, Atualizações, Configurações.

**Entregar:** Componentes reutilizáveis, tema consistente, rotas e estados vinculados a ações reais; novas seções só quando disponíveis.

**Aceite:** 1024×768, 1366×768, 1920×1080, 4K e DPI 100/125/150%; navegação teclado, contraste, nenhum botão inerte ou status inventado; medir custo.

### BNO-015 · P1 — Overlay de jogo e diagnóstico gráfico

**Dependências:** BNO-005, BNO-014  
**Arquivos de partida:** `play/windows/bno/presentation.py`, `play/windows/video/display_hud.h`, `play/windows/video/display.cpp`, `docs/remake/launcher-ux-063.md`  
**Executar:** Reusar _bar, flags, change_fps, toggle_hud, compare, light, stop e F6–F11. Alça discreta no topo; mostrar perfil, meta, saída medida, captura, FG e estado. Agrupar imagem, fluidez, leitura, janela e logs; ocultar/recolher sem roubar foco. Tela cheia F11, retorno direto acessível. Não usar F8 como velocidade do combate.

**Entregar:** Overlay funcional, persistência, comparação original, controles de pausa/retomada e relatório de desempenho.

**Aceite:** Testar foco, cliques fora da barra, DPI, resolução, janela/tela cheia, F6/F7/F8/F9/F10/F11, vídeo atrasado, fallback e encerramento só do BNO.

### BNO-016 · P1 — Remake da interface original do jogo

**Dependências:** BNO-008, BNO-009  
**Arquivos de partida:** `docs/remake/asset-checkpoint-063.md`, `play/windows/bno/cosmetics.py`, `play/windows/bno/action_editor.py`  
**Executar:** Mapear UI original, preservar textos dinâmicos, IDs, estados, ações, hitboxes, valores reais e tooltips. Reusar pranchas de ícones, inventário e capas; separar recursos gráficos de dados. Abranger HUD, retratos, força, nível, HP/chakra/energia, mochila, itens/equipamentos, abas, botões, loja/recrutar/baús, eventos, Ilusão, Pódio e Fukurokumaru. Manter fallback em recursos sem vínculo validado.

**Entregar:** Matriz tela→componente→asset/ID/hash/estado e protótipos testados por aba.

**Aceite:** Nenhum valor fixo ilustrativo, texto cortado ou alvo de clique deslocado; comparar original e remaster, verificar estados positivo/negativo e acessibilidade.

### BNO-017 · P1 — Consolidar Central BR existente

**Dependências:** BNO-001, BNO-014  
**Arquivos de partida:** `play/windows/central_br/README.md`, `play/windows/central_br/br.json`, `play/windows/central_br/central.html`, `play/windows/central_br/build_br.py`, `play/windows/central_br/verify_br.py`, `play/windows/launcher.py`  
**Executar:** Preservar HTML local, dados manuais e atalhos de Eventos. Reorganizar subabas Agenda, Eventos, Farm, Formação, Progressão, Dicas e Rotina, evitando recriar o que já existe. Garantir funcionamento offline da base disponível e indicar data/origem. Integrar ao launcher por mecanismo existente, sem carregar browser pesado sobre gameplay.

**Entregar:** Central BR atualizada, schema versionado e compatibilidade com versão externa do HTML.

**Aceite:** Verificador, build determinístico, sem chamadas obrigatórias externas; inputs manuais não se tornam estado real de conta.

### BNO-018 · P1 — Catálogo funcional e regras BR

**Dependências:** BNO-017  
**Arquivos de partida:** `docs/remake/knowledge-reference-063.json`, `docs/remake/farm-regions-reference-063.json`, `play/windows/central_br/br.json`  
**Executar:** Construir catálogo normalizado com sistema/aba/NPC/mapa/missão/nível/evento/modo/ID, alias PT, desbloqueio, requisitos, reset, limites, moeda, prêmio, vigência, evidência e permissão. Cobrir todos os sistemas do compact, verificar telas reais progressivamente. Escopo ativo BR, outras regiões somente histórico. Não ativar regra a partir de guia histórico.

**Entregar:** Dataset validado, matriz de cobertura e registro de fontes/desconhecidos.

**Aceite:** Teste de vigência, conflito entre fontes, nível desconhecido, servidor recém-aberto, fusão, resets e diferença entre requisito de tela/evento/item.

### BNO-019 · P1 — Motor de farm, metas e progressão

**Dependências:** BNO-018  
**Arquivos de partida:** `play/windows/central_br/`, `docs/remake/farm-regions-063.md`, `docs/remake/knowledge-base-063.md`  
**Executar:** Adaptar cálculo determinístico de PredictLM para fórmulas específicas, decimal/inteiros e unidades. Separar cupons, lingotes, ryos, materiais, pontos. Projetar diário/7/28/30/31 dias, recorrente/único/condicional/aleatório/ranking, custos e reservas por moeda; deduplicar objetivos e resgates. Comparar ganho marginal de atributos, ferramentas, chakra, magatamas, caverna, refino, amuletos, vestes, afinidade e artefatos. Sem tratar projeção como garantia.

**Entregar:** Calculadoras e painel de metas com fontes, condições, limites, histórico e variáveis editáveis.

**Aceite:** Fixtures das contas históricas e Carteira anunciada; prêmio parcial, custos pagos, calendário variável, duplicidade e dados ausentes; nenhuma transação real.

### BNO-020 · P1 — Formação, talentos e combos

**Dependências:** BNO-018  
**Arquivos de partida:** `play/windows/central_br/`, `docs/remake/knowledge-base-063.md`  
**Executar:** Criar simulação local condicional 3×3 com ninjas/variantes, talentos, invocação, ações/perseguições/passivas, custo de chakra, rodada, posição e estados, somente a partir de regras verificadas. Indicar dados ausentes e não prever vitória. Referências Tencent, UnlockGG, Konoha Proxy histórico e fontes oficiais sem copiar base indevida.

**Entregar:** Simulador de sequência com rastreio de gatilhos, explicação de conflito e dataset auditável.

**Aceite:** Testes de perseguição, ordem, limite, chakra, estado, repetição e regra desconhecida; comparar exemplos permitidos observados.

### BNO-021 · P1 — Agenda, fila e assistência de rotina

**Dependências:** BNO-018, BNO-019  
**Arquivos de partida:** `play/windows/central_br/`, `play/windows/bno/core.py`, `play/windows/launcher.py`  
**Executar:** Adaptar fila/calendário do Infinitum e prioridade/deltas do SheetsPredict. Fila por prazo, elegibilidade, dependências, tentativas, custo, reserva, recompensa e progresso confirmado. Incluir missões, check-in, treino, guilda, transporte, eventos, PvE, resgates, correio, recrutamento gratuito. Botão de pausa/parada e histórico local; execução integral apenas offline/autorizada. No servidor oficial, preferir controles nativos e assistência manual conforme regras; Auto/2× nativos somente se permitidos, não confundir com vídeo. Não criar bot competitivo, injeção ou bypass.

**Entregar:** Painel de rotina com estados planejado/disponível/bloqueado/requer ação/concluído/falhou/resultado desconhecido, lembretes e confirmação de gastos.

**Aceite:** Reinício e cancelamento, duplicidade, expiração, perda de rede, resultado desconhecido, autorização e teto de doação; sem consumo de moeda ou item não autorizado.

### BNO-022 · P1 — Conhecimento, evidências e guias

**Dependências:** BNO-018  
**Arquivos de partida:** `docs/remake/knowledge-base-063.md`, `docs/remake/farm-regions-063.md`, `play/windows/central_br/`  
**Executar:** Adaptar Evidence Graph e Knowledge Fabric para indexação local por tema, fonte, data, versão, região e validade. Atualizar anúncios BR por delta. Identificar vídeos Smy/DoctoR, usar somente legendas legitimamente acessíveis, resumir com timestamps verificáveis; manter índice sem transcrição quando ausente. Ranking de fonte não substitui confirmação do cliente.

**Entregar:** Busca contextual, fichas de dica, registro de divergências e fontes; IA opcional só após benchmark, nunca necessária para fórmulas.

**Aceite:** Teste de fonte expirada, contraditória, trecho não disponível, consulta sem resposta e atualização sem perder histórico.

### BNO-023 · P2 — Importação tabular e dados locais

**Dependências:** BNO-018  
**Arquivos de partida:** `play/windows/central_br/`, `play/windows/bno/resources.py`  
**Executar:** Adaptar mapeamento de colunas do SyncCRM e leitura por blocos do LexisPredict: CSV/XLSX/JSON, preview, aliases, unidades e schema, diffs e rejeição explícita de ambiguidades. Usar bibliotecas existentes ou padrão; sem OpenRouter, sem conexão ao CRM, sem dados jurídicos.

**Entregar:** Importação local e exportação versionada com quarentena de linhas inválidas.

**Aceite:** Testes de cabeçalho alterado, duplicado, codificação, célula vazia, unidade divergente, tabela histórica e cancelamento.

### BNO-024 · P2 — Atualizador e distribuição segura

**Dependências:** BNO-008, BNO-014  
**Arquivos de partida:** `.github/workflows/build-play-windows.yml`, `release/versions.json`, `play/windows/README.md`, `play/androidwork/README.md`  
**Executar:** Adaptar princípios do launcher do Infinitum: manifesto assinado, SHA-256, origem autorizada, versão, tamanho, consentimento e instalação no momento seguro, staging e rollback. Atualizar somente componentes próprios/autorizados. Preservar APK assinado com mesma chave e EXE de origem confiável. Não copiar chave ou desativar proteções; assinatura Ed25519 não equivale a Authenticode.

**Entregar:** Especificação de atualização incremental com verificador, modo manual de recuperação e testes antes de habilitar atualização automática.

**Aceite:** Pacote adulterado/incompleto, versão inferior, assinatura inválida, offline, disco cheio, restauração; se não houver infraestrutura de assinatura, modo manual verificado.

### BNO-025 · P2 — Integração visual Android

**Dependências:** BNO-004, BNO-009  
**Arquivos de partida:** `play/androidwork/`, `play/mobile/`, `docs/remake/asset-checkpoint-063.md`  
**Executar:** Somente depois de validar a primeira missão. Mapear compatibilidade dos recursos com AIR/Android, memória, resolução, UI touch e densidade. Preservar portal e controles atuais; aplicar apenas substituições locais compatíveis, sem transportar D3D11/Win32. Reutilizar arte por variante e origem; não prometer paridade automática.

**Entregar:** Pacote Android incremental e matriz de compatibilidade por recurso.

**Aceite:** Teste em aparelho alvo, baixa memória, rotação, retorno do segundo plano, sessão, toques, mapa, combate, logs e desinstalação/atualização.

### BNO-026 · P2 — Prévia de mídia e assistente leve opcional

**Dependências:** BNO-003, BNO-022  
**Arquivos de partida:** `play/windows/bno/studio.py`, `play/windows/central_br/`  
**Executar:** Avaliar apenas necessidade demonstrada. Aproveitar Local Motion como referência para prévias offline e registro de execução do PredictLM para checkpoints; não usar pan/zoom como substituto de animação de personagem. Busca local e regras são padrão. LLM CPU opcional sob demanda e fora do jogo somente se orçamento de RAM/CPU permitir, sem custos fixos.

**Entregar:** Prévia/exportação opcional e interface de dicas; capacidade de desligar totalmente módulos extras.

**Aceite:** Medir custo de mídia e inferência; desabilitar durante partida, sem baixar modelos ou dependências por padrão, sem inventar regra.

### BNO-027 · P0-GATE — Validação, empacotamento e publicação

**Dependências:** BNO-001, BNO-003, BNO-004, BNO-005, BNO-008, BNO-010, BNO-015, BNO-016, BNO-017, BNO-025  
**Arquivos de partida:** `play/windows/README.md`, `play/androidwork/README.md`, `release/versions.json`, `.github/workflows/`, `docs/remake/verification-br-063.json`  
**Executar:** Gate por plataforma e por escopo real da candidata: executar suíte e smoke, abrir EXE, verificar instalação e primeira missão/combate real quando autorizado, comparar desempenho e arte, testar rollback e hashes. Separar Windows de Android: um bloqueio Android não impede candidata privada Windows identificada, mas impede alegar release conjunta validada. Só promover main/release após autorização/gates; não incluir binários de terceiros sem direitos.

**Entregar:** Relatório de QA, manifesto de release, hashes, changelog, versão e evidência por plataforma.

**Aceite:** Zero regressões críticas conhecidas, testes registrados, não esconder bloqueios, nenhuma afirmação de 100% ou FPS não comprovada.

### BNO-028 · CONTÍNUO — Ledger, compact e continuidade

**Dependências:** nenhuma  
**Arquivos de partida:** `docs/remake/compact-work-063.md`, `docs/remake/asset-checkpoint-063.md`, `projeto privado`  
**Executar:** A cada lote registrar tarefa, diff/commit, fontes e hashes, comandos/testes, status e bloqueios; não refazer pesquisas/arte. Usar checkpoint como índice, referências só quando necessárias. Distinguir resultado local, teste sintético, teste em jogo, pacote privado e release pública.

**Entregar:** Checkpoint único com próximo ID pronto, evidências e caminho dos artefatos; JSON de execução atualizado.

**Aceite:** Não marcar concluído sem artefato e evidência; não duplicar tarefas; reavaliar HEAD antes de escrita.

## 5. Testes, distribuição e execução por lotes

**Lote A (base e segurança):** 001→002 e 003/004; 028 em todos os lotes. Reconciliar e recuperar antes de tocar na mídia. Se não houver Windows/aparelho, os testes reais ficam bloqueados, não fingir que foram feitos.
**Lote B (desempenho):** 005/006→007→008. Medir, corrigir, comparar; não expandir renderizadores ou dependências.
**Lote C (arte):** 009→010→011/012/013/016. Prioridade Garra e os vínculos externos faltantes; trabalhar por lacunas verificadas.
**Lote D (UX e Central BR):** 014→015/017→018→019/020/021/022. Preservar central existente. Dicas, regras e rotina não dependem de novos modelos de IA.
**Lote E (expansão e distribuição):** 023/024/025/026 conforme benefício e gates. 027 para cada pacote candidato, escopo e plataforma. Não esperar 100% do catálogo para corrigir bugs críticos, mas não publicar funcionalidades como completas sem evidência.

### Testes Windows — comandos do README, no ambiente correto

```powershell
# Dentro de play/windows, Windows x64, Python 3.11 + Tk,
# Visual Studio C++ x64, Windows SDK/FXC e fontes autorizadas.
python -m pip install -r requirements.txt
python scripts/generate_assets.py
python scripts/build_index.py
python scripts/build_video.py
.\assets\video\BnoDisplay.exe --window-test
python -m unittest discover -s tests -v
python tests/smoke.py
# Empacotamento: build_windows.bat, conforme README.
```

O build_index.py verifica a origem pinada. Não contornar hashes para aceitar um catálogo diferente. Scripts de geração do build não autorizam criar de novo artes já arquivadas. A suíte e WARP validam caminhos sintéticos; não abrem cliente online. Para Android, conferir pré-requisitos de [README](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/0e33b3fb4460223a6e56389c78a088cb0ca798bb/play/androidwork/README.md), usar a versão/base exata e `bash play/androidwork/test.sh deps base.apk` conforme o ambiente autorizado. Sem chave em arquivo público; não mudar assinatura para fingir atualização compatível.

### Matriz obrigatória de QA

| Área | Casos mínimos |
|---|---|
| Git/build | clean checkout, dependências, testes por plataforma, diff de migração, manifestos |
| Windows cliente | instalação existente, login oficial, seleção, primeira missão, batalha, foco, recuperação, retorno direto e fechamento |
| Render | mesma cena/Hz/resolução, sem processamento vs cada efeito, pressão/recuperação, frame pacing, latência, estabilidade |
| Cache | instalação sem arte, pacote certo/errado, reabertura idempotente, interrupção, download novo, rollback, disco insuficiente |
| Assets | ID/variante/timing/alpha/pivô/camada/oclusão; walk/idle/ataque/impacto/esotérica; mapa/portal/rota, fundos e cutscenes |
| UI | todas as abas, ações reais, DPI, teclado, tooltips, valores dinâmicos, alto contraste, overlay e F6–F11 |
| Central | BR, datas/reset/validade, fórmulas, moedas, prêmios condicionados, dados ausentes, duplicidade, importação |
| Rotina | estado real/nativo permitido, dependências, expiração, limites, cancelamento, sem gasto/ação não autorizada |
| Android | testes de portal/transporte/DEX, aparelho real, primeira missão, toque, resolução, segundo plano, logs, fechamento e retomada |
| Release | hash/assinatura, conteúdo permitido, changelog, versão, rollback, testes e evidência, atualização segura |

Definição de pronto: código/asset identificável, teste/observação relevante, relatório real e referência de commit/hash. Um recurso pode estar pronto offline e ainda não validado online. Nenhum indicador de progresso deve transformar arte preliminar ou ID apenas catalogado em integração. Gate por plataforma; o pacote público segue a main/release autorizada, a candidata privada não se confunde com ela. Não publicar recursos proprietários sem permissão, chaves ou sessões.

## 6. Fontes de continuidade e economia de tokens

- [Compact atual](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/compact-work-063.md) — preservar adendos e ler só módulos necessários.

- [Inventário visual](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/asset-checkpoint-063.md) e [verificação BR](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/verification-br-063.json) — fonte de estados e hashes.

- [UX](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/launcher-ux-063.md), [base de conhecimento](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/knowledge-base-063.md), [farm/regiões](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/881a9a16304ddf58304ed344ac741ac4b37764eb/docs/remake/farm-regions-063.md), JSONs correspondentes.

- [Checkpoint visual](https://chatgpt.com/space/page_b6aeb8e7a6a481918bea9574d16452ef) e [base privada](https://chatgpt.com/space/page_0244c0a554f08191a2bcd2191b59914c).

- [README Windows](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/0e33b3fb4460223a6e56389c78a088cb0ca798bb/play/windows/README.md) e [Android](https://github.com/W1CAPITAL/Better-Naruto-Online/blob/0e33b3fb4460223a6e56389c78a088cb0ca798bb/play/androidwork/README.md).

- Arte, vídeos de teste, documentação privada e ferramentas originais: procurar na Biblioteca apenas quando a tarefa precisar do arquivo. Não exportar dados pessoais ou binários indevidos.

**Protocolo Astra:** iniciar pela primeira tarefa pronta; checar status e evidência, implementar o menor diff que resolva o problema, rodar testes pertinentes, atualizar JSON e compact com resultado e limitações, salvar artefatos no local autorizado e avançar para a próxima dependência pronta. Não repetir plano ou usar múltiplos agentes para fazer a mesma análise; separar tarefas independentes e reconciliar diffs. Se a versão/HEAD mudou, atualizar snapshot. O plano não exige perguntar novamente sobre decisões já registradas. Quando houver bloqueio material (Windows/GPU, aparelho, acesso a cliente, arquivo privado, chave de distribuição ou autorização), não falsificar validação; continuar trabalho offline independente e registrar o gate bloqueado.

