# BNO Play 0.6.7 para Windows

[Baixar a edição Play](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe) · [Versões e hashes](../../release/versions.json)

## Central BR

Abra **Hermes Ninja** para diagnóstico, busca de eventos BR, formação, farm e medição de vídeo. [Como usar](../../docs/remake/hermes-ninja-066.md) · [Cobertura dos protagonistas](../../docs/remake/checkpoint-066.md)

## Jogar online

Use Windows 10 ou 11 x64 com o cliente oficial. A versão pública contém o launcher da W1. Coloque o EXE ao lado da pasta `Naruto Online` ou indique a pasta que contém `Naruto Online.exe` em **Instalação → Procurar**. Se houver uma instalação salva disponível, ela terá preferência.

Para abrir diretamente o cliente configurado, execute `BetterNarutoOnline.exe --online`. Para iniciar a sessão integrada com os efeitos de batalha e o contador, use `BetterNarutoOnline.exe --online --batalha`. Esse segundo atalho habilita a captura da janela integrada desde a abertura, incluindo a tela de login. Se preferir ativar o vídeo depois de entrar, use a abertura normal.

Selecione **Jogar dentro do launcher** e clique em **Jogar online**. Esse modo começa em tela cheia em perfis novos. O launcher conserva a preferência de janela separada de versões anteriores. Faça login e escolha seu servidor pelo cliente. O BNO também procura a janela quando o cliente já está em execução. Se estiver minimizada, o BNO tenta restaurá-la. Se só aparecerem os registros da sessão, use **Buscar janela**. Depois de alguns segundos sem uma janela visível, **Tentar nova abertura** pede outra abertura ao executável da mesma instalação. O BNO não encerra o processo anterior. O próprio cliente pode recusar uma segunda instância.

## Jutsus no cache

A edição 0.6.3 aceita texturas de efeitos indexadas em `Arte/Natal/Jutsus`. Cada pacote privado contém PNGs com o tamanho original e um índice `acoes.json` que associa o SHA-256 do SWF de origem aos IDs das imagens. O launcher exige a versão exata, preserva os demais blocos e confere o tamanho final. A troca é local. Outros personagens que usam o mesmo efeito também podem exibi-lo.

Com o Natal automático ativo, o aplicativo confere a arte de cada modelo de luta e efeito a cada abertura. O conteúdo visual é distribuído à parte. O executável sozinho não inclui os jutsus. **Restaurar tudo** no editor reverte os arquivos do perfil selecionado e desliga a aplicação automática.

## Animações no editor visual

Em **Visual e música → Animações**, selecione o ID e a ação. Compare a imagem original com a prévia e avance quadro a quadro. A velocidade vale somente para a prévia. O leitor MME usa os intervalos e pontos de registro originais. A rotação é aproximada. Sons, interpolação e composição de efeitos externos continuam a cargo do cliente.

**Exportar poses** cria um ZIP de trabalho com PNGs numerados pelo identificador público da imagem e um arquivo de referência `poses.json`. Para trocar artes, conserve os nomes, as medidas e esse arquivo. **Ler ZIP editado** valida a assinatura do modelo de origem e importa somente as imagens alteradas. Mudanças nos tempos do JSON são ignoradas. As sequências opcionais de `Arte/Sequencias` contêm uma ação em `acoes.json` e PNGs. **Testar nesta ação** distribui a sequência pelo número de poses do destino. Ações com imagens simultâneas exigem edição individual. O mesmo desenho pode aparecer em várias habilidades.

Clique em **Usar prévia**, depois **Voltar → Aplicar ao cache**. A fila fica em memória. Use o traje Original, Natal ou Natal + e mantenha o substituto em Manter para o ID editado. **Desfazer modelo** só limpa a fila desse recurso. **Restaurar tudo** usa a cópia do cache anterior à aplicação.

