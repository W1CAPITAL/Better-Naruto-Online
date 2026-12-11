# Captura Mobile AIR — Naruto Online 1.3.20

Documentacao da captura privada associada ao APK Naruto Online Mobile / Storm Privado 1.3.20 (Adobe AIR 51.1). Esta analise e usada como referencia para desenvolver e validar o Scraper da versao Windows.

## Dois conjuntos diferentes

| Conjunto | Quantidade | Significado |
|---|---:|---|
| Captura mobile | 667 recursos | Arquivos efetivamente presentes no ZIP |
| Catalogo `resource.cfg` | 57.806 entradas | Recursos versionados listados pelo cliente |

O catalogo declara **8.344.500.149 bytes** (8,34 GB decimais / aproximadamente 7,77 GiB). Isso nao significa que 8,34 GB tenham sido baixados. O ZIP mobile contem cerca de 50,35 MB de recursos.

Veja [resource-cfg-summary.json](resource-cfg-summary.json) para o resumo verificavel de categorias, extensoes e builds, e [Armazenamento e catalogo](../../docs/GITHUB_STORAGE.md) para localizar o indice completo no checkpoint e espelhar recursos.

## Inventario confirmado no ZIP

- 669 entradas: 667 recursos + manifest.json + LEIA-ME.
- 667 recursos completos, sem transferencias pendentes.
- 50.347.024 bytes recalculados diretamente no ZIP; o manifesto original reportava 50.347.018 bytes (diferenca de 6 bytes).
- Origem: 663 upstream, 2 kaguya, 1 air, 1 storm.

| Tipo | Quantidade |
|---|---:|
| JPG | 209 |
| SWF | 170 |
| PNG | 125 |
| CFG | 78 |
| XML | 75 |
| PKG | 5 |
| MAP | 4 |
| BMP | 1 |

Builds mais representadas: PT_NarutoAlpha6.00Build300 (460), 6.93Build300 (41), 8.06Build304 (29) e 9.44Build300 (21). A captura mistura versoes; cada recurso deve ser interpretado com sua propria tag.

## resource.cfg

- Build derivada de `entry.swf`: `PT_NarutoAlpha9.44Build300`.
- 57.806 entradas validas; zero rejeitadas pelo parser.
- 8.344.500.149 bytes declarados.
- 5 pacotes e 87 itens no XML de pacotes.
- 46.900 entradas ainda apontam para `PT_NarutoAlpha6.00Build300`; nao force a tag do `entry.swf` em todos os recursos.

Categorias: 10.983 Flash, 25.558 imagens, 18.032 mapas/cenarios, 2.553 configuracoes, 237 audio, 438 outros e 5 pacotes. A extensao `.swf` aparece em 11.299 entradas; parte dos SWFs esta classificada em caminhos de mapa/cenario, por isso a contagem por extensao difere da categoria Flash.

## AIR / Stage3D e FSR

O `application.xml` do APK confirma AIR 51.1, versao 1.3.20, Stage3D, `renderMode=direct`, tela cheia, landscape e aceleracao de hardware Android. O SWF wrapper contem simbolos relacionados a `graphicsScale`, `graphicsFPS`, `graphicsFSR`, `setFPSChoice`, `setFSR`, `targetFPS`, `applyScale` e `updateQuality`. A presenca dos simbolos nao prova funcionamento em todos os dispositivos.

O APK inclui AMD FidelityFX Super Resolution 1 FP32 EASU/RCAS. A validacao embarcada reporta tres fixtures com erro maximo 0 e copia GPU correspondente, mas foi executada com llvmpipe/Mesa. O resultado declara `android_device_tested=false` e `frame_generation=false`. FSR 1 e upscaling espacial, nao geracao de quadros; nao garante FPS dobrado.

Upstream: https://github.com/GPUOpen-Effects/FidelityFX-FSR (MIT; preservar avisos de copyright/licenca ao redistribuir codigo).

## Analise estatica e economia

Foram analisados 170 SWF e 75 XML: 18.860 nomes de metodos/traits, 9.252 classes, 26.602 traits e 2.714 modulos ABC. O inventario encontrou referencias a cupons, lingotes, lojas, recargas/recompensas, configuracoes Moon/Sun e vestes. Essas referencias sao simbolos/configuracoes do cliente, nao prova de saldo ou logica autoritativa do servidor.

- [Economia, lojas e progressao](../../docs/ECONOMIA_E_PROGRESSAO.md)
- [Lote PC Scraper 0.4.0](../../docs/LOTE_0.4.0.md)

## Arquivos completos do checkpoint local 0.4.0

O checkpoint recuperado inclui, em `source-0.4.0/research/mobile-air/`:
- `resource-catalog.json.gz`: indice das 57.806 entradas;
- `catalog-viewer.html`: visualizador offline com pesquisa e exportacao CSV;
- `mobile-air-manifest.json.gz`: manifesto e SHA-256 dos 667 recursos;
- `mobile-capture-analysis.json.gz`: analise metadata-only dos SWF/XML;
- `feature-index.json.gz`: indice de funcoes/classes/traits e referencias de sistemas;
- `FEATURE_INVENTORY.md`: inventario legivel.

Esses arquivos estao no checkpoint local e ainda nao estao todos versionados na `main`. O resumo publico esta em [resource-cfg-summary.json](resource-cfg-summary.json).

## Limites

- O catalogo lista recursos; nao os baixa automaticamente.
- A captura mobile nao e uma captura completa de gameplay PC.
- Nomes de funcoes/comandos sao evidencias do cliente, nao uma especificacao completa do backend.
- Ryo e a semantica exata das referencias Moon/Sun nao foram confirmados nesta amostra.
- A ausencia de um identificador na captura parcial nao prova que o sistema nao exista.
- Os binarios do jogo nao sao publicados em massa no repositorio. O mirror deve permanecer local/armazenamento autorizado ate que direitos e quotas sejam verificados.
