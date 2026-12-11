# Lote 0.3.3 — Inspector e captura Flash

## Evidencias do ZIP enviado

A captura anterior tinha 27 requisicoes HTTP, sendo 16 Script, 8 Image, 2 Stylesheet e 1 XHR. Os corpos API e POST estavam zerados. O classificador nao aceitava JS/CSS como estaticos e nao reconhecia /api/game/gbox-news (text/javascript) nem /lunbo/weget/api.php (text/html) como candidatos de resposta. O ZIP tambem nao continha os 8 arquivos de imagem mencionados no relatorio.

A lista TCP mostrou conexoes CEF em portas 843, 6001 e 80, mas nao trouxe payload. A conexao do processo principal para 127.0.0.1:9222 era loopback, nao prova de conexao ao servidor de jogo. Nao havia requisicao SWF observada no events.json.

## Implementacao 0.3.3

- Captura estaticos JS/CSS e formatos Flash, imagem, audio, video, fonte e textura.
- Reconhece recursos por MIME quando a URL nao tem extensao.
- Detecta endpoints /api/ e /api.php, incluindo respostas JSONP.
- Recupera corpos POST JSON/form via Network.getRequestPostData quando hasPostData esta presente.
- Exclui o caminho Cloudflare challenge da captura de corpos e mascara o caminho no relatorio.
- Adiciona scanner passivo e limitado de cache CEF/Flash para extrair SWFs FWS/CWS reconheciveis.
- Adiciona diagnostico de modulos e flags CEF/Flash sem exportar caminhos completos.
- Corrige a copia recursiva dos arquivos ao salvar e gera manifest.json com SHA-256 e arquivos ausentes.
- Omite o IP local no JSON TCP exportado.

## O que nao e afirmado

A captura recebida nao prova que o jogo entrou na tela de gameplay nem que um SWF foi solicitado. O Inspector precisa de uma nova captura feita depois do login e com a tela do jogo carregada. Portas TCP nao sao suficientes para identificar o protocolo ou afirmar que um endpoint e o servidor do jogo.

O PC Mod continua sendo automacao local de teclado/mouse. Teleporte real, velocidade global do jogo, edicao de nivel e desbloqueio de sistemas podem depender do estado autoritativo do servidor; este lote nao promete alterar esse estado.

## Testes locais

- Launcher: 18 testes
- Inspector: 37 testes
- PC Mod: 12 testes
- Total: 67 testes aprovados