**Natal +** permite experimentar bordados em mais modelos humanos de luta ou vila que aparecerem no cache. Requer amostras de tecido locais em `Arte/Natal/Tecidos`. A máscara estima o tecido pela cor e posição. Pode atingir cabelo ou acessórios. O tema Natal comum dá prioridade aos trajes preparados e deixa modelos ausentes intactos. Molduras opcionais de retrato são selecionadas pelo tamanho exato da imagem.

## Efeitos e jutsus — desenvolvimento a partir da 0.6.2

A janela **Animações e efeitos** lista também recursos de combate MME reconhecidos no cache. Selecione o arquivo e a ação exatos. O editor mostra as camadas e conserva os intervalos, os pontos de registro e as demais tags do arquivo. É possível exportar PNGs, importar edições da mesma versão e testar uma sequência visual.

Para a biblioteca de sequências de efeitos (separada dos corpos dos ninjas), use `Arte/Efeitos-Sequencias`. O utilitário offline `python effect_atlas.py caminho/atlas.png Arte/Efeitos-Sequencias` divide a folha de quatro linhas por quatro colunas em quatro ZIPs com transparência, sem atribuir efeitos a habilidades. A pasta de destino deve ser nova. As sequências não são substituições automáticas. A aplicação continua dependendo do recurso original presente no cache e de uma correspondência validada.

Uma sequência não pode editar automaticamente quadros compartilhados com outra ação nem transformar um efeito estático em uma animação. Efeitos simultâneos exigem edição por PNG; alterações de quadros compartilhados exigem um pacote especificamente validado. A importação usa o hash do original; a transação existente mantém backup e valida o tamanho e a identidade das tags não gráficas. A prévia não confirma o funcionamento em combate real. Nenhuma alteração é feita no servidor, nos atributos ou nas regras.

## Natal

Se a pasta de arte privada `Arte/Natal` acompanha o programa, **Jogar online** aplica o tema antes da abertura do cliente. A opção vem marcada em Configurações. A primeira visita baixa os recursos ausentes. O launcher processa os arquivos novos na abertura seguinte. O log informa quantos itens foram preparados. Gravar um ajuste manual ou restaurar o cache desativa a aplicação automática para preservar a escolha.

O tema trata cada mapa por build. O BNO confere a grade de MapInfo e do CFG, todos os blocos no cache e a imagem de visão geral. Usa um conjunto completo de blocos ou recorta o panorama inteiro com a mesma referência. Quando faltam arquivos ou algum bloco é incompatível, toda a região fica com a arte original. Alterações parciais feitas por versões anteriores são restauradas quando ainda constam do backup. A geometria, as colisões e as máscaras continuam no cliente. As artes e músicas são distribuídas separadamente do código.

## Visual e música

Abra o editor com `BetterNarutoOnline.exe --visual`. Visite uma vila e uma luta no cliente PT antes de usar. Feche o cliente, atualize a lista e escolha o perfil. A edição é opcional e local. Verifique as regras do serviço antes de aplicar.

- **Variar por cenário** escolhe uma arte para cada fundo de batalha disponível. Para fixar uma escolha, selecione um ID e uma imagem. A última seleção em **Todos** substitui as escolhas individuais.
- **Mapas e vilas** oferece iluminação alternativa ou blocos redesenhados de Natal, inclusive minimapas. A geometria e os caminhos continuam originais.
- **Paleta geral** altera a paleta dos quadros de personagens, fichas e retratos compatíveis. **Cor só para o ID original** personaliza a cor de um personagem ou traje específico. Escolha dois IDs para substituir poses que compartilhem o mesmo nome de ação. As escolhas acumulam por ID em todas as categorias compatíveis. **Relatório** mostra as escolhas. **Limpar escolhas** reinicia o formulário sem tocar no disco.
- **Música** substitui faixas em MP3 já carregadas. Pode haver corte, repetição antecipada ou silêncio. O tamanho de cada recurso fica fixo.
- **Aplicar ao cache** grava apenas mídias locais reconhecidas. **Restaurar tudo** reverte as alterações ainda reconhecidas neste perfil, usando `%APPDATA%/BetterNarutoOnline/arte.sqlite3`. Downloads novos prevalecem. Evite abrir o cliente ou desligar o computador durante a gravação.
- **Jogar online** inicia o cliente. Não precisa ligar a captura, a interpolação ou o Cinema. Se um recurso for baixado de novo, repita a edição depois de fechar o cliente. As escolhas ficam no formulário até sair desta página.

