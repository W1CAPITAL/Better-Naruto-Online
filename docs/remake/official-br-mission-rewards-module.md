# Módulo de recompensas globais de missões — BR

## Entrega desta rodada

Foi criada uma biblioteca Java 21, independente do cliente, com política configurável, processamento de evento de conclusão autoritativa e contrato de integração com inventário/correio do servidor. O pacote inclui testes e workflow para gerar ZIP.

Branch: `feature/br-mission-rewards-module`  
Base: `main` em `f833b19bca3c9a8500edb53315ab5ade18aacb81`.

## Política solicitada

- Tipos incluídos: MAIN, SIDE, ELITE, DAILY, ACTIVITY e OTHER (`missions.types=ALL`).
- Pacote-base: aplicado uma vez por personagem/ID de missão durante o evento.
- Bônus de fase: 100.000 cupons no primeiro clear autoritativo de cada fase.
- Baú de missão: 1.000 cupons quando o servidor confirma que o baú foi resgatado.
- Entrega padrão: MAIL; pode ser alterada para INVENTORY.
- Janela configurada: 25/12/2026, 00:00:00–23:59:59 (America/Sao_Paulo).
- Pílulas por faixa: 18190001 para níveis 1–59; 18190002 para 60–79; 18190003 para 80–99.

## IDs incluídos no pacote-base

Os IDs abaixo vêm do inventário e da análise histórica do cliente, em versões mistas; devem ser confirmados no catálogo da versão exata do servidor BR antes de ativar:

- 11400005 — item de experiência da personagem principal.
- 10190318 — comida/experiência de ninjas.
- 10190196 — Licença de Transporte.
- 13500002 — Insígnia de Proteção da Aldeia da Folha.
- 18190001, 18190002 e 18190003 — pílulas de nível por faixa.

O item 10800074 foi deliberadamente deixado fora do pacote automático porque sua transformação/efeito no nível 60 não foi confirmada na build BR atual.

## Recompensas adicionais sem ID confirmado

O arquivo de política inclui chaves simbólicas para:
- Moedas SOL e LUA.
- Selamento.
- Giro gratuito de recrutamento.
- Material de artefato.
- Material dos Oito Portões.
- Poção de Ajuda Ninja.
- Fragmento de ninja.

O adapter oficial deve mapear cada chave ao catálogo real da versão BR. Se alguma chave não puder ser resolvida, deve rejeitar a transação inteira. Não inventar IDs.

## Garantias do núcleo

- Só processa missão com `serverValidated=true` e `success=true`.
- Nunca confia em resultado enviado pelo cliente.
- Chaves de idempotência separadas para missão, primeira conclusão de fase e baú.
- Repositório deve persistir ledger e entrega em uma única transação.
- Configuração inicial vem desabilitada e em dry-run.
- Rejeita fora da janela e chaves de catálogo desconhecidas.

## Limite crítico: adapter do servidor oficial

O código-fonte/backend proprietário do servidor oficial BR, seu schema, o hook de missão, a API de inventário e o serviço de correio não estão presentes no repositório ou nos anexos. A autorização administrativa informada pelo usuário é respeitada; a lacuna é técnica, não de autorização.

O repositório público `glennhenry/Naruto-Online-Server` é um emulador EN incompleto, baseado em Kotlin/MongoDB, que declara interações ainda quebradas. Ele não é o backend oficial BR e não foi usado como alvo de implantação.

Portanto, o JAR deste pacote é o núcleo + contrato SPI. Para funcionar no servidor oficial, a equipe que possui o backend precisa implementar `RewardRepository` com o banco, inventário, correio e catálogo nativos. O pacote não deve ser carregado no servidor de produção sem esse adapter e validação em staging. Não houve alteração nem concessão real na conta S728.

## CI e artefato

Workflow: [Build BR Mission Rewards Adapter](../../actions/workflows/official-br-mission-rewards.yml)  
O workflow compila com Java 21, executa os testes e publica o ZIP como artifact.

## Próximo passo técnico

Receber o módulo/backend oficial BR (ou contrato documentado de evento de missão, catálogo, inventário, correio e transação) para escrever o adapter real. Sem isso, não declarar deploy plug-and-play nem afirmar que as recompensas foram concedidas.

## Resultado de build — 15/12/2026

- GitHub Actions run: [49593635275](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49593635275) — **success**.
- O log confirmou `PASS: 8 reward module test groups`.
- JAR compilado com JDK 21; ZIP empacotado e enviado como artifact `BNO-Official-BR-Mission-Rewards-Adapter-1.0.0`.
- Artifact ID: `16903754686`.
- SHA-256 do ZIP do módulo extraído e validado: `42c38b25d382b1328e65466a100c5a853e117e4854223f0cb17a822ed7d7462f`.
- Tamanho do ZIP do módulo: 46.769 bytes; 32 entradas; CRC de todos os membros aprovado.
- Download: artifact do workflow acima. O arquivo final também foi materializado nesta conversa como `BNO-Official-BR-Mission-Rewards-Module-1.0.0.zip`.

**Importante:** build/teste aprovado valida o núcleo e seu contrato SPI. Não valida integração ao backend proprietário, nem credita itens em S728. O evento permanece desabilitado e em dry-run na configuração entregue.
