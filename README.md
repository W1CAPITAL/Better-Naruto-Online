# Better Naruto Online 0.3.3

**Um unico launcher Windows para Naruto Online BR.** A interface Better integra o cliente oficial, o PC Inspector e o PC Mod no mesmo aplicativo. O cliente oficial continua responsavel pelo login, selecao de servidor e comunicacao do jogo.

## Lote 0.3.3

- Captura ampliada de SWF/SWC/SWS/SWZ, JavaScript, CSS, JSON/XML, imagens, fontes, audio, video e texturas.
- Reconhecimento de recursos por MIME quando a URL nao tem extensao.
- Deteccao de endpoints /api/ e /api.php, incluindo JSONP simples.
- Recuperacao de corpos POST JSON/form via Network.getRequestPostData.
- Scanner passivo de cache CEF/Flash para SWFs FWS/CWS reconheciveis.
- Diagnostico de modulos e flags CEF/Flash sem exportar caminhos completos.
- Exportacao ZIP com manifest.json, tamanho, SHA-256 e verificacao dos arquivos.
- Redacao de tokens em JavaScript/CSS, mascara de caminhos Cloudflare e omissao do IP local.

## Arquitetura

- A janela do Naruto Online.exe e incorporada a area Jogo do Better quando o Windows permite reparentar a janela nativa.
- O PC Inspector e incorporado a pagina Scraper.
- O PC Companion e incorporado a pagina PC Mod.
- O executavel original da OASGames nao e regravado nem distribuido. O Better hospeda a janela do processo oficial e integra as ferramentas ao seu proprio shell.

## Scraper / Inspector

Ao clicar em INICIAR CLIENTE + SCRAPER, o Better escolhe uma porta livre entre 9222 e 9232, inicia Naruto Online.exe com --remote-debugging-port e bind local em 127.0.0.1, incorpora a janela oficial e inicia a descoberta DevTools.

| Camada | Dados capturados |
| --- | --- |
| HTTP/HTTPS | host, path sanitizado, metodo, status, MIME, protocolo, IP remoto e tamanhos |
| Requisicoes JSON/form | campos operacionais nao sensiveis; credenciais sao redigidas |
| Respostas JSON/JSONP | dados sanitizados quando o CDP disponibiliza o corpo |
| Recursos estaticos | SWF/SWC/SWS/SWZ, JS/CSS, JSON/XML, imagens, fontes, audio/video e texturas |
| Cache CEF/Flash | SWFs FWS/CWS reconheciveis em diretorios de cache associados |
| WebSocket texto/JSON | frames sanitizados |
| WebSocket binario | opcode, tamanho, hash e prefixo curto; payload completo nao e exportado |
| TCP do processo | processo, porta local, IP/porta remotos e estado; sem payload TCP |

### Limites da captura Flash

O coletor copia somente SWFs reconheciveis encontrados em caches associados ao cliente. Se o Flash mantiver recursos apenas em memoria, usar cache proprietario ou transferir conteudo por sockets privados, o Inspector nao consegue reconstruir esses payloads. O monitor TCP nao intercepta nem descriptografa o protocolo do jogo.

### Privacidade e exportacao

As capturas ficam em %LOCALAPPDATA%\W1Capital\BetterNarutoOnline\captures. O ZIP inclui manifest.json com tamanho e SHA-256. Cookies, Authorization, tokens, assinaturas, senhas, caminhos de desafio Cloudflare e IP local sao redigidos ou omitidos. O coletor nao copia cookies, bancos de login, arquivos SOL ou binarios desconhecidos.

## PC Mod

O PC Mod oferece gravacao/reproducao de macros locais com slots para Teleporte, Auto Quest, Auto Combo, Raposa e atividades do jogo. Nesta versao, os slots executam sequencias visuais configuradas pelo usuario; ainda nao existe reconhecimento semantico de quests ou alteracao do estado autoritativo do servidor.

## Instalacao e build

Requisitos: Windows 10/11, Python 3.10+.

```powershell
py -3 -m pip install -r requirements.txt
py -3 scripts/generate_assets.py
py -3 launcher.py
```

O GitHub Actions compila BetterNarutoOnline.exe, instalador BetterNarutoOnline-Setup-0.3.3.exe e pacote portatil.

## Testes

```powershell
py -3 -m unittest discover -s tests -v
$env:PYTHONPATH = "inspector"
py -3 -m unittest discover -s inspector/tests -v
$env:PYTHONPATH = "companion"
py -3 -m unittest discover -s companion/tests -v
```

## Compatibilidade e terceiros

O cliente fornecido identifica .NET Framework 4.5.2, CEF 75.1.14 / Chromium 75.0.3770.100, CefSharp e Flash PPAPI. O projeto nao inclui Naruto Online.exe, CEF/CefSharp ou Flash PPAPI. O usuario seleciona uma instalacao existente. Consulte THIRD_PARTY_NOTICES.md.

## Downloads Windows

- **EXE principal (foco atual):** [release/BetterNarutoOnline.exe](release/BetterNarutoOnline.exe)
- **Instalador Windows:** [release/BetterNarutoOnline-Setup-0.3.3.exe](release/BetterNarutoOnline-Setup-0.3.3.exe)
- **Versao portatil (secundaria, congelada):** [release/BetterNarutoOnline-Portable.zip](release/BetterNarutoOnline-Portable.zip)