O editor guarda o tamanho de cada entrada e as dimensões de cada imagem. Confere a identidade dos blocos não gráficos de cada animação antes de gravar e pula arquivos incompatíveis. O cliente pode rejeitar ou atualizar alterações. Podem ocorrer recortes e poses desencontradas. Em caso de falha, restaure os originais. Os efeitos de vídeo em 4K continuam opcionais e independentes. O editor não converte os personagens em arte 4K nativa.

O pacote de arte é privado. A versão de código aceita imagens JPG ou PNG em `Arte/Arenas`, MP3 em `Arte/Trilhas`, PNGs por ID em `Arte/Retratos` e `Arte/Vestes`, e pacotes de quadros em `Arte/Modelos` ao lado do EXE. Um pacote de quadros usa o nome `Luta-12345678.zip`, `Vila-12345678.zip` ou `Ficha-12345678.zip`, com arquivos PNG numerados e um objeto `acoes.json` que associa nomes de poses a listas de números. Nenhum executável externo é necessário para o editor.

## Cinema

Na barra de tela cheia, **Cinema** ajusta a cor da imagem que o cliente já compôs. **Contraste ±** alterna a intensidade. A arte das arenas vem dos JPEGs no cache e o próprio cliente desenha personagens, efeitos, menus e diálogos sobre o cenário. O processamento de vídeo apresenta o quadro atual nos cortes, nas mudanças grandes e nos pontos em que as amostras de movimento divergem.

O atalho `BetterNarutoOnline.exe --online --luar` continua abrindo o perfil Cinema. **Direto** desliga os filtros. **Fechar só o BNO** restaura a janela do cliente e fecha o launcher.

O registro mostra a taxa recebida e a parcela do tempo em que a rotina de vídeo está ocupada. Essa parcela inclui a espera pela apresentação da imagem e não representa o uso total da GPU. Se a saída ficar abaixo de 20 FPS e a rotina ocupar mais de 62% do intervalo em duas medições consecutivas, o BNO desliga os filtros e mantém a partida aberta.

## Ajustar os FPS durante a partida

1. Com o jogo integrado, entre em tela cheia com F11 e faça login.
2. Leve o mouse ao centro da borda superior e selecione **Batalha + FPS**, depois **60**. Clique em **Comparar** para ver a cena original à esquerda e os efeitos à direita. Clique novamente para aplicar o efeito à tela toda. A comparação usa a mesma cadência nas duas metades.
3. A barra ao vivo salva a taxa de saída. **60**, **90**, **120** e **Sem limite** também ligam a geração de quadros nos perfis sem interpolação. **30** e **45** iniciam Leve quando o vídeo está desligado. Para reduzir a carga com tudo ligado, selecione **Leve** e **45**. **Direto** encerra o auxiliar.

O contador fica no alto da tela quando a barra se recolhe. Ele mostra a meta, a saída medida em apresentações por segundo e a quantidade de quadros intermediários gerados. Se a barra indicar **Fluxo direto** ou o contador mostrar **Pausa FG**, a geração foi suspensa temporariamente por sobrecarga. A opção **Sem limite** remove o intervalo fixo entre apresentações. A tela pode exibir menos quadros que a saída do BNO.

## Tela cheia e imagem

