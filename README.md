# Better Naruto Online

**Launcher Windows integrado para Naruto Online BR.**

## Build Windows 0.3.2

O codigo-fonte completo esta em `source-parts/part-01.b64` ate `part-10b.b64` (12 partes). O workflow do GitHub Actions reune os fragmentos, valida e descompacta o ZIP, executa os testes e compila o launcher e instalador para Windows.

- [Executar/acompanhar Build Windows](../../actions/workflows/build-windows.yml)
- [Diagnostico local DevTools](tools/devtools_diagnostic.py)
- [Documentacao do timeout DevTools](docs/DEVTOOLS_TIMEOUT.md)
- [Arquitetura de integracao do launcher](docs/LAUNCHER_INTEGRATION.md)

Quando a execucao concluir com sucesso, baixe o artefato **Better-Naruto-Online-Windows-0.3.2** na aba Actions. Ele inclui o instalador, o executavel portatil e o ZIP com o codigo-fonte completo.

## O que esta no 0.3.2

- Um unico executavel principal Better Naruto Online.
- Cliente oficial hospedado na pagina Jogo do launcher.
- PC Inspector e PC Mod incorporados como paginas internas.
- Descoberta DevTools em loopback, com portas 9222-9232.
- Preflight TCP e diagnostico distinto para porta fechada e TCP aberta sem resposta HTTP.
- Captura CDP de metadados HTTP, JSON/form sanitizados, respostas JSON sanitizadas, recursos estaticos opt-in, frames WebSocket texto/JSON sanitizados e metadados TCP.
- PC Mod com gravacao/reproducao de macros locais.

## Limites reais

O launcher original da OASGames e fechado e nao foi recompilado nem regravado. O Better substitui a camada visual externa e hospeda a janela nativa do cliente oficial; login e selecao de servidor permanecem no cliente oficial.

O PC Mod 0.3.2 oferece macros visuais locais. Auto Quest, Auto Combo e farm ainda precisam de reconhecimento contextual do jogo; multiplicadores, desbloqueios e alteracoes de moedas dependem de regras de servidor e nao sao implementados pelo launcher local.

A captura DevTools depende de o bootstrap CefSharp publicar um endpoint local. O pacote fornecido identifica CefSharp 75.1.14 / Chromium 75, mas nao inclui o codigo-fonte proprietario do bootstrap C#.

O executavel original, CEF/CefSharp, Flash PPAPI, perfis, cookies e dados de conta nao sao redistribuidos. Revise `THIRD_PARTY_NOTICES.md` antes de distribuir.

## Downloads Windows

- **EXE principal (foco atual):** [release/BetterNarutoOnline.exe](release/BetterNarutoOnline.exe)
- **Versao portatil (secundaria, mantida sem desenvolvimento ativo):** [release/BetterNarutoOnline-Portable.zip](release/BetterNarutoOnline-Portable.zip)

