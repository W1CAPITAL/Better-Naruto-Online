# Estado do projeto — 11/12/2026

## Publicacao atual

- Repositorio: [W1CAPITAL/Better-Naruto-Online](https://github.com/W1CAPITAL/Better-Naruto-Online).
- Branch principal: `main`.
- Versao publicada em `main`: **0.3.5**.
- EXE principal: `release/BetterNarutoOnline.exe`.
- Instalador: `release/BetterNarutoOnline-Setup-0.3.5.exe`.
- Versao portatil: 0.3.4, congelada.

## Checkpoint 0.4.0 recuperado

O codigo-fonte 0.4.0 foi recuperado em `Better-Naruto-Online-0.4.0-CHECKPOINT.zip`. O codigo extraido passou por 117 testes unitarios locais (21 launcher, 84 Inspector, 12 Companion), executados em Python 3.13.5.

O checkpoint nao e a versao publicada na `main`. Nao foi produzido EXE/instalador Windows 0.4.0 neste checkpoint, e a captura de gameplay PC ainda esta pendente. Consulte [Lote 0.4.0](LOTE_0.4.0.md).

## Dados e recursos

| Conjunto | Estado |
|---|---|
| Catalogo `resource.cfg` | 57.806 entradas; 8.344.500.149 bytes declarados |
| ZIP mobile | 667 recursos efetivos; cerca de 50,35 MB |
| Analise mobile | 170 SWF e 75 XML analisados |
| Recursos binarios em `Resources/` na main | 26 arquivos; 11.147.984 bytes |
| Mirror completo de 8,34 GB | Nao existe ainda |

Veja [Armazenamento e catalogo](GITHUB_STORAGE.md).

## Captura PC

A captura PC disponivel foi feita na tela de login: 27 requisicoes HTTP, 23 assets estaticos, 1 corpo JSON, 5 arquivos de metadados e 81 observacoes TCP. Nao ha frames WebSocket, SWF ou XML nessa captura. Ela nao e uma sessao de gameplay.

A proxima validacao deve ocorrer apos selecionar servidor e entrar no mapa, capturando UI, scripts, listeners, recursos, cache e trafego sanitizado.

## Economia e progressao

O inventario mobile encontrou referencias a cupons, lingotes, lojas, recargas, premios, configuracoes Moon/Sun e vestes. Ryo e a semantica de Moon/Sun continuam sem confirmacao suficiente. Veja [Economia, lojas e progressao](ECONOMIA_E_PROGRESSAO.md).

## Fases

- Etapa 1: ferramentas de descoberta, captura, analise e demonstracao.
- Etapa 2: nao iniciada sem a expressao explicita `ETAPA 2`.
- Etapa 3: nao iniciada sem a expressao explicita `ETAPA 3`.

## Pendencias objetivas

1. Publicar/mesclar o codigo 0.4.0 depois de revisar a diferenca com a `main`.
2. Executar build Windows e validar o EXE/instalador 0.4.0.
3. Fazer captura PC apos entrar no mapa.
4. Espelhar localmente os recursos prioritarios e analisar os CFG/SWF adicionais.
5. Atualizar este documento com resultados medidos, sem converter candidatos estaticos em funcionalidades confirmadas.
