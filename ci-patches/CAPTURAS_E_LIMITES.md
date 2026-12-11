# Capturas e limites — Better Naruto Online 0.3.3

## Captura HTTP/HTTPS via DevTools

O Inspector observa os eventos de rede publicados pelo Chromium/CEF local e, quando o DevTools disponibiliza o corpo, tenta recuperar a resposta com `Network.getResponseBody`.

- Recursos estáticos reconhecidos por extensão ou MIME: SWF/SWC/SWS/SWZ, JavaScript, CSS, JSON, XML, imagens, fontes, áudio, vídeo e formatos comuns de textura/atlas.
- Respostas de endpoints `/api/`, `/api.php`, `/imsdk/`, login, conta e usuário são tratadas como candidatas a corpo API. JSONP simples também é reconhecido.
- Se o CDP informa `hasPostData` mas omite `postData` no evento, o Inspector tenta `Network.getRequestPostData`.
- Credenciais embutidas em JSON, formulários, JavaScript e CSS passam por redaction antes da gravação.
- Limites locais: 64 MiB por recurso HTTP, 512 MiB de recursos HTTP no total e 32 MiB de corpos JSON/form.

## Cache local CEF/Flash

O Inspector também procura diretórios associados aos processos Naruto Online/CefSharp por flags `--user-data-dir` e `--disk-cache-dir`, diretórios de cache ao lado do executável e diretórios Flash conhecidos quando o módulo PPAPI está mapeado.

O coletor examina os arquivos de cache e extrai somente SWFs reconhecíveis (FWS/CWS/ZWS). Não copia arquivos de cookies, bancos de login, histórico, preferências, Shared Objects `.sol` ou binários desconhecidos. O relatório lista nomes de módulos CEF/Flash, flags de cache detectadas, diretórios associados, arquivos examinados e SWFs extraídos.

Limites locais do coletor: 128 MiB por arquivo de cache examinado, 512 MiB lidos por varredura, 20.000 arquivos por varredura e 512 MiB de SWFs salvos. Os nomes dos diretórios são registrados sem caminhos completos de usuário.

## Limites que permanecem

- O Flash PPAPI pode abrir sockets próprios fora do domínio Network do DevTools. O monitor TCP continua registrando apenas processo, IP, porta e estado; não captura payloads TCP nem decodifica o protocolo privado do jogo.
- Um SWF só será recuperado se estiver presente em uma pasta de cache acessível ou se o próprio CEF o expuser como resposta de rede. Se o cliente mantiver o recurso apenas em memória, usar cache proprietário, criptografar o conteúdo ou transferir dados por socket binário próprio, este coletor não consegue reconstruir automaticamente esses dados.
- Frames binários WebSocket continuam descritos por tamanho, hash, entropia e prefixo curto; o payload completo não é exportado.
- O endpoint DevTools precisa ser publicado pelo bootstrap CefSharp. A flag `--remote-debugging-port` pode ser ignorada pelo launcher original fechado.

As capturas permanecem locais até o usuário exportar o ZIP. Revise o conteúdo antes de compartilhá-lo.
