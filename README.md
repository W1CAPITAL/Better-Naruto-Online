# Better Naruto Online 0.3.5

**Um unico launcher Windows para Naruto Online BR.** A interface Better integra o cliente oficial, o PC Inspector e o PC Mod no mesmo aplicativo. O cliente oficial continua responsavel pelo login, selecao de servidor e comunicacao do jogo.

## Lote 0.3.5 — estabilidade e modo de compatibilidade

- O jogo inicia por padrao sem flags DevTools, sem conexao automatica do Inspector e sem captura de rede.
- O Scraper passa a ser opcional, por uma caixa de selecao **Scraper experimental** antes de iniciar o cliente.
- O modo normal preserva a linha de comando original do Naruto Online.exe.
- O monitor TCP fica desativado por padrao e so e iniciado quando o usuario o habilita no Inspector.
- Os limites de buffer CDP foram reduzidos para diminuir pressao de memoria durante captura.
- A varredura de cache CEF/Flash e executada em segundo plano, sem bloquear a inicializacao/conexao do Inspector.
- A varredura local foi limitada a 128 MiB por ciclo, 5.000 arquivos por ciclo e 256 MiB de SWFs armazenados.
- A versao portatil anterior permanece congelada; o foco de desenvolvimento e o EXE principal.




## PC Capture — primeira análise estática

A captura PC disponível é da tela de login, não de gameplay. Foram catalogados 23 assets estáticos, 1 corpo JSON de API e 5 arquivos de metadados; 110 símbolos `GSY.*` foram identificados nos bundles JavaScript.

- [Relatório da captura PC](research/pc-capture/README.md)
- [Resumo, endpoints, símbolos e SHA-256](research/pc-capture/summary.json)

Os nomes de métodos e palavras-chave são evidência estática; não comprovam execução nem a existência de sistemas de gameplay. A próxima captura deve ocorrer depois de entrar no mapa.

## Integração REA — investigação assistida do cliente PC

- [Guia REA para Windows/CEF, JavaScript, navegação e limites Flash](docs/REA_INTEGRATION.md)
- [Skill Codex para a investigação Naruto Online](.agents/skills/naruto-online-rea/SKILL.md)
- [Script local de inspeção passiva](tools/rea/inspect-pc.ps1)

O REA é instalado no Codex CLI como plugin local. A documentação explica os comandos e a necessidade de iniciar o cliente com o endpoint CDP de loopback. O REA não substitui o scanner SWF/ABC do Better Naruto Online.

## Captura mobile AIR e FSR

A captura privada associada ao APK Naruto Online Mobile / Storm 1.3.20 foi inventariada: 669 entradas no ZIP, sendo 667 recursos completos e 2 arquivos de documentacao/manifesto. Este repositorio publica apenas o resumo tecnico e os resultados de validacao, nao os binarios proprietarios do jogo.

- [Inventario e analise AIR / Stage3D / FSR](research/mobile-air/README.md)
- [Resumo estruturado da captura](research/mobile-air/summary.json)
- [Validacao FSR](research/mobile-air/fsr-validation.json)

FSR 1 e upscaling espacial, nao geracao de quadros. A validacao embarcada foi feita com llvmpipe, nao em aparelho Android, e nao garante FPS dobrado.

## Importante: separar jogo de captura

O aviso de dessincronizacao do jogo nao prova que o DevTools causou o problema. A versao 0.3.5 permite comparar os dois modos sem alterar o cliente oficial:

1. Inicie sem marcar **Scraper experimental**. Esse e o modo recomendado para jogar.
2. Se o erro desaparecer, teste o Scraper em uma sessao separada, com uma conta de teste.
3. Se o erro continuar no modo normal, investigue conectividade, versao do cliente, servidor e cache oficial; o Inspector nao deve ser responsabilizado sem evidencia.

## Scraper / Inspector

Quando **Scraper experimental** esta marcado, o Better escolhe uma porta livre entre 9222 e 9232, passa as flags DevTools de loopback ao processo e inicia a descoberta automatica. A captura continua limitada ao que o Chromium/CEF disponibiliza. Recursos Flash carregados por uma pilha de rede separada podem nao aparecer.

- Timeline de SWF, CFG, XML, JSON estatico, JS, CSS, imagens, audio, video, fontes, texturas e pacotes.
- Corpos JSON/JSONP e POST sanitizados quando disponiveis no CDP.
- SWFs FWS/CWS/ZWS e cabecalhos Naruto obfuscados identificados conforme os limites documentados.
- Cache CEF/Flash examinado em segundo plano.
- Monitor TCP desativado por padrao; pode ser ligado manualmente no Inspector.

## PC Mod — estado real

O PC Mod continua sendo um motor de gravacao/reproducao de macros visuais de teclado e mouse. Os slots Teleporte, Auto Quest, Auto Combo, Raposa, eventos, refino, Myoboku e demais sistemas ainda nao sao cheats autonomos nem reconhecem semanticamente o estado do jogo.

A versao 0.3.5 nao implementa teletransporte real, speedhack, edicao de nivel, desbloqueio de sistemas ou alteracao de moedas/recompensas. Esses itens precisam ser validados em um ambiente de homologacao controlado antes de serem apresentados como funcionais.

## Instalacao e build

Requisitos: Windows 10/11, Python 3.10+.

```powershell
py -3 -m pip install -r requirements.txt
py -3 scripts/generate_assets.py
py -3 launcher.py
```

O GitHub Actions compila BetterNarutoOnline.exe e BetterNarutoOnline-Setup-0.3.5.exe. A versao portatil permanece congelada em 0.3.4.

## Testes

```powershell
py -3 -m unittest discover -s tests -v
$env:PYTHONPATH = "inspector"
py -3 -m unittest discover -s inspector/tests -v
$env:PYTHONPATH = "companion"
py -3 -m unittest discover -s companion/tests -v
```

## Privacidade e terceiros

As capturas permanecem locais ate o usuario exportar o ZIP. Cookies, Authorization, tokens, assinaturas, senhas, caminhos de desafio Cloudflare e IP local sao redigidos ou omitidos. O projeto nao redistribui o cliente oficial, CEF/CefSharp, Flash PPAPI ou perfis de navegador de terceiros. Consulte `THIRD_PARTY_NOTICES.md`.

## Downloads Windows

- **EXE principal (foco atual):** [release/BetterNarutoOnline.exe](release/BetterNarutoOnline.exe)
- **Instalador Windows:** [release/BetterNarutoOnline-Setup-0.3.5.exe](release/BetterNarutoOnline-Setup-0.3.5.exe)
- **Versao portatil:** [release/BetterNarutoOnline-Portable.zip](release/BetterNarutoOnline-Portable.zip) — congelada na 0.3.4, sem rebuild neste lote.
