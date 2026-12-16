# Better Naruto Online

## Festival de Inverno · Windows R8.7

[Leia o termo de uso](play/windows/TERMO-DE-USO.txt) · [Baixe o ZIP de teste no GitHub Actions](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49755162754/artifacts/16977454014) · [Guia de instalação e cobertura](docs/remake/atlas-r87.md) · [Licença e créditos](NOTICE.md)

<p>
<img src="play/windows/art/sprites/rubi-luta.webp" width="31%" alt="Rubi em combate">
<img src="play/windows/art/sprites/rosa-luta.webp" width="31%" alt="Rosa em combate">
<img src="play/windows/art/sprites/eventos.webp" width="31%" alt="Novos emblemas de eventos">
</p>

A R8.7 inclui 354 recortes em 20 folhas, dois panoramas e novos ícones para os 32 atalhos identificados. Rubi e Rosa têm poses próprias de movimento, luta e ações aéreas. Confira a [pasta dos sprites](play/windows/art/sprites/) ou abra **Campanha solo → Opções → Coleção de arte**.

- **Atualização** — Feche o jogo, baixe o artefato **BNO-Play-0.6.7-R8.7-Hotfix** e extraia o ZIP interno na pasta do launcher. Mantenha a pasta Arte e o banco de restauração.
- **Online** — Com o tema automático ativo, use F11 no modo integrado. Os emblemas de força, saúde, cupons e lingotes mudam na imagem. A retomada de vídeo de 2× a 10× pelo F8 preserva o relógio da partida.
- **Solo** — Escolha o traje, ajuste o ritmo até 10× e teste a pílula de 100 XP no perfil da campanha.

A compilação de teste do Windows está separada da última versão pública em Releases. Esta revisão mantém a versão Android existente.

## Pacote completo anterior · Windows BR 0.6.7

O pacote completo é portátil, inclui o cliente e a arte e reúne as prévias em uma pasta separada. No launcher, **Mais → Recursos → Exportar tudo em ZIP** salva toda a captura reconhecida da origem ativa. [Guia e pendências da edição](docs/remake/entrega-windows-067.md) · [Guia do Hermes](docs/remake/hermes-ninja-066.md)

## Baixar a edição Play

| Plataforma | Download | Requisitos |
|---|---|---|
| Windows | **[Baixar EXE](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe)** | Windows 10/11 x64. Cliente oficial apenas para jogar online |
| Android | **[Baixar APK](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.apk)** | Android 7 ou superior, ARM64 |

[Versões e notas da última publicação](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest) · [Verificar SHA-256](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/SHA256SUMS.txt) · [Histórico](https://github.com/W1CAPITAL/Better-Naruto-Online/releases)

No [BNO Play para Windows](play/windows/) marque **Jogar dentro do launcher** e clique em **Jogar online**. Após o login, em tela cheia (F11), leve o mouse ao centro da borda superior. Escolha **Batalha + FPS** e **60**. Use **Comparar** para conferir o efeito na metade direita. F6 combina os efeitos e a geração de quadros com escala interna até 4K. Para desligar o vídeo, use **Direto**. O tratamento de vídeo mantém o tempo da partida. As artes instaladas pelo tema usam o cache local.

Em **Recursos → Cache PC**, use **Exportar ZIP** para salvar os arquivos reconhecidos ou **Imagens** para selecionar somente JPEG e PNG. A busca também filtra a exportação.

Em **Instalação**, confira separadamente a versão do BNO e a do executável do cliente. Em **Jogo online**, copie ou salve os logs. Em **Recursos**, compare pastas, ZIPs e relatórios do Android com o índice mobile. A campanha original **A última lanterna** continua disponível pelo menu lateral.

No Android, a **1.3.23** instala ao lado da 1.3.22. Abra o app com o número **1.3.23** e faça login. Depois que o mapa chega, uma exceção do jogo gera um aviso em **Controles** e a sessão permanece aberta. **Copiar logs** e **Scraper** ficam disponíveis no portal e nos controles do jogo. [Mudanças, testes e código do Android](play/androidwork/).

A edição Play é experimental. No modo online, login, primeira missão e troca de mapa ainda precisam de validação em dispositivos reais. [Instruções e arquivos](release/) · [Código da primeira edição Play](https://github.com/W1CAPITAL/Better-Naruto-Online/tree/45c79642bb14b0c7334fa4596d648400257492a5/play)

## Ferramentas de desenvolvimento e versões anteriores

A documentação abaixo registra a linha anterior e o checkpoint 0.4.0. O EXE Play não inclui o Inspector nem o Companion.

- **Launcher:** inicia o cliente Windows original.
- **PC Inspector:** captura e analisa metadados de rede/recursos quando o CEF/CDP disponibiliza esses dados.
- **PC Mod:** grava e reproduz macros visuais de teclado/mouse; nao deve ser descrito como cheat autonomo sem validacao.
- **REA:** guia de integracao opcional para inspeção complementar do CEF/JavaScript no Codex CLI.

## PC Scraper 0.4.0 — recursos do checkpoint

O codigo recuperado acrescenta CDP multi-target, inventario de UI/acessibilidade, nomes de listeners, registro passivo de acoes, inventario de funcoes JavaScript, analise SWF/ABC, reconhecimento de cabecalho Naruto, parser LZMA/AMF3 de `resource.cfg`, mirror local e analise offline. O inventario de UI limita cada snapshot a 300 controles e consulta listeners em ate 200 controles.

A captura PC existente ainda e apenas da tela de login. Nao ha validacao completa apos entrar no mapa; veja [Relatorio da captura PC](research/pc-capture/README.md).

## Catalogo mobile: 57.806 recursos e 8,34 GB declarados

A captura mobile / Storm 1.3.20 fornecida continha 667 recursos efetivos, cerca de 50,35 MB. O `resource.cfg` lista 57.806 entradas e 8.344.500.149 bytes declarados (8,34 GB decimais / 7,77 GiB). **O catalogo nao significa que os 8,34 GB foram baixados.**

Na `main` verificada em 11/12/2026, `Resources/` contem 26 arquivos, totalizando 11.147.984 bytes. O Play 0.4.3 gera uma referência pesquisável com nomes, versões e tamanhos a partir do manifesto incluído no repositório. Veja [Armazenamento e catalogo](docs/GITHUB_STORAGE.md) e [resumo do resource.cfg](research/mobile-air/resource-cfg-summary.json).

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

## Executar a partir dos fontes extraídos da linha antiga

Requisitos: Windows 10/11 e Python 3.10+.

```powershell
py -3 -m pip install -r requirements.txt
py -3 scripts/generate_assets.py
py -3 launcher.py
```

## Testes da linha antiga

```powershell
py -3 -m unittest discover -s tests -v
$env:PYTHONPATH = "inspector"
py -3 -m unittest discover -s inspector/tests -v
$env:PYTHONPATH = "companion"
py -3 -m unittest discover -s companion/tests -v
```

## Privacidade, licença e distribuição

Omita cookies, cabeçalhos de autorização, tokens, senhas e dados de sessão de capturas e índices. Consulte a [política de armazenamento](docs/GITHUB_STORAGE.md), a [licença MIT](LICENSE) e os [avisos de terceiros](play/windows/THIRD_PARTY_NOTICES.md).

As etapas permanecem separadas: Etapa 2 e Etapa 3 nao sao iniciadas sem autorizacao explicita do usuario.