| Controle | Efeito |
|---|---|
| F11 | Alterna entre o painel e a tela cheia sem fechar o cliente. |
| Centro da borda superior | Mostra a barra com os atalhos e as medidas do filtro. |
| Batalha + FPS | Gera quadros onde há correspondência de movimento e conserva a cor do perfil atual. |
| Mostrar FPS ou Ocultar FPS | Alterna o contador de saída. A preferência fica salva. |
| F6 em tela cheia | Liga os efeitos de batalha e a interpolação com escala interna até 4K. Pressione novamente para desligar o vídeo. |
| F7 em tela cheia | Pausa a imagem para ler ou inicia a retomada. O jogo e o áudio continuam. |
| F8 em tela cheia | Alterna a velocidade da retomada entre 2× e 3× e salva a preferência. |
| F9 em tela cheia | Descarta o trecho pendente e volta imediatamente ao vivo. |
| F10 em tela cheia | Liga ou desliga o processamento de vídeo. Ative após o login. |
| Painel → FPS e imagem | Escolhe a taxa de saída, os filtros e a abertura automática em tela cheia. |
| Jogo online → FPS e vídeo | Permite aplicar os filtros na sessão atual. |

O launcher remove o menu, a barra superior, as margens e o rodapé ao entrar em tela cheia. O site do jogo ainda controla sua própria barra superior, o tamanho da cena e a rolagem. Se o cliente não aceitar a integração, use a janela separada.

### Filtros experimentais

O auxiliar requer Windows 10 versão 2004 ou posterior, captura de janela disponível e GPU com Direct3D 11 nível 11.0. Os botões de FPS e as teclas F6, F7 e F10 usam a captura da janela integrada do BNO. As imagens ficam na memória do dispositivo, sem gravação em disco ou envio a servidores. A projeção conserva as coordenadas do mouse. O Windows pode sinalizar a captura com uma borda. Quando o BNO perde o foco, a camada de saída fica oculta.

Durante a pausa, a imagem permanece na resolução da janela. O vídeo para a retomada usa até 120 amostras de até 640 × 360 pixels em memória gráfica. Após 10 segundos, os quadros mais antigos podem ser descartados. A camada de vídeo bloqueia cliques sobre a imagem atrasada. O teclado continua ativo. Ao trocar de aplicativo, voltar ao vivo ou sair da tela cheia, o auxiliar descarta o histórico. A retomada termina quando a imagem alcança o presente.

- **Batalha** reforça contornos e reflexos e acrescenta um padrão de tecido em tons escuros. O tratamento usa a cor dos pixels, sem identificar os personagens. Pode aparecer também em sombras do cenário. A intensidade cai nas faixas superior e inferior para preservar a interface. O perfil atua sobre a imagem já desenhada. Não substitui os arquivos de roupa ou as sequências originais de animação.
- **Remaster 4K** em F10 usa a escala, nitidez e cor do perfil salvo. Respeita a opção de gerar quadros intermediários.
- **Nitidez** aplica o RCAS da AMD na resolução da tela.
- **Até 4K** usa FSR 1 EASU e RCAS numa superfície proporcional de até 3840 × 2160. Se o monitor for menor, o resultado volta ao tamanho físico da janela. Em resolução nativa igual ou maior, aplica somente a nitidez. Essa opção vem desligada e pode elevar o consumo de GPU.
- **Quadros intermediários** estima o movimento uma vez por par de imagens. Nos modos de taxa fixa, interpola até cinco quadros por intervalo conforme a cadência de captura. Com 24 capturas por segundo e meta de 120 FPS, o BNO calcula quatro imagens intermediárias e apresenta a quinta imagem da fonte. O teste em Direct3D WARP confere cinco fases distintas e o simulador confere a distribuição dos quadros ao longo de um minuto. A contagem simulada não mede o desempenho de uma partida. Podem ocorrer atraso e distorções.
- **Cor** ajusta a saturação e o contraste da imagem final.
- A barra separa a resolução do filtro da área de exibição e informa as taxas de captura, geração e saída. Com interpolação ativa, uma amostra de até 256 × 144 pontos ajuda a descartar repetições. É uma estimativa. Pequenos movimentos entre pontos podem passar despercebidos. Quando a resposta da GPU atrasa, o BNO aceita a captura sem confirmação e soma o caso em **sem comparação**. Os logs registram essas medidas aproximadamente a cada 10 segundos de vídeo. Em sobrecarga, o BNO suspende a interpolação por pelo menos 1,5 segundo. Uma nova imagem tem prioridade sobre quadros intermediários pendentes.

