# Auditoria das referencias Flash e launcher

## Chrispsz/naruto-online-launcher

Repositorio MIT. O `src/network/inspector.js` usa `session.webRequest.onBeforeRequest` e `onResponseStarted` para observar recursos de uma sessao Electron. `src/app/StallDetector.js` usa `onCompleted` e `onErrorOccurred` para identificar falhas SWF e travamentos do carregador.

Aplicacao no Better:
- adotar o conceito de timeline e eventos de falha/conclusao;
- nao copiar captura de cookies, JWTs ou headers de autenticacao;
- o Better atualmente hospeda um processo CefSharp externo, portanto nao pode chamar diretamente o objeto Electron Session do Shinobi.

## glennhenry/Naruto-Online-Server

O README identifica um emulador ainda incompleto: movimentacao nao acompanhada pelo servidor, acoes em grande parte sem implementacao, sem NPCs e portais. O codigo de assets descreve:
- `resource.cfg` comprimido em LZMA com mapa AMF de versoes/arquivos e XML de pacotes;
- mapa com caminho, versao/tag e tamanho dos assets;
- cabecalho falso de SWF Naruto iniciado por `ZWS`, versao zero e tamanho `FFFFFFFF`.

Nao foi encontrado arquivo LICENSE no repositorio. O codigo nao e incorporado ao Better; apenas os fatos tecnicos observaveis foram usados para criar testes independentes de identificacao.

## glennhenry/Naruto-Online-Browser

O README descreve wrapper Electron 11.5 / Chromium 87 com Flash PPAPI. O proprio autor alerta para riscos de seguranca por usar navegador antigo. O package.json declara ISC, mas o projeto nao e usado como runtime do Better.

## SirSpengler/Optimized-Launcher

A arvore publica contem README, .gitignore e configuracao de funding, sem implementacao para reutilizar.

