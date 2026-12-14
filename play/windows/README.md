# BNO Play 0.5.5 para Windows

[Baixar a edição Play](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe) · [Versões e hashes](../../release/versions.json)

## Jogar online

Use Windows 10 ou 11 x64 com o cliente oficial. A versão pública contém o launcher da W1. Coloque o EXE ao lado da pasta `Naruto Online` ou indique a pasta que contém `Naruto Online.exe` em **Instalação → Procurar**. Se houver uma instalação salva disponível, ela terá preferência.

Para abrir diretamente o cliente configurado, execute `BetterNarutoOnline.exe --online`. Para iniciar a sessão integrada com os efeitos de batalha e o contador, use `BetterNarutoOnline.exe --online --batalha`. Esse segundo atalho habilita a captura da janela integrada desde a abertura, incluindo a tela de login. Se preferir ativar o vídeo depois de entrar, use a abertura normal.

Selecione **Jogar dentro do launcher** e clique em **Jogar online**. Esse modo começa em tela cheia em perfis novos. O launcher conserva a preferência de janela separada de versões anteriores. Faça login e escolha seu servidor pelo cliente. O BNO também procura a janela quando o cliente já está em execução. Se estiver minimizada, o BNO tenta restaurá-la. Se só aparecerem os registros da sessão, use **Buscar janela**. Depois de alguns segundos sem uma janela visível, **Tentar nova abertura** pede outra abertura ao executável da mesma instalação. O BNO não encerra o processo anterior. O próprio cliente pode recusar uma segunda instância.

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
| Batalha + FPS | Aplica os efeitos na resolução da janela e liga a geração de quadros. |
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
