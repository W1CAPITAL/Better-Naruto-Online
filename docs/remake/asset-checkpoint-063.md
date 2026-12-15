# Inventário de arte — checkpoint 0.6.3

## Lote 05 • integração privada BR

- Em `10000101` e `13104401`, a Garra das Águas recebeu efeitos em 115 imagens por modelo. Em `10000201` e `13104402`, o Olho das Chamas recebeu 56 por modelo. São 342 imagens. Há 17 ações de água e 18 de fogo, cada uma observada em dois modelos. As 70 combinações foram comparadas no Chromium. Uma ação pode atender a mais de uma técnica.
- Quatro arquivos externos receberam 53 imagens no total. Cura tem 3, Trombeta de Água tem 16, impacto de Flor da Fênix tem 13 e Tempestade Explosiva tem 21. O editor ignora a referência externa da sombra com o mesmo número de uma pose. Tempos, lógica e âncoras originais foram mantidos. Projéteis ausentes, como o da Bomba Gigante do Tubarão, seguem pendentes.
- Devastação Planetária foi tratada em 1080p, mantendo os 199 quadros, a ordem temporal e os 256 pacotes de áudio. A versão de origem é verificada por hash. É uma cena compatível.
- A prancha Kazemaru de hash `a66b3e754a1d026408f98467d9c367bd2e183707a5b021d7883db5e6bebca8d5` rendeu 44 poses de corpo e 19 recortes de efeitos. Estão em estudo, com transparência e âncoras revisáveis. O pacote de edição guarda as caixas e a matriz de origem ajustada. Os recortes continuam fora do cache automático.
- Na cópia de teste, 467 recursos ativos incluem a arte anterior. A migração de 0.6.2 para 0.6.3 preservou 458 e atualizou 9. Na nova abertura ocorreram zero gravações de mídia. Após restaurar, os hashes dos 667 arquivos coincidiram com a origem. O pacote atualizado e o completo resultaram em 1.945 arquivos de conteúdo idêntico.
- [Verificação BR](verification-br-063.json) e [teste no Windows](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49445673572). Os 77 testes automatizados e a abertura do EXE não medem o desempenho em batalha online.

### Conferência incremental BR

O leitor local de ZIP cruza 179 caminhos de batalha observados em BNO-Recursos-PC.zip com os modelos de luta e os vínculos PT de lançamento, preparo, tela, impacto e cena. Há 627 opções de unidade ou veste e um grupo separado para técnicas sem dono identificado. As contagens abaixo incluem referências compartilhadas. Um caminho presente ainda precisa de verificação de formato, versão e hash. O leitor acompanha o projeto como HTML separado.

| Identificador | Referências localizadas | Modelo de luta presente |
|---|---:|---|
| Garra das Águas 10000101 | 6 de 17 | Sim |
| Olho das Chamas 10000201 | 8 de 21 | Sim |
| Vento 10000301 | 3 de 19 | Não |
| Relâmpago 10000401 | 2 de 18 | Não |
| Terra 10000501 | 5 de 19 | Não |
| Naruto inicial 11000101 | 2 de 4 | Não |
| Sasuke inicial 11000201 | 2 de 5 | Não |
| Sakura inicial 11000301 | 5 de 8 | Não |
| Madara Edo 11011721 | 0 de 5 | Não |
| Sasuke Rinne 11000281 | 0 de 5 | Não |
| Naruto dos Seis Caminhos 11012141 | 0 de 6 | Não |

Teste com a exportação real, um caminho PT sintético, um caminho EN descartado, um ZIP inválido e a exportação CSV. [Como reproduzir](../../play/windows/central_br/README.md).

## Histórico de produção

Este inventário registra a arte preparada separadamente do código. As pranchas são preliminares e não representam integração funcional, animações completas ou uma nova versão executável. Os arquivos de arte permanecem no acervo privado do projeto.

## Recursos registrados

