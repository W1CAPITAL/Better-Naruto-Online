# Capturas e limites — Better Naruto Online 0.3.4

## Timeline do carregador

O Inspector registra recursos que o Chromium/CEF publica no DevTools Protocol. A timeline classifica SWF/SWC/SWS/SWZ, CFG, XML, JSON estatico, JS/MJS, CSS, imagens, audio, video, fontes, texturas e pacotes.

Cada recurso pode registrar:
- caminho sanitizado e nome do arquivo;
- categoria e tipo de recurso do CDP;
- estado solicitado, resposta, concluido ou falha;
- status HTTP, MIME, bytes transferidos e duracao;
- caminho/hash do arquivo salvo, quando aplicavel.

A exportacao inclui `loader_events.json`. O relatorio inclui ate 250 eventos do carregador.

## SWF Naruto obfuscado

O codigo publico de referencia do emulador Naruto Online descreve um cabecalho falso iniciado por `ZWS`, versao zero e comprimento `FFFFFFFF`. O Inspector reconhece esse marcador sem decodificar o arquivo.

- Se o CDP entregar o corpo HTTP completo, o arquivo bruto e preservado como `.swf.obfuscated`.
- O scanner de cache pode encontrar o marcador dentro de um blob e registrar o arquivo de origem e o offset.
- Sem comprimento confiavel, o scanner nao copia o restante do blob como se fosse o SWF.
- SWF ZWS padrao com comprimento comprimido verificavel pode ser preservado como recurso.

O Inspector nao deobfusca, nao reescreve e nao modifica os arquivos do cliente.

## Inicializacao

A pagina do Inspector e preparada antes do processo oficial ser iniciado. A descoberta DevTools comeca imediatamente depois do inicio do processo. Para capturar a carga do servidor, aguarde a conexao DevTools no Scraper antes de selecionar o servidor.

## Limites tecnicos

- O CDP so mostra requisicoes publicadas pelo Chromium/CEF. O Flash PPAPI pode abrir sockets proprios fora do Network domain.
- A imagem do carregador comprova que o jogo informou o nome e o estado do recurso; nao comprova que o corpo binario foi entregue ao CDP.
- Se um recurso nao aparecer na timeline, pode ter sido solicitado antes da conexao ou por uma pilha de rede nao exposta.
- O monitor TCP registra apenas metadados; nao intercepta nem decodifica payloads de sockets.
- A timeline nao modifica estado de conta, personagem ou servidor.

## Privacidade

Cookies, Authorization, tokens, assinaturas, senhas, valores de query, IP local e caminhos de desafio Cloudflare sao redigidos ou omitidos. O coletor nao copia cookies, bancos de login, historico, preferencias ou arquivos SOL. Revise o ZIP antes de compartilhar.
