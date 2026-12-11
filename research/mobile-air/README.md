# Captura Mobile AIR — Naruto Online 1.3.20

Documentacao da captura privada associada ao APK Naruto Online Mobile / Storm Privado 1.3.20 (Adobe AIR 51.1).

## Inventario confirmado no ZIP privado

- 669 entradas no ZIP: 667 recursos + manifest.json + LEIA-ME.
- 667 recursos completos, sem transferencias pendentes.
- 50.347.018 bytes de recursos armazenados.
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

Builds mais representados: PT_NarutoAlpha6.00Build300 (460), 6.93Build300 (41), 8.06Build304 (29) e 9.44Build300 (21). A captura mistura versoes.

## AIR / Stage3D

O application.xml do APK confirma AIR 51.1, versao 1.3.20, Stage3D, renderMode direct, tela cheia, landscape e aceleracao de hardware Android. O SWF do wrapper contem simbolos para graphicsScale, graphicsFPS, graphicsFSR, setFPSChoice, setFSR, targetFPS, applyScale e updateQuality. A presenca dos simbolos nao prova funcionamento em todos os dispositivos.

## FSR 1

O APK inclui AMD FidelityFX Super Resolution 1 FP32 EASU/RCAS. O teste embarcado reporta tres fixtures com erro maximo 0 e copia GPU correspondente, mas foi executado com llvmpipe/Mesa. O proprio resultado declara android_device_tested=false e frame_generation=false.

FSR 1 e upscaling espacial, nao geracao de quadros. Pode ajudar quando a GPU e o gargalo, mas nao garante FPS dobrado. Validar em hardware Android real.

Upstream: https://github.com/GPUOpen-Effects/FidelityFX-FSR (MIT; preservar avisos de copyright/licenca ao redistribuir codigo).

## Distribuicao

Este repositorio publica documentacao e estatisticas, nao os binarios proprietarios SWF, imagens, sons, PKG ou configuracoes do jogo. Os 667 recursos e seus hashes estao no ZIP privado original; mantenha-o localmente e nao redistribua conteudo do jogo sem autorizacao dos titulares. A contagem descreve apenas os recursos capturados, nao a totalidade de mapas ou sistemas do jogo.
