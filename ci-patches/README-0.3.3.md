# Better Naruto Online 0.3.3

**Um unico launcher Windows para Naruto Online BR.** A interface Better integra o cliente oficial, o PC Inspector e o PC Mod no mesmo aplicativo. O cliente oficial continua responsavel pelo login, selecao de servidor e comunicacao do jogo.

## Lote 0.3.3

- Amplia a captura HTTP/HTTPS para SWF/SWC/SWS/SWZ, JS/MJS/CSS, imagens, fontes, audio, video, atlas e texturas comuns.
- Reconhece recursos por MIME mesmo quando a URL nao tem extensao.
- Identifica endpoints /api/ e /api.php como candidatos a corpos API e reconhece JSONP simples.
- Recupera corpos de requisicao via Network.getRequestPostData quando o evento CDP nao inclui postData.
- Procura SWFs FWS/CWS/ZWS reconheciveis em caches CEF/Flash associados ao jogo.
- Registra modulos Flash/CEF e flags de cache sem expor caminhos completos do usuario.
- Mantem os limites de captura e a sanitizacao de credenciais.

## Arquitetura

- A janela do Naruto Online.exe e incorporada a area Jogo do Better quando o Windows permite reparentar a janela nativa.
- O PC Inspector e incorporado a pagina Scraper, sem abrir uma segunda janela.
- O PC Companion e incorporado a pagina PC Mod, sem executavel auxiliar.
- O executavel original da OASGames nao e regravado nem distribuido; o Better hospeda a janela do processo oficial e integra as ferramentas ao seu proprio shell.

## Scraper / Inspector

Ao clicar em INICIAR CLIENTE + SCRAPER, o Better escolhe uma porta livre entre 9222 e 9232, inicia Naruto Online.exe com --remote-debugging-port e bind local em 127.0.0.1, incorpora a janela oficial e inicia a descoberta DevTools em segundo plano.

| Camada | Dados capturados |
| --- | --- |
| HTTP/HTTPS | host, path sanitizado, metodo, status, MIME, protocolo, IP remoto e tamanhos |
| Requisicoes JSON/form | campos operacionais nao sensiveis; credenciais e identificadores sao redigidos |
| Respostas JSON/JSONP | valores nao sensiveis quando o corpo esta disponivel no CDP |
| Recursos estaticos | SWF/SWC/SWS/SWZ, JS/CSS, JSON/XML, imagens, fontes, audio/video e texturas |
| Cache CEF/Flash | extracao de SWFs FWS/CWS/ZWS reconheciveis em diretorios associados |
| WebSocket texto/JSON | frames sanitizados |
| WebSocket binario | opcode, tamanho, hash, entropia e prefixo hexadecimal; payload completo nao e exportado |
| TCP do processo | IP/porta remotos e estado; nao decodifica o conteudo do socket |

### Limites da captura Flash

O scanner de cache copia somente SWFs reconheciveis encontrados em caches associados ao cliente. Se o Flash mantiver recursos apenas em memoria, usar cache proprietario ou transferir conteudo por sockets privados, o Inspector nao consegue reconstruir esses payloads. O monitor TCP continua registrando apenas metadados; nao intercepta pacotes nem descriptografa o protocolo do jogo.

### Diagnostico do timeout DevTools

O Inspector testa primeiro se existe um listener TCP local, procura portas adjacentes e consulta tres rotas CEF com timeout limitado. Se uma porta TCP estiver aberta mas nao publicar HTTP DevTools, a condicao e informada separadamente. O cliente fornecido usa CefSharp 75.1.14 / Chromium 75; o bootstrap CefSharp original e fechado.

## PC Mod

O PC Mod fica dentro do launcher e oferece gravacao/reproducao de macros locais com slots para Teleporte, Auto Quest, Auto Combo, Raposa, eventos, Refino, Myoboku, Polimento, Magatama, Pedras, Humor, Despertar, Artefatos, Pergaminhos e Ajuda Ninja. Nesta versao, os slots reproduzem sequencias visuais configuradas pelo usuario; ainda nao existe reconhecimento semantico de tela nem conclusao inteligente de quest.

Multiplicador 100x, desbloqueio antecipado de sistemas e alteracao de moedas/recompensas sao regras de servidor; o cliente local nao consegue aplica-las por si so. O PC Mod nao deve ser confundido com um editor de memoria ou cheat engine.

## Instalacao e build

Requisitos de desenvolvimento: Windows 10/11, Python 3.10+.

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

## Capturas e privacidade

As capturas ficam em %LOCALAPPDATA%\W1Capital\BetterNarutoOnline\captures e so saem do computador quando o usuario exporta o ZIP. Cookies, Authorization, tokens, assinaturas, senhas e identificadores de conta sao redigidos. O coletor de cache extrai somente SWFs reconheciveis; nao copia cookies, bancos de login, arquivos SOL ou binarios desconhecidos. Revise o ZIP antes de compartilha-lo.

## Compatibilidade e terceiros

O ZIP oficial fornecido identifica .NET Framework 4.5.2, CEF 75.1.14 / Chromium 75.0.3770.100, CefSharp, libcef.dll e Flash PPAPI. Os launchers Now Fakes/Blue foram usados como referencias estaticas; seus binarios, perfis, trainers, cookies e dados de conta nao sao redistribuidos.

O projeto nao inclui Naruto Online.exe, CEF/CefSharp ou Flash PPAPI. O usuario seleciona uma instalacao existente. Consulte docs/ e THIRD_PARTY_NOTICES.md.