Se aparecer uma tela preta, atraso ou um menu desalinhado, use F10 para voltar à imagem original. F11 também encerra o filtro. O assistente usa [Windows Graphics Capture](https://learn.microsoft.com/windows/win32/api/windows.graphics.capture.interop/nf-windows-graphics-capture-interop-igraphicscaptureiteminterop-createforwindow) e os [shaders FP32 da AMD](THIRD_PARTY_NOTICES.md). O processamento visual não muda o relógio da partida, os arquivos do jogo ou as texturas online. Não há integração com DLSS ou Lossless Scaling.

## Jogar offline

No Windows 10 ou 11 x64, abra **BetterNarutoOnline.exe → Jogar offline → Iniciar missão 01**. Para ir direto à campanha, execute `BetterNarutoOnline.exe --offline`. Nesse modo a abertura dispensa login, internet, cliente oficial e instalação de Python.

![A última lanterna, tela de início da campanha solo](art/campanha.webp)

**A última lanterna** é uma história original do BNO. Aya, Lio e Taro precisam reacender a chama da vila. Há 12 missões, três regiões e uma torre de dificuldade crescente após o desfecho. A história, as ilustrações e as regras locais são independentes do serviço oficial de Naruto Online. O progresso permanece no computador.

| Ação | Controle |
|---|---|
| Viajar | Clique no cenário ou em uma missão liberada. Use as setas ou WASD para andar. |
| Teleportar | Clique com o botão direito no mapa. Procure nove lanternas que rendem moedas e XP. |
| Lutar | Clique em Entrar em batalha ou pressione Enter. Clique no inimigo ou use Tab para escolher o alvo. |
| Usar técnica | Clique na carta ou pressione 1, 2, 3 ou 4. A equipe compartilha vida e energia. |
| Melhorar a equipe | Abra a loja no mapa ou após a luta. Vitórias repetidas rendem moedas e XP com recompensa reduzida. |
| Acelerar | O botão 1× alterna para 2× e 3× e altera a duração das animações e dos deslocamentos. |
| Jogar em tela cheia | Pressione F11. Use Esc para sair da tela cheia. |
| Mudar de perfil | Abra Opções. Há três perfis independentes. Fora da batalha, clique no nível para personalizá-lo. Use 0 para voltar ao nível por XP. |

**Primeira batalha.** Use Faísca para obter energia. Sol nascente custa quatro pontos e atinge todos os inimigos. Muralha reduz em 75% o dano recebido no turno, com arredondamento. Renovar recupera vida. Confira os movimentos previstos junto às barras dos adversários antes de escolher.

**Como continuar.** O jogo grava cada turno, compra e recompensa em `%APPDATA%\BetterNarutoOnline\lanternas.sqlite3`. Use **Pausar e sair** ou feche a janela. Ao abrir a campanha de novo, a luta continua do último turno salvo. **Recuar ao mapa** encerra a luta atual. O banco do antigo treino permanece intacto. Os dados de teste não são importados para a história.

## Diagnóstico

- **Instalação** separa as versões do BNO, do arquivo `Naruto Online.exe` e do CEF. A versão do arquivo pode diferir da versão dos recursos carregados. O BNO confere o arquivo ao iniciar, 30 segundos depois e ao detectar a reinicialização do cliente.
- **Instalação** verifica a presença e o tamanho não nulo de 16 componentes, incluindo o processo auxiliar do navegador e o plugin Flash. A verificação não autentica os binários.
- **Jogo** exibe a linha do tempo da sessão. Use **Copiar logs** ou **Salvar TXT** mesmo depois que o cliente fechar. A lista conserva os últimos 120 eventos enquanto o BNO está aberto. O código de saída depende do processo observado.
- A linha do tempo acompanha a janela e o processo no Windows. Login, seleção do servidor, renderização do mapa e resultado da batalha pertencem ao cliente oficial.

## Recursos

**Recursos** abre uma referência pesquisável do catálogo mobile PT 9.44 Build 300. Há 57.806 caminhos e 8.344.500.149 bytes declarados. Cada caminho conserva sua versão de origem. O índice contém apenas nomes e tamanhos. A versão para PC pode usar outro inventário.

1. Abra **Cache PC** para localizar o cache em blocos do cliente. Se necessário, use **Pasta** e selecione a pasta `Browers/Cache` ou abra uma cópia pelo botão **ZIP ou JSON**. Se o Windows bloquear o acesso, feche o cliente e tente novamente.
2. Busque um caminho como `assets/scene/map/` para restringir a seleção. **Exportar ZIP** salva os arquivos disponíveis em todas as páginas filtradas. **Imagens** limita a seleção a JPEG e PNG. O ZIP preserva os caminhos de versão e inclui `inventario.json` com tamanhos e hashes SHA-256. Se o cache mudar entre a leitura e a exportação, o BNO ignora os dados alterados. Atualize a leitura para tentar novamente.
3. A leitura do cache considera respostas HTTP 200 do CDN PT com caminhos no índice e até 32 MiB por arquivo. O ZIP não inclui cookies, cabeçalhos ou parâmetros de URL. O BNO não baixa itens ausentes e pode deixar de reconhecer outros formatos de cache.

Também é possível abrir uma árvore de arquivos com as pastas de versão, uma captura ZIP ou um relatório de transferências do Android. O catálogo e o relatório JSON permitem exportar apenas metadados. Há um limite de 150 mil entradas por pasta ou ZIP. O limite do JSON é de 4 MiB e 20 mil registros.

- **Identificados** mostra os caminhos reconhecidos. O total de bytes usa um único registro por caminho e versão.
- **Falhas** inclui arquivos que falharam em algum momento. **Recuperados** separa os que depois tiveram resposta HTTP 200 com dados.
- **Sem registro** significa que a seleção não trouxe evidência sobre o item. Um arquivo compactado ou um cache com nomes transformados pode não ser reconhecido.
- Uma diferença de tamanho pode indicar uma versão ou representação diferente. A igualdade também não garante integridade. O leitor de recursos não altera a pasta do jogo.
- Dê dois cliques em uma linha para ver o caminho completo. **JSON** inclui todas as páginas do filtro atual. O relatório usa somente os nomes da referência e contagens locais.

## Importar fontes locais e recuperar mapas

No launcher, abra **Visual e música**. Os botões **Importar fontes ZIP** e **Instalar mapas ZIP** executam essas operações sem exigir Python separado. Baixe os ZIPs da biblioteca para o computador e selecione-os no diálogo. Os comandos abaixo são alternativas para desenvolvimento e diagnóstico.

A partir da revisão R8, os arquivos de origem locais podem ser aproveitados sem executar mods ou código ActionScript. O importador lê somente imagens, metadados de animação e MP3s de arquivos ZIP conhecidos. Modelos importados guardam o SWF de origem e só podem ser aplicados quando os nomes de ações, FPS, intervalos e camadas forem compatíveis com o modelo do cache.

Na pasta `play/windows`, execute:

```powershell
python import_sources.py --arte Arte "NARUTO ONLINE OSSIA MOD1.30.zip" "Naruto Online Morningstar Kaguya v1.06.zip" "BNO-Scraper-Completo(6).zip"
```

O importador pode preencher `Arte/Modelos`, `Arte/Natal/OSSIA`, `Arte/Natal/Veste`, `Arte/Natal/Efeitos`, `Arte/Natal/Mapas` e `Arte/Trilhas`. Ele prioriza arquivos do cliente `PT_NarutoAlpha6.00Build300`, quando essa origem existe, e valida a cronologia dos modelos no momento da troca. Não substitui arquivos existentes: variantes conflitantes ficam registradas em `Arte/importacao-fontes.json`. MP3s são validados, mas não atribuídos a faixas diferentes por adivinhação; use nomes iguais ou um mapeamento revisado em `Arte/Trilhas/manifest.json`.

O lote 07 de mapas é uma revisão offline. Para transformar somente os 85 blocos marcados como recuperados em um pacote visual instalável, execute:

```powershell
python -m central_br.install_map_review "BNO-Mapas-Revisao-07.zip" "BNO-Mapas-Revisao-07-Instalavel.zip"
```

Extraia a pasta `Natal` do ZIP resultante dentro da pasta `Arte` existente. Os blocos são recortados da captura de revisão verificada e re-encodados em JPEG nas dimensões originais. Isso recupera a arte visual disponível no lote; não cria os outros 305 blocos ausentes, não altera MapInfo/CFG, colisões, rotas ou dados do servidor. O relatório `mapas-importados.json` registra cada bloco e seu hash.

Os blocos de mapa importados só podem ser aplicados a entradas já existentes no cache. Se uma entrada ainda não estiver no cache, entre no jogo, visite o mapa para o cliente baixá-la, feche o jogo e atualize o perfil no BNO. O importador não cria entradas CEF nem inventa os blocos que não existem nas fontes.\n\nO cache só é atualizado com o cliente fechado. Depois de importar, abra o BNO, atualize o perfil em **Visual e música** e execute a preparação. Confira o relatório e use **Restaurar tudo** se algum recurso não aparecer corretamente.

## Compilar

Na raiz desta pasta, use Windows x64, Python 3.11 com Tk, Visual Studio com C++ x64, Windows SDK com FXC e o repositório completo. O primeiro build baixa os dois cabeçalhos do FSR 1 de uma revisão fixa e verifica o SHA-256 de ambos. Execute `build_windows.bat`. O script gera a arte original do launcher e monta o índice a partir do `resource.cfg` no diretório Resources do projeto, após conferir seu SHA-256. Uma alteração da base exige revisar o formato e os totais de referência. O EXE fica em `dist`. A etapa de instalador requer Inno Setup 6 e é opcional.

Para testar com o ambiente Python ativo, execute na mesma pasta:

```powershell
python -m pip install -r requirements.txt
python scripts/generate_assets.py
python scripts/build_index.py
python scripts/build_video.py
.\assets\video\BnoDisplay.exe --window-test
python -m unittest discover -s tests -v
python tests/smoke.py
```

O teste gráfico percorre sete telas, alterna a tela cheia em uma janela Win32 de teste e confere a abertura offline, uma batalha, a pausa, a loja e a troca de perfis. O teste de vídeo confere a pausa, a retomada em 3× e o retorno automático ao vivo por meio do canal de comandos do auxiliar. O build valida o FSR e a interpolação no Direct3D WARP com imagens sintéticas. Ele não abre o cliente do jogo. A validação da primeira missão do modo online em conta real permanece pendente. O teste separado da campanha solo bloqueia a criação de conexões e reabre o banco de dados a cada turno até a primeira vitória na torre.

## Central BR

Abra **Eventos → Abrir Central BR** no pacote privado, que inclui `Central-BR.html` ao lado do executável. O painel funciona no navegador, com dados do Brasil. Servidor, nível, versão e recursos são locais e manuais. A agenda do launcher continua independente. As referências históricas de farm e progressão podem divergir da conta.

**Efeitos e cenas** inclui uma restauração de vídeo para a cópia conferida de Devastação Planetária, em 1080p. As assinaturas de entrada e de saída precisam coincidir. O cliente continua responsável pela reprodução, pelos sons e pelos efeitos externos. Arte e vídeos do pacote privado permanecem fora do repositório.
