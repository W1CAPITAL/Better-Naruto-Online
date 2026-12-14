# BNO Play 0.4.3 para Windows

[Baixar a edição Play](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe) · [Versões e hashes](../../release/versions.json)

## Abrir o jogo

Use Windows 10 ou 11 x64 com o cliente oficial. A versão pública contém o launcher da W1. Coloque o EXE ao lado da pasta `Naruto Online` ou indique a pasta que contém `Naruto Online.exe` em **Localizar instalação**. Se houver uma instalação salva disponível, ela terá preferência.

Selecione **Jogar dentro do launcher** e clique em **Iniciar jogo**. Esse modo começa em tela cheia em perfis novos. O launcher conserva a preferência de janela separada de versões anteriores. Faça login e escolha seu servidor pelo cliente. Se o cliente já estiver aberto, use **Jogo → Tela cheia** para pedir a integração da janela da mesma instalação.

## Tela cheia e imagem

| Controle | Efeito |
|---|---|
| F11 | Alterna entre o painel e a tela cheia sem fechar o cliente. |
| Centro da borda superior | Mostra a barra com os atalhos e as medidas do filtro. |
| F10 em tela cheia | Liga ou desliga o processamento de vídeo. Ative após o login. |
| Painel → Vídeo e tela | Escolhe os filtros e a abertura automática em tela cheia. |
| Jogo → Vídeo | Permite aplicar os filtros na sessão atual. |

O launcher remove o menu, a barra superior, as margens e o rodapé ao entrar em tela cheia. O site do jogo ainda controla sua própria barra superior, o tamanho da cena e a rolagem. Se o cliente não aceitar a integração, use a janela separada.

### Filtros experimentais

O auxiliar requer Windows 10 versão 2004 ou posterior, captura de janela disponível e GPU com Direct3D 11 nível 11.0. O F10 inicia a captura apenas da janela do BNO. As imagens ficam na memória do dispositivo, sem gravação em disco ou envio a servidores. A projeção conserva as coordenadas do mouse. O Windows pode sinalizar a captura com uma borda. Quando o BNO perde o foco, a camada de saída fica oculta.

- **Nitidez** aplica o RCAS da AMD na resolução da tela.
- **Até 4K** usa FSR 1 EASU e RCAS numa superfície proporcional de até 3840 × 2160. Se o monitor for menor, o resultado volta ao tamanho físico da janela. Em resolução nativa igual ou maior, aplica somente a nitidez. Essa opção vem desligada e pode elevar o consumo de GPU.
- **Quadros intermediários** alterna uma imagem estimada e uma capturada. O filtro procura deslocamentos locais entre pares de amostras. A meta de apresentação é de 60 FPS, a partir de até 30 amostras/s. Interpolação pode introduzir atraso e artefatos. Desmarque essa opção se a origem já for fluida.
- **Cor** ajusta a saturação e o contraste da imagem final.
- A barra indica apresentações por segundo, amostras capturadas, quadros estimados e resolução interna. Esses números não medem os FPS do motor. A taxa observada depende do hardware e da cena.

Se aparecer uma tela preta, atraso ou um menu desalinhado, use F10 para voltar à imagem original. F11 também encerra o filtro. O assistente usa [Windows Graphics Capture](https://learn.microsoft.com/windows/win32/api/windows.graphics.capture.interop/nf-windows-graphics-capture-interop-igraphicscaptureiteminterop-createforwindow) e os [shaders FP32 da AMD](THIRD_PARTY_NOTICES.md). O processamento visual não muda o relógio da partida, os arquivos do jogo ou as texturas online. Não há integração com DLSS ou Lossless Scaling.

## Treino local

Em **Treino local**, escolha Vila, Floresta ou Campo. Clique com o botão direito para teleportar. As setas ou WASD movem o marcador. Use **1×**, **2×** ou **3×** para mudar a distância por passo. Digite um nível entre 1 e 999 e pressione Enter ou **Aplicar**, ou use **−** e **+** para descer e subir um nível. Cada ação aparece no log de sessão. As três texturas de cenário originais do treino têm resolução de 3840 × 2160.

A aba usa o módulo [World](../../local-admin/world.py) com um perfil separado em `%APPDATA%\BetterNarutoOnline\treino.sqlite3`. Os ajustes são exclusivos desse perfil. Nenhum comando é enviado à conta ou ao servidor do jogo.

## Diagnóstico

- **Instalação** verifica a presença e o tamanho não nulo de 16 componentes, incluindo o processo auxiliar do navegador e o plugin Flash. A verificação não autentica os binários.
- **Jogo** exibe a linha do tempo da sessão. Use **Copiar logs** ou **Salvar TXT** mesmo depois que o cliente fechar. A lista conserva os últimos 120 eventos enquanto o BNO está aberto. O código de saída depende do processo observado.
- A linha do tempo acompanha a janela e o processo no Windows. Login, seleção do servidor, renderização do mapa e resultado da batalha pertencem ao cliente oficial.

## Recursos

**Recursos** abre uma referência pesquisável do catálogo mobile PT 9.44 Build 300. Há 57.806 caminhos e 8.344.500.149 bytes declarados. Cada caminho conserva sua versão de origem. O índice contém apenas nomes e tamanhos. A versão para PC pode usar outro inventário.

Use **Pasta** para comparar uma árvore de arquivos que mantenha os diretórios de versão. Use **ZIP ou JSON** para abrir uma captura local ou o relatório de transferências do BNO para Android. A leitura do ZIP consulta os metadados sem extrair ou executar seu conteúdo. Há um limite de 150 mil entradas por pasta ou ZIP. O limite do JSON é de 4 MiB e 20 mil registros.

- **Identificados** mostra os caminhos reconhecidos. O total de bytes usa um único registro por caminho e versão.
- **Falhas** inclui arquivos que falharam em algum momento. **Recuperados** separa os que depois tiveram resposta HTTP 200 com dados.
- **Sem registro** significa que a seleção não trouxe evidência sobre o item. Um arquivo compactado ou um cache com nomes transformados pode não ser reconhecido.
- Uma diferença de tamanho pode indicar uma versão ou representação diferente. A igualdade também não garante integridade. O leitor de recursos não altera a pasta do jogo.
- Dê dois cliques em uma linha para ver o caminho completo. **Exportar JSON** inclui todas as páginas do filtro atual. O relatório usa somente os nomes da referência e contagens locais.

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

O teste gráfico percorre sete telas, alterna a tela cheia em uma janela Win32 de teste e confere o perfil de treino. O build valida o FSR e a interpolação no Direct3D WARP com imagens sintéticas. Ele não abre o cliente do jogo. A validação em conta real e da primeira missão permanece pendente.