| Recurso | Estado | Bytes | SHA-256 |
|---|---|---:|---|
| Naruto — 16 poses | Prancha preliminar | 2068077 | `f21ef366e0e50d112e76f8ad3d6661bc368e43500a7ec63cbf0215a2d6d3a179` |
| Lobo — 16 poses | Prancha preliminar | 1849137 | `cd411978c87711a26cfafbb19db9385d5127a830d55053636ff804ebfe1f2937` |
| NPCs (comerciante, cozinheiro, guarda, ferreiro) | 16 poses/vistas preliminares | 1569895 | `89016ca0274ddd075eb2a1a23f5267958d9f86c1e8e85434c979692c0600ede2` |
| Ícones de interface em português | Prancha preliminar | 2780880 | `832573f3aa3ff5f67f16cfb44c70bfd8491b7ee11697c3d358471df8e61d0bf7` |
| Interface de personagem e inventário | Referência visual, valores ilustrativos | 2620535 | `44f0a86e726e164cad72e33756cf5e061776d7362c69efbe7098965ce568abda` |
| Capas: Ilusão Infinita, Luta pelo Pódio, Fukurokumaru e Recrutar/Baús Ninja | Prancha preliminar | 3320289 | `d5d67f22411e0d2ea5c273de614a0a710a073ae47b03b32acfcf1643764551d4` |

## Continuidade e controle de duplicação

- Consultar o catálogo, o inventário, as pranchas e a versão do cliente antes de gerar arte.
- Identificar cada recurso pelo ID original, ação, variante, arquivo e hash. Não contabilizar uma nova ilustração do mesmo recurso como cobertura adicional.
- Reaproveitar os sprites, mapas, efeitos e elementos de interface já existentes. Gerar somente lacunas ou correções identificadas.
- Priorizar extração, separação, transparência, alinhamento, metadados, animação, mapeamento e testes antes de substituir recursos no cliente.
- Preservar os atributos e habilidades originais, colisões e navegação dos mapas, valores dinâmicos, botões e interações da interface. Não fixar os valores de exemplo das pranchas no cliente.
- Atualizar o inventário após cada lote, distinguindo arte de referência, asset recortado, asset mapeado, asset integrado e asset testado.
- Ativação automática e publicação de executáveis somente após integração e verificação de compatibilidade; este registro não altera a main nem a release.

## Pendências

O lote de NPCs, ícones, personagem/inventário e capas foi arquivado. Garra das Águas e efeitos elementais repetidos não foram contabilizados como novos recursos. Recorte, mapeamento aos arquivos originais, integração e testes permanecem pendentes. Nenhuma nova execução, build ou release foi validada neste checkpoint.


## Lote 04 — recorte offline com âncoras (14/12/2026)

Os ZIPs 0.6.2 (419004390 e 331172215 bytes) e a prancha existente Garra das Águas Kazemaru (3379995 bytes) foram materializados novamente pela Biblioteca. O container funcionou antes da materialização, mas retornou ClientError duas vezes após a cópia; não houve leitura de ZIP, cálculo de hashes dos arquivos, recorte real ou teste local. IDs da Biblioteca permanecem privados no checkpoint. Não foi gerada nenhuma prancha duplicada.

Implementação de desenvolvimento: `play/windows/actor_atlas.py` cria ZIP de staging neutro a partir de PNG com hash SHA-256, caixas e âncoras explicitamente informadas, separa corpo e VFX, preserva alpha visível e posição relativa sem redimensionar, rejeita opacidade integral, células vazias, sobreposição, corte de pixels e tamanho excessivo, registra hashes dos PNGs e poses distintas. Não escreve no cache, não atribui IDs do jogo e não produz `acoes.json` de ativação. Testes de regressão em `play/windows/tests/test_actor_atlas.py` foram escritos, mas não executados. O atlas existente de efeitos continua separado. Próximo: abrir as fontes recuperadas, conferir transparência/isolamento, fornecer caixas reais e âncoras, executar testes, extrair IDs e ações do MME original e só então produzir pacotes compatíveis. Nenhuma release ou main alterada.
