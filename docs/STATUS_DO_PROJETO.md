# Estado do projeto — 16/12/2026

## Windows R8.8 • Teste público

[Pacote e critérios de aceitação](remake/windows-r88.md) · [Build Windows](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49763124632)

A R8.8 retira a campanha solo da distribuição e reúne o launcher, as mídias e três painéis de apoio. De 201 testes no Windows, 200 passaram e um dependente de uma captura local foi pulado. A captura foi testada à parte com a pasta de arte completa. A verificação gráfica passou pelas sete telas, testou tela cheia, exportação, recuperação de janela e saída do executável. Ainda falta a sequência online real de login, primeira missão, transição de mapa e reabertura.

## Histórico da R8.7

A [revisão R8.7](remake/atlas-r87.md) inclui dois trajes com poses de combate, dois lobos, dois cenários com grades locais, artes para o HUD e reaplicação de mídias após reinício. O botão de XP atua na campanha solo. A retomada de vídeo funciona de 2× a 10×. [Compilação no Windows](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49755162754) · [Termo de uso](../play/windows/TERMO-DE-USO.txt)

A suíte local executou 200 testes com o ZIP de referência. Passaram 199 e o teste de compartilhamento de arquivos do Windows foi pulado no Linux. No Windows passaram 199 testes e apenas o teste opcional com a captura privada foi pulado. O GitHub Actions compilou o executável e publicou o ZIP de teste. A revisão não certifica uma partida ao vivo nem todos os modelos BR. Faltaram 50 blocos na captura dos dois mapas. A continuidade em builds diferentes depende da assinatura dos arquivos.

## Histórico

## Candidata 0.6.6

A edição Windows BR reúne os três protagonistas e o Hermes Ninja. O [checkpoint de retomada](remake/checkpoint-066.md) documenta o que foi verificado nos arquivos BR e quais ações aguardam partida. As versões da tabela abaixo correspondem à última publicação pública.

## Publicação atual

| Plataforma | Download | Requisitos |
|---|---|---|
| Windows | **[Baixar EXE](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe)** | Windows 10/11 x64. Cliente oficial apenas para jogar online |
| Android | **[Baixar APK](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.apk)** | Android 7 ou superior, ARM64 |

[Versões e notas da última publicação](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest) · [Verificar SHA-256](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/SHA256SUMS.txt) · [Histórico](https://github.com/W1CAPITAL/Better-Naruto-Online/releases)

A edição Play começou com o EXE portátil 0.4.1 e o APK 1.3.21. As [versões preparadas na main](../release/versions.json) incluem a candidata Windows. A publicação pública exige a promoção do par Windows e Android. O instalador 0.3.5 e o ZIP 0.3.4 são anteriores à linha Play.

O [Windows Play 0.5.0](../play/windows/) substitui o treino pela campanha offline original **A última lanterna**. O teste completou as 12 missões e o primeiro andar da torre com 101 recargas de estado, uma após cada turno, sem acesso à rede. O modo solo usa banco próprio, três perfis, melhorias, teleporte pelo mouse, ritmo de campanha de 1× a 10× na R8.7 e edição de nível. O executável inclui a arte e as regras da campanha. O inventário mobile de 57.806 caminhos contém metadados e continua separado do jogo offline.

O [Windows Play 0.5.5](../play/windows/) aplica o modo **Batalha + FPS** na saída da janela integrada. O efeito desenha contornos, brilho e uma trama nas áreas escuras. A opção **Comparar** permite ver os dois tratamentos na mesma cena. O perfil de vídeo é independente do relógio do cliente. Alterar a meta para 60, 90, 120 ou Sem limite na barra ao vivo passa a habilitar a interpolação mesmo quando o perfil anterior usava apenas nitidez ou escala.

O Direct3D testa uma grade de até 256 × 144 pontos para descartar imagens repetidas antes de interpolar. No teste sintético WARP, após a primeira imagem, 30 imagens novas e 30 repetidas resultaram em 30 intermediárias e 60 apresentações. O contador é da saída de vídeo. Uma captura envolve também os elementos de interface. Esse teste não mede o FPS interno do jogo nem garante que a tela reproduza todas as apresentações.

A aba **Recursos** lê o cache local em blocos do cliente de PC e exporta arquivos identificados com seus hashes SHA-256. O catálogo de referência e os logs contêm metadados. O tema do Windows usa substituições reversíveis no cache local. A duração da partida depende do cliente.

No Android 1.3.22, o aparelho confirmou a sessão e recebeu os dois descritores de mapa. Uma exceção do AIR na primeira missão provocou o encerramento da sessão pelo próprio aplicativo. O [Android Play 1.3.23](../play/androidwork/) preserva a sessão nesse caso e registra o aviso, o tipo de exceção e as últimas operações. O teste de regressão reproduziu a sequência dos eventos e simulou a exceção. A reprodução offline passou em 663 transferências individuais, 239 transferências de mapas em lotes e 169 módulos SWF, 80 deles com cabeçalho legado. A validação em jogo no Windows e no Android ainda está pendente. [Instruções de publicação](../release/README.md).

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

O documento [Arquitetura autoritativa](ARQUITETURA_AUTORITATIVA.md) separa o que o cliente exibe do que o servidor decide. Ele cobre combate, saldo (ryos/lingotes/cupons/Lua/Sol), nivel/XP, recompensas, posicao/velocidade e serve de base para as Etapas 2 e 3.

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
