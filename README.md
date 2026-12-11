# Better Naruto Online 0.3.5

**Um unico launcher Windows para Naruto Online BR.** A interface Better integra o cliente oficial, o PC Inspector e o PC Mod no mesmo aplicativo. O cliente oficial continua responsavel pelo login, selecao de servidor e comunicacao do jogo.

## Lote 0.3.4 — Flash Loader Monitor

- Prepara o Inspector antes de iniciar o cliente oficial e inicia a descoberta DevTools imediatamente apos o processo abrir.
- Registra uma linha do tempo de SWF, CFG, XML, JSON estatico, JavaScript, CSS, imagens, audio, video, fontes, texturas e pacotes.
- Mostra solicitado, resposta, concluido ou falha, HTTP, tamanho e duracao quando o CDP disponibiliza os eventos.
- Exporta `loader_events.json` junto com `events.json`, relatorio e arquivos.
- Reconhece SWF ZWS padrao no cache e o cabecalho falso Naruto `ZWS 00 FF FF FF FF`.
- Preserva a resposta SWF obfuscada em formato bruto quando o CDP fornece o corpo integral; nao deobfusca nem altera o arquivo.
- Conta cabecalhos obfuscados encontrados em blobs de cache, sem adivinhar o tamanho do arquivo.
- Mantem a sanitizacao de credenciais, os limites locais e a omissao do IP local.

## Arquitetura

- A janela do Naruto Online.exe e incorporada a area Jogo do Better quando o Windows permite reparentar a janela nativa.
- O PC Inspector e incorporado a pagina Scraper.
- O PC Companion e incorporado a pagina PC Mod.
- O executavel original da OASGames nao e regravado nem distribuido. O Better hospeda a janela do processo oficial e integra as ferramentas ao seu proprio shell.

## Scraper / Inspector

Ao clicar em INICIAR JOGO + SCRAPER, o Better prepara a pagina do Inspector antes de iniciar Naruto Online.exe, escolhe uma porta livre entre 9222 e 9232 e inicia a descoberta DevTools assim que o processo e criado.

**Para registrar o carregamento do servidor:** abra o Scraper e aguarde a mensagem de conexao DevTools antes de selecionar o servidor. A captura nao consegue recuperar requisicoes que aconteceram antes da conexao.

| Camada | Dados capturados |
| --- | --- |
| HTTP/HTTPS | host, path sanitizado, metodo, status, MIME, protocolo, IP remoto e tamanhos |
| Timeline do carregador | recurso, categoria, estado, status HTTP, bytes e duracao |
| SWF | FWS/CWS/ZWS padrao e resposta Naruto obfuscada quando o corpo completo esta disponivel |
| Cache CEF/Flash | SWFs com tamanho verificavel; candidatos obfuscados contabilizados sem extração ambigua |
| APIs | respostas JSON/JSONP e corpos POST sanitizados quando o CDP os disponibiliza |
| WebSocket texto/JSON | frames sanitizados |
| WebSocket binario | opcode, tamanho, hash e prefixo curto; payload completo nao e exportado |
| TCP do processo | processo, porta local, IP/porta remotos e estado; sem payload TCP |

### Limites da captura Flash

A timeline so registra requisicoes que o Chromium/CEF publica no protocolo DevTools. O Flash PPAPI pode usar uma pilha de rede propria que nao aparece no CDP. Se um SWF for mostrado pelo carregador, mas nao aparecer na timeline, isso indica que o evento nao foi exposto ao Inspector — nao que o recurso nao exista.

O cabecalho Naruto obfuscado e identificado sem decodificacao. Se o CDP entregar a resposta inteira, o arquivo bruto e salvo com extensao `.swf.obfuscated`. Se o candidato aparecer apenas dentro de um blob de cache sem tamanho confiavel, o Inspector registra o offset, mas nao inventa um limite e nao exporta bytes possivelmente misturados.

### Privacidade e exportacao

As capturas ficam em %LOCALAPPDATA%\W1Capital\BetterNarutoOnline\captures. O ZIP inclui `manifest.json` e `loader_events.json`. Cookies, Authorization, tokens, assinaturas, senhas, caminhos de desafio Cloudflare e IP local sao redigidos ou omitidos. O coletor nao copia cookies, bancos de login, arquivos SOL ou binarios desconhecidos.

## PC Mod

O PC Mod oferece gravacao/reproducao de macros locais com slots para Teleporte, Auto Quest, Auto Combo e atividades do jogo. Nesta versao, os slots executam sequencias visuais configuradas pelo usuario; ainda nao existe reconhecimento semantico de quests ou alteracao do estado autoritativo do servidor.

## Instalacao e build

Requisitos: Windows 10/11, Python 3.10+.

```powershell
py -3 -m pip install -r requirements.txt
py -3 scripts/generate_assets.py
py -3 launcher.py
```

O GitHub Actions compila BetterNarutoOnline.exe, instalador BetterNarutoOnline-Setup-0.3.4.exe e pacote portatil.

## Testes

```powershell
py -3 -m unittest discover -s tests -v
$env:PYTHONPATH = "inspector"
py -3 -m unittest discover -s inspector/tests -v
$env:PYTHONPATH = "companion"
py -3 -m unittest discover -s companion/tests -v
```

## Referencias e terceiros

- Shinobi Launcher: referencia MIT para monitoramento de recursos e falhas de carregamento via Electron `webRequest`. O Better usa o conceito, mas nao coleta cookies/JWTs e continua no cliente externo CefSharp.
- Naruto Online Server: referencia tecnica para o formato de `resource.cfg` e cabecalhos SWF obfuscados. Nao foi encontrado arquivo LICENSE; o codigo nao e copiado.
- Naruto Online Browser: prova historica de compatibilidade Electron 11.5 / Chromium 87 / Flash PPAPI; runtime antigo, nao recomendado para substituir o cliente atual.
- Optimized Launcher: contem apenas README e configuracao Git, sem codigo-fonte reutilizavel.

O projeto nao inclui Naruto Online.exe, CEF/CefSharp ou Flash PPAPI. O usuario seleciona uma instalacao existente. Consulte `THIRD_PARTY_NOTICES.md`.

## Downloads Windows

- **EXE principal (foco atual):** [release/BetterNarutoOnline.exe](release/BetterNarutoOnline.exe)
- **Instalador Windows:** [release/BetterNarutoOnline-Setup-0.3.5.exe](release/BetterNarutoOnline-Setup-0.3.4.exe)
- **Versao portatil (secundaria, congelada):** [release/BetterNarutoOnline-Portable.zip](release/BetterNarutoOnline-Portable.zip)
