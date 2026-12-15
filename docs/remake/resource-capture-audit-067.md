# Auditoria de aquisição de recursos BR — lote 01 (15/12/2026)

## Resultado honesto desta rodada

O objetivo foi consolidar a coleta necessária para o remake a partir do checkpoint, da branch autorizada, da implementação Windows 0.6.7 e dos arquivos enviados. **Nenhum recurso novo foi extraído nesta rodada**: o ambiente de processamento devolveu `ClientError` ao tentar abrir `/mnt/data`, e o agente não tem acesso remoto ao processo do jogo nem ao cache vivo do Windows. Os ZIPs enviados continuam anexados à conversa; seus bytes não foram reprocessados nem tiveram hashes recalculados nesta rodada. Não inventar contagens, hashes ou arquivos extraídos.

## Fontes consultadas e proveniência

- Checkpoint persistente: `page_b6aeb8e7a6a481918bea9574d16452ef`.
- Branch autorizada `feature/play-win-063-effects`: HEAD observado `0465f01b03a5a00b0d751fd8cc77a4629afd09e2`; o catálogo de cutscenes e os lotes anteriores foram relidos.
- `integration/play-br-064`: comparação com a branch feature mostrou 4 commits à frente e 1 atrás; merge-base `86195cb2db2ca7cb4c2de2d091844af2a1ea99bb`.
- `main`: comparação com a branch feature mostrou divergência (24 commits à frente, 1 atrás; mesmo merge-base `86195cb2db2ca7cb4c2de2d091844af2a1ea99bb`). **Não fazer merge, cherry-pick, reset ou force-push nesta rodada.** A main contém a evolução 0.6.7 do scanner e documentação de captura, mas isso não autoriza sobrescrever a branch de desenvolvimento.
- Branch `build/hermes-win-067-br`: 12 commits à frente de `integration/play-br-064`; tratada como distribuição candidata separada.
- Anexos recebidos nesta conversa: `BNO-Scraper-Completo.zip` (181.095.403 bytes), `BNO-0.6.7-Cache-BR.zip` (25.680.474 bytes), `BNO-Play-0.6.7-Windows-BR-Camadas.zip` (492.262.765 bytes) e `BNO-PC-recursos(1).json` (10.728.601 bytes). Os tamanhos vêm dos metadados do upload; nenhum SHA-256 foi calculado nesta rodada.

## O JSON enviado não é a captura de mídia

O resumo de `BNO-PC-recursos(1).json` declara origem `Catálogo mobile`, referência `Mobile PT 9.44 Build 300`, 57.806 caminhos e 8.344.500.149 bytes declarados, mas 0 identificados, 0 com bytes, 0 bytes observados e 0 recuperados. É uma lista de nomes/tamanhos, não contém os arquivos binários e não comprova coleta do PC. fileciteturn431file1

O ZIP `BNO-Scraper-Completo.zip` é a fonte de mídia relevante e já foi enviado. Uma inspeção anterior na conversa relatou 1.694 entradas, mas a contagem **não foi revalidada nesta rodada**. Não usar essa contagem como evidência atual até abrir o ZIP, validar CRC, contar arquivos e gerar SHA-256 por membro.

## O que o BNO 0.6.7 realmente faz

A leitura do código e da documentação da main confirmou:

1. **Mais → Recursos → Exportar tudo em ZIP** exporta a captura/pasta/cache local que o scanner consegue reconhecer. Se só o catálogo mobile estiver carregado, a interface procura o cache do PC e pode pedir a pasta.
2. O ZIP completo ignora busca, filtros e paginação e grava `resources/`, `inventario.json` com SHA-256 e `registros.json` com estados observados.
3. O botão não baixa o catálogo inteiro nem força o jogo a solicitar recursos. Ele exporta o que já está presente no cache local e é reconhecido pelo scanner.
4. O scanner procura perfis CEF conhecidos em AppData, pastas locais/portáteis e layouts `Browers/Cache`, `Browsers/Cache`, `Browser/Cache`, `App/Cache`, `EBWebView`, `Cache` e `Cache_Data`; ignora pastas de GPU, shader e service worker.
5. A leitura é restrita ao formato CEF em blocos, caminhos presentes no índice interno e URLs do host `cdnnaruto-pt.oasgames.com` com resposta HTTP 200. Limites atuais: objeto de até 32 MiB, blocos de até 128 MiB e índice de até 8 MiB. Arquivos maiores, caminhos fora do catálogo, outros hosts, formatos de cache diferentes e recursos que ainda não foram carregados pelo cliente podem ficar de fora.
6. Não há coleta remota do jogo nem varredura automática de todo o universo de conteúdo. A descoberta de perfis pode ser repetida; isso não equivale a percorrer mapas, ninjas, eventos e habilidades ou a baixar recursos ausentes.

