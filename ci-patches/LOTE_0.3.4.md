# Lote 0.3.4 — Flash Loader Monitor

## Evidencia visual

A imagem enviada mostra o proprio carregador Flash exibindo `[flash/server/NarutoServer.swf] Completado`. Outros videos mostram nomes de XML, CFG e SWF na faixa inferior durante a inicializacao. Isso comprova o nome logico e o estado visual de carregamento, mas nao garante que o CDP tenha acesso ao corpo binario.

## Referencias analisadas

- Chrispsz/naruto-online-launcher: MIT; usa Electron `session.webRequest` para registrar sub-recursos e um `StallDetector` para falhas SWF. E uma referencia arquitetural. O Better inicia um processo CefSharp externo e nao possui o objeto Electron Session desse processo.
- glennhenry/Naruto-Online-Server: documenta `resource.cfg`, mapa de versoes/arquivos e cabecalho falso de SWF. O README declara que o emulador ainda nao acompanha movimento, acoes, NPCs ou portais. Nao foi encontrado LICENSE, entao seu codigo nao foi copiado.
- glennhenry/Naruto-Online-Browser: wrapper Electron 11.5 / Chromium 87 / PPAPI antigo, com riscos de seguranca documentados pelo proprio autor.
- SirSpengler/Optimized-Launcher: somente README, .gitignore e configuracao de funding; sem codigo-fonte para reutilizar.

## Implementacao

- A pagina Inspector e criada antes de iniciar o processo do jogo.
- A descoberta DevTools comeca imediatamente depois que o processo e iniciado, reduzindo a janela em que os primeiros recursos poderiam passar sem observacao.
- A linha do tempo classifica SWF, CFG, XML, JSON estatico, JS, CSS, imagem, audio, video, fonte, textura e pacote.
- Cada evento pode mostrar solicitado, resposta, concluido ou falha, status HTTP, bytes e duracao.
- `loader_events.json` e incluido no ZIP.
- SWF ZWS padrao pode ser preservado do cache quando o tamanho e verificavel.
- O cabecalho Naruto obfuscado `ZWS 00 FF FF FF FF` e identificado.
- Se o CDP fornece o corpo SWF completo, a resposta obfuscada e salva como bytes originais em `.swf.obfuscated`, sem deobfuscacao.
- Se o cabecalho aparece dentro de um blob de cache sem limite de tamanho confiavel, apenas o candidato e contado; nao se extrai um intervalo arbitrario.

## Limites

A timeline depende dos eventos que o CEF publica via DevTools. O Flash PPAPI pode usar rede propria fora do CDP. Nesses casos, o carregador pode mostrar `Completado` enquanto o Inspector nao recebe um evento de rede. A proxima captura real deve confirmar se `NarutoServer.swf` aparece na timeline.

## Testes locais

- Launcher: 19 testes
- Inspector: 46 testes
- PC Mod: 12 testes
- Total: 77 testes aprovados
