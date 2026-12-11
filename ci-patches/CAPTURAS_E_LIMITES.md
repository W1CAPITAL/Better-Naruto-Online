# Capturas e limites — Better Naruto Online 0.3.3

## O que o Inspector observa

O Inspector usa o protocolo DevTools local do Chromium/CEF. Ele registra metadados HTTP/HTTPS e tenta recuperar corpos que o próprio CDP disponibiliza.

- Recursos estaticos: SWF/SWC/SWS/SWZ, JS/MJS/CSS, JSON/XML, imagens, fontes, audio, video, atlas e texturas comuns.
- MIME fallback: identifica recursos Flash e outros tipos conhecidos mesmo quando a URL nao tem extensao.
- APIs: trata caminhos /api/, /api.php e tipos XHR/fetch como candidatos a corpo; reconhece JSONP simples, como callback({...}).
- POST: quando o evento informa hasPostData mas nao inclui postData, tenta Network.getRequestPostData para corpos JSON/form.
- Credenciais: redacao recursiva em JSON/form e redacao de tokens embutidos em JavaScript/CSS.
- Exportacao: o ZIP inclui manifest.json com tamanho e SHA-256 dos arquivos e referencias que nao puderam ser encontradas.

## Cache local CEF/Flash

O coletor procura apenas diretorios associados ao Naruto Online/CefSharp: flags --user-data-dir, --disk-cache-dir e --cache-path, diretorios Cache proximos ao executavel e caminhos conhecidos da instalacao.

Ele extrai somente SWFs reconheciveis FWS/CWS encontrados dentro desses caches. Nao copia arquivos inteiros de cache, cookies, bancos de login, historico, preferencias, Shared Objects .sol ou binarios desconhecidos. O relatorio registra nomes de modulos CEF/Flash, flags, nomes de raizes, quantidade de arquivos examinados e hashes dos SWFs.

Limites locais: 128 MiB por arquivo de cache examinado, 512 MiB lidos por varredura, 20.000 arquivos por varredura, 64 MiB por recurso HTTP e 512 MiB de recursos no total. O coletor ignora arquivos e diretorios de credenciais conhecidos.

## Privacidade

- O IP da interface local nao e exportado.
- Caminhos do desafio Cloudflare sao substituidos por /cdn-cgi/challenge-platform/:redacted.
- Cookies, Authorization, tokens, assinaturas, senhas e identificadores sensiveis sao redigidos.
- Frames WebSocket binarios sao descritos por tamanho/hash/prefixo curto; o payload completo nao e exportado.
- Capturas permanecem locais ate o usuario exportar o ZIP. Revise o manifesto e o conteudo antes de compartilhar.

## Limites tecnicos

- O Flash PPAPI pode abrir sockets proprios fora do dominio Network do DevTools. O monitor TCP registra somente processo, porta local, IP/porta remotos e estado; nao intercepta nem decodifica payloads TCP.
- O coletor recupera SWFs apenas quando estao em cache local acessivel ou quando o CDP expoe a resposta HTTP. Se o runtime mantiver recursos apenas em memoria, usar cache proprietario ou transportar dados por sockets privados, o Inspector nao consegue reconstruir esses dados automaticamente.
- Nenhuma captura de pacote binario privado, descriptografia, leitura de memoria do jogo ou alteracao de estado do servidor e realizada.
- O endpoint DevTools depende de o bootstrap CefSharp publicar um listener local. O launcher original e fechado e nao e recompilado.

