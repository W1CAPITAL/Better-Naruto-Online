# Better Naruto Online

**Launcher Windows + PC Inspector + PC Mod para Naruto Online BR.**

> **Estado publicado:** `main` continua na linha **0.3.5**. O checkpoint de codigo **0.4.0** foi recuperado e testado localmente, mas ainda nao foi mesclado/publicado na `main` e ainda nao possui EXE Windows.

## Estado atual

| Item | Estado verificado |
|---|---|
| `main` | 0.3.5 |
| EXE e instalador publicados | 0.3.5 |
| Checkpoint de codigo 0.4.0 | Recuperado localmente |
| Testes locais do checkpoint 0.4.0 | 117 aprovados |
| Build Windows 0.4.0 | Pendente |
| Captura PC apos entrar no mapa | Pendente |

O checkpoint 0.4.0 foi extraido e testado em Python 3.13.5: 21 testes do launcher, 84 do Inspector e 12 do Companion. Isso comprova os testes unitarios locais, nao uma build Windows nem a captura completa de gameplay. Consulte [Estado do projeto](docs/STATUS_DO_PROJETO.md) e [Lote 0.4.0](docs/LOTE_0.4.0.md).

## O que o Better Naruto Online faz

- **Launcher:** inicia o cliente Windows original.
- **PC Inspector:** captura e analisa metadados de rede/recursos quando o CEF/CDP disponibiliza esses dados.
- **PC Mod:** grava e reproduz macros visuais de teclado/mouse; nao deve ser descrito como cheat autonomo sem validacao.
- **REA:** guia de integracao opcional para inspeção complementar do CEF/JavaScript no Codex CLI.

## PC Scraper 0.4.0 — recursos do checkpoint

O codigo recuperado acrescenta CDP multi-target, inventario de UI/acessibilidade, nomes de listeners, registro passivo de acoes, inventario de funcoes JavaScript, analise SWF/ABC, reconhecimento de cabecalho Naruto, parser LZMA/AMF3 de `resource.cfg`, mirror local e analise offline. O inventario de UI limita cada snapshot a 300 controles e consulta listeners em ate 200 controles.

A captura PC existente ainda e apenas da tela de login. Nao ha validacao completa apos entrar no mapa; veja [Relatorio da captura PC](research/pc-capture/README.md).

## Catalogo mobile: 57.806 recursos e 8,34 GB declarados

A captura mobile / Storm 1.3.20 fornecida continha 667 recursos efetivos, cerca de 50,35 MB. O `resource.cfg` lista 57.806 entradas e 8.344.500.149 bytes declarados (8,34 GB decimais / 7,77 GiB). **O catalogo nao significa que os 8,34 GB foram baixados.**

Na `main` verificada em 11/12/2026, `Resources/` contem 26 arquivos, totalizando 11.147.984 bytes. O catalogo completo comprimido e o visualizador offline estao no checkpoint local 0.4.0, ainda nao versionados integralmente na `main`. Veja [Armazenamento e catalogo](docs/GITHUB_STORAGE.md) e [resumo do resource.cfg](research/mobile-air/resource-cfg-summary.json).

## Economia, lojas e progressao

A analise estatica mobile encontrou referencias a cupons, lingotes, lojas, recargas/recompensas, configuracoes Moon/Sun e vestes. Ryo e a semantica exata de Moon/Sun nao foram confirmados nesta amostra. Os nomes sao evidencias do cliente, nao prova de saldo ou logica autoritativa do servidor. Consulte [Economia, lojas e progressao](docs/ECONOMIA_E_PROGRESSAO.md).

## Pesquisa e documentacao

- [Estado do projeto](docs/STATUS_DO_PROJETO.md)
- [Lote 0.4.0 — PC Scraper](docs/LOTE_0.4.0.md)
- [Armazenamento, catalogo e mirror](docs/GITHUB_STORAGE.md)
- [Economia, lojas e progressao](docs/ECONOMIA_E_PROGRESSAO.md)
- [Captura mobile AIR](research/mobile-air/README.md)
- [Captura PC](research/pc-capture/README.md)
- [Integracao REA](docs/REA_INTEGRATION.md)
- [Skill REA para Codex](.agents/skills/naruto-online-rea/SKILL.md)
- [Script de inspecao REA](tools/rea/inspect-pc.ps1)

## Instalar e executar a linha publicada

Requisitos: Windows 10/11 e Python 3.10+.

```powershell
py -3 -m pip install -r requirements.txt
py -3 scripts/generate_assets.py
py -3 launcher.py
```

## Testes

```powershell
py -3 -m unittest discover -s tests -v
$env:PYTHONPATH = "inspector"
py -3 -m unittest discover -s inspector/tests -v
$env:PYTHONPATH = "companion"
py -3 -m unittest discover -s companion/tests -v
```

## Downloads Windows — versao publicada 0.3.5

- [EXE principal](release/BetterNarutoOnline.exe)
- [Instalador](release/BetterNarutoOnline-Setup-0.3.5.exe)
- [Workflow e artefatos](https://github.com/W1CAPITAL/Better-Naruto-Online/actions)

Nao use links 0.4.0 como downloads: o build Windows 0.4.0 ainda nao foi produzido.

## Privacidade, licencas e distribuicao

Capturas e indices devem omitir cookies, Authorization, tokens, senhas, valores de formularios e dados de sessao. Os binarios proprietarios do jogo nao sao publicados em massa; o repositorio preserva codigo, metadados, hashes e documentacao conforme os direitos aplicaveis. Consulte [GITHUB_STORAGE.md](docs/GITHUB_STORAGE.md) e `THIRD_PARTY_NOTICES.md`.

As etapas permanecem separadas: Etapa 2 e Etapa 3 nao sao iniciadas sem autorizacao explicita do usuario.
