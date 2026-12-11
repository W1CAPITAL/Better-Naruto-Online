# Lote 0.3.3 — captura ampliada de recursos HTTP e cache Flash

## Problema observado

A captura 0.3.2 registrou CSS/JavaScript como metadados, mas só salvou uma pequena parte dos recursos de imagem. Corpos JSON/form e WebSockets ficaram zerados. O relatório também mostrou sockets TCP do processo CefSharp em portas não HTTP, o que sugere que parte do runtime Flash pode usar uma pilha de rede fora do Network domain do DevTools.

## Implementação

- Amplia os tipos estáticos capturados para SWF/SWC/SWS/SWZ, JS/MJS/CSS, imagens, áudio, vídeo, fontes, atlas e texturas comuns.
- Reconhece recursos por MIME quando a URL não tem extensão.
- Identifica endpoints `/api/` e `/api.php` como candidatos a corpo JSON, incluindo respostas JSONP simples.
- Recupera corpos de requisição com `Network.getRequestPostData` quando `hasPostData` está presente, mas o evento não inclui o corpo.
- Aumenta os limites locais para 64 MiB por recurso HTTP e 512 MiB de recursos no total.
- Adiciona scanner passivo de cache CEF/Flash para extrair SWFs FWS/CWS/ZWS reconhecíveis.
- Registra módulos CEF/Flash e flags de cache sem exportar caminhos completos de usuário.
- Mantém sockets TCP como metadados; não intercepta nem decodifica payloads de sockets privados.

## PC Mod — estado real

O PC Mod atual continua sendo um gravador/reprodutor de macros visuais de teclado e mouse. O motor executa sequências gravadas e tem tecla de interrupção; os slots não são cheats nativos nem reconhecem semanticamente quests, mapas ou combos.

Teleporte, velocidade de jogo x2/x3/x5/x10/0x, edição de nível e desbloqueio de sistemas não podem ser tratados como simples funções locais. Posição, nível, recompensas e requisitos são validados pelo servidor; alterar memória local pode apenas mudar a apresentação do cliente, causar dessincronização ou desconexão. O launcher não promete nem implementa alteração de estado autoritativo do servidor.

## Testes

- Inspector: testes de descoberta, sanitização, corpos CDP, JSONP, recursos estáticos, SWF e cache local.
- PC Mod: testes do modelo de macro e do motor de reprodução.
- Launcher: testes de integração estrutural e inicialização.
