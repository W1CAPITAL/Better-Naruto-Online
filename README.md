# Better Naruto Online 0.3.1

Launcher Windows integrado para Naruto Online BR.

## Publicado neste repositorio

- [Diagnostico local DevTools](tools/devtools_diagnostic.py)
- [Tratamento do timeout DevTools](docs/DEVTOOLS_TIMEOUT.md)
- [Arquitetura de integracao do launcher](docs/LAUNCHER_INTEGRATION.md)

O script de diagnostico verifica listeners TCP em loopback e consulta as rotas CEF `/json/list`, `/json/version` e `/json`. Ele nao inicia o jogo nem captura dados.

## Estado do aplicativo 0.3.1

O pacote-fonte completo foi atualizado e validado localmente. Ele implementa uma unica janela principal Better Naruto Online, com a janela oficial hospedada na pagina Jogo, PC Mod e Inspector como paginas internas. A versao 0.3.1 tambem procura portas DevTools adjacentes (9222-9232), faz preflight TCP e diferencia porta fechada de TCP aberta sem resposta HTTP.

**Importante:** o codigo-fonte completo do launcher ainda nao foi anexado ao GitHub. O repositorio contem o diagnostico e a documentacao publicados acima; nao vou indicar que o build Windows esta publicado quando nao esta.

## Testes locais do pacote-fonte 0.3.1

- Launcher/core: 18 testes aprovados.
- PC Inspector: 24 testes aprovados.
- PC Mod: 12 testes aprovados.
- Total: **54 testes aprovados**.

Os testes automatizados nao substituem a validacao da janela incorporada e do endpoint DevTools no Windows com o cliente real. Ainda nao ha executavel Windows 0.3.1 validado para distribuicao.

## Limites de integracao

O cliente fornecido usa .NET Framework 4.5.2, CefSharp 75.1.14 / Chromium 75 e Flash PPAPI. O launcher Better hospeda a janela nativa oficial e integra suas ferramentas, mas nao regrava o executavel original fechado. Se o bootstrap CefSharp ignorar `--remote-debugging-port`, a captura CDP nao pode ser declarada ativa.

## Build local

```powershell
py -3 -m pip install -r requirements.txt
py -3 scripts/generate_assets.py
py -3 build_windows.bat
```