A documentação 0.6.7 registra um teste de exportação com 1.354 arquivos reconhecidos e 196.489.094 bytes de conteúdo de captura; 109 testes locais e teste de interface Windows. Isso é evidência do pacote de teste, não prova de que o ZIP particular enviado pelo usuário tenha o mesmo conteúdo ou de que o jogo BR inteiro esteja coberto.

Referências técnicas:
- `play/windows/bno/cache_export.py`
- `play/windows/bno/inventory_view.py`
- `play/windows/tests/test_cache_export.py`
- `docs/remake/entrega-windows-067.md`
- `docs/remake/cache-br.md`
- `docs/remake/verification-windows-067.json`

## Lacunas do remake já confirmadas

| Área | Cobertura confirmada | Falta |
|---|---:|---|
| Vídeos de batalha | 42 caminhos / 55 referências catalogadas; 1 vídeo com derivado UHD offline | 41 vídeos sem remaster; nenhuma cutscene validada em partida; cenas narrativas fora do índice também pendentes |
| Mapas da revisão | 320/625 blocos presentes nos cinco mapas | 305 blocos ausentes; 30/143 do Norte da Folha |
| Protagonistas 0.6.6 | poses de vila e algumas vestes/efeitos | SWFs-base de luta 10000301, 10000401 e 10000501; vestes 13104403, 13104404 e 13104405; esotéricas por confirmar em partida |
| Garra das Águas/Kazemaru | atlas, 44 poses e 19 recortes de efeito em estudo | associação dos recortes a ações BR e confirmação do modelo/efeitos originais em combate |
| Outros ninjas/variantes | catálogo com 627 opções de unidade/vestes e 4.364 ações | a referência não prova que cada binário tenha sido baixado; 20 habilidades sem vínculo de unidade confirmado no catálogo de cutscenes |

## Protocolo de aquisição necessário

A coleta deve ocorrer pelo fluxo normal do cliente oficial, sem credenciais, cookies, chamadas autenticadas paralelas ou alterações de servidor:

1. Localizar o perfil CEF correto em **Visual e música → Localizar cache**; usar **Atualizar** para redescobrir perfis.
2. Carregar recursos em grupos dentro do jogo: mapas/vilas/interiores; telas de ninjas e vestes; NPCs e lojas; eventos e atividades; depois batalhas por ninja/variante.
3. Para cada ninja/variante que realmente possua as ações, fazê-lo aparecer em batalha e acionar ataques, técnicas, perseguições, passivas e esotéricas. A simples presença no catálogo não carrega os SWFs ou efeitos externos.
4. Depois de cada grupo, exportar **Exportar tudo em ZIP**. Guardar o ZIP e seu JSON de inventário; não substituir a captura anterior. Comparar novos caminhos e hashes com o lote anterior para evitar duplicação.
5. Se o cache estiver bloqueado enquanto o cliente roda, tentar novamente depois de fechar somente o cliente; manter o launcher aberto. Não encerrar a sessão do jogo à força nem copiar bancos de perfil, cookies ou dados de autenticação.
6. Validar cada lote por CRC do ZIP, quantidade de membros, tamanho, SHA-256, caminho/build, ID de ninja/habilidade/ação e formato. Arquivos sem associação confirmada ficam em quarentena de revisão, não são integrados.

## Próxima execução concreta

Quando o ambiente de arquivos estiver disponível, reabrir **o ZIP já anexado** `BNO-Scraper-Completo.zip`, validar sua integridade e produzir:
- manifesto de todos os membros com caminho, extensão, bytes e SHA-256;
- contagens por categoria (modelos de luta/vila/ficha, NPCs, efeitos MME, mapas/tiles, áudio, FLV/F4V, SWF/CFG/XML/JSON);
- cruzamento por build, ID e ação com o catálogo BR/PT;
- lista de recursos novos, duplicados, incompatíveis e ausentes;
- pacotes privados por categoria para revisão, sem enviar binários do jogo ao GitHub.

Depois, a captura viva deverá completar somente as lacunas identificadas. Não declarar cobertura total com base no catálogo, em screenshots ou em uma única exportação.

## Estado desta rodada

- Checkpoint, branch feature, integração, main e documentação 0.6.7 consultados.
- Código de exportação e limites do scanner auditados.
- JSON de catálogo mobile lido e classificado corretamente como metadados.
- ZIPs binários anexados, mas não reabertos: **bloqueio do ambiente de processamento (ClientError)**.
- Nenhum arquivo de mídia novo extraído, nenhum hash de mídia recalculado, nenhum recurso integrado, nenhum teste de jogo executado, nenhuma release publicada.
