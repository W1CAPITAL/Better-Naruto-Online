# BNO Play 0.6.6 · Checkpoint Windows BR

Atualização de revisão offline em [Mapas, protagonistas e cutscenes BR](checkpoint-mapas-cenas-br.md).

## Protagonistas

| Personagem | Verificado em arquivos enviados | Falta confirmar |
|---|---|---|
| Dançarina dos Ventos | 72 imagens e 42 ações de vila. Efeitos BR da Dança Inspiradora e do Jutsu Redemoinho. | Modelo-base de luta e esotéricas em partida |
| Lâmina das Trevas | 61 imagens e 42 ações de vila no modelo-base. Veste 13105204 com 286 imagens e 173 clipes de luta, além de 128 imagens de vila. | Modelo-base de luta e esotéricas em partida |
| Punho de Pedra | 71 imagens e 42 ações de vila, uma imagem na ficha e o gradiente de ativação da Super Técnica do Punho Rochoso. | Modelo-base de luta e esotéricas em partida |

A aplicação ocorre no cache local com o tema ativo e o jogo fechado. Os modelos-base de luta 10000301, 10000401 e 10000501 não apareceram com os caminhos e os dados esperados nos acervos BR, OSSIA e Kaguya examinados. Os arquivos de caminhada e de ficha têm ações próprias. Quando o cliente gravar um modelo-base de luta válido no cache, o launcher tenta aplicar os materiais às poses desse mesmo arquivo na próxima abertura. As assinaturas esperadas, o comprimento fixo, a sequência de ações e a proteção contra congelamento continuam sendo exigidos. Se o arquivo vier em outro formato, fica de fora. As esotéricas possuem recursos externos próprios. Os três efeitos verificados nesta edição conservam seus dados de movimento, alfa e dimensões na transição.

A [matriz](verification-br-066.json) registra os hashes dos SWFs de entrada conferidos, a quantidade de imagens e, quando aplicável, os tempos e clipes. Os testes de unidade também cobrem primeira carga do cache e restauração. A cobertura de teste dos três modelos-base de luta usa dados sintéticos, pois os SWFs BR correspondentes ainda faltam nas capturas.

## Hermes Ninja

**Central BR → Hermes Ninja** abre diagnóstico, busca de eventos BR, análise do perfil da Central e medição. [Uso e arquitetura](hermes-ninja-066.md).

Localização do código e linguagens

| Área | Código na main |
|---|---|
| Launcher, diagnóstico, scanner, cache e perfis | Python em `play/windows/bno` e `play/windows/launcher.py` |
| Renderização e coleta de quadros | C++ e HLSL em `play/windows/video` |
| Central BR e comparadores offline | HTML, CSS e JavaScript em `play/windows/central_br` |
| Metadados, casos de teste e compilação | JSON, Python e GitHub Actions em `docs/remake`, `play/windows/tests` e `.github/workflows` |

## Validação e retomada

107 testes locais e abertura das oito telas com o diálogo do Hermes. A amostragem de vídeo passou com uma sequência reproduzida de contadores. O Windows x64 passou nos testes de janela, renderização Direct3D, abertura e fechamento do EXE. [Execução no GitHub Actions](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49501502143). A prévia comparativa foi verificada no Chromium em larguras de 390 e 1280 pixels. O teste de restauração devolveu os 667 arquivos da captura aos hashes de origem. Uma partida BR é a próxima verificação para os modelos-base e efeitos que aparecem sob demanda. Em caso de arquivo ausente, registrar ID, build, caminho, SHA-256 e ação em uso. Usar os arquivos locais obtidos pelo fluxo normal do cliente.
