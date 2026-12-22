# Shinobi Lab 2 com Teleporte local • Windows x64

Abra **ShinobiTP.exe** com dois cliques ou execute `python painel.py --teleporte`. Para entrar pelo painel completo use `.\ShinobiTP.exe --treino` e selecione **Teleporte local**. Esta compilação usa o personagem da aba **Treino local** do BNO Play para Windows 0.4.3. O controle funciona somente nesse ambiente local. Não aplica o script de Cheat Engine ao Naruto Online ou ao S889.

1. Escolha Vila, Floresta ou Campo. Clique no mapa para marcar um ponto laranja ou informe X e Y. Confirme com **Teleportar** ou Enter. O botão direito no mapa confirma imediatamente.
2. O marcador verde mostra a posição gravada. **Desfazer último TP** volta à posição anterior durante a sessão. **Recarregar** descarta a seleção atual e relê o perfil.
3. Se a aba de treino já estiver aberta no BNO Play, saia dela e volte para ler a posição gravada. O Play conserva uma cópia do personagem enquanto a aba está aberta. Se houver movimento externo entre a seleção e o salto, use **Recarregar**.

O perfil do BNO Play fica em `%APPDATA%\BetterNarutoOnline\treino.sqlite3`. O painel usa o primeiro personagem por ID, conforme a aba original. Se não existir, o primeiro movimento válido cria o perfil Treino. O banco de combate `lab.sqlite3` é independente. O TP não usa o argumento `--db` do simulador de combate.

O programa guarda uma cópia validada do perfil anterior ao último salto em `%APPDATA%\BetterNarutoOnline\backups-teleporte\antes-do-ultimo-tp.sqlite3`. Cada novo salto ou ação de desfazer substitui essa cópia. Para uma restauração completa, feche o BNO Play e o painel, guarde o banco atual e copie o backup para o caminho de `treino.sqlite3`. A posição também fica registrada no histórico do BNO.

Os limites de Vila (100 × 100), Floresta (200 × 150) e Campo (300 × 300) vêm de `MAPS` em `bno_play/world.py`, cópia do módulo `local-admin/world.py` do BNO. O eixo X cresce à direita e Y para baixo a partir de (0, 0). Os três terrenos vêm de `play/windows/assets`. A pasta `bno_play` inclui a licença original. Os IDs da aba Cenas do XLSX fornecido não têm uma relação demonstrada com esses três mapas ou posições X/Y.

### Compilação do TP

No Windows com Python 3.14.7, Tk e PyInstaller 6.22.3, execute na pasta dos fontes com o executável de destino fechado.

```powershell
python -m unittest discover -v
python -m PyInstaller --windowed --onefile --noupx --name ShinobiTP --icon (Resolve-Path .\shinobi.ico).Path --add-data ((Resolve-Path .\elenco.json).Path + ";.") --add-data ((Resolve-Path .\bno_play).Path + "\terrain-*.png;bno_play") --add-data ((Resolve-Path .\bno_play\LICENSE).Path + ";bno_play") --distpath . --workpath ..\build-tp\work --specpath ..\build-tp painel.py
```

A versão anterior do painel foi preservada em `..\Shinobi-antes-do-TP.zip` no workspace. Os executáveis anteriores não foram substituídos. Os testes do TP usam um perfil temporário. O teste de integração abriu o banco no código original de `bno.training.Training`, leu Floresta (156,25 e 68) e verificou o retorno de um passo ao sul no painel.

## Visualização da sessão

Abra o painel completo e escolha **Jogo ao vivo**. Esse modo exibe duas regiões da janela real do Naruto Online, com o nível, os atributos e o minimapa quando o personagem está no mapa. O painel usa [miniaturas do Windows](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/nf-dwmapi-dwmregisterthumbnail). Não grava imagens, edita memória do jogo ou envia comandos de rede.

1. Mantenha uma janela aberta do cliente instalado em `C:\Program Files (x86)\Naruto Online\Naruto Online.exe`. Se ela estiver minimizada, clique em **Voltar ao jogo**. A prévia tenta localizar a janela de novo.
2. Com o mapa visível, clique na imagem ampliada do minimapa. O painel tenta trazer o cliente à frente e posicionar o ponteiro na região correspondente. Confira o destino antes de clicar no próprio jogo. Nenhum clique é enviado automaticamente. Esta ação não teletransporta o personagem.
3. Use **Treino offline** para abrir a simulação. O botão **Jogo ao vivo** no menu lateral volta a mostrar a janela do cliente. Para abrir apenas o treino ao iniciar, execute `.\ShinobiSessao.exe --treino`. O executável anterior `ShinobiLab2.exe` continua abrindo apenas o treino.

As regiões visuais foram medidas na cena do Campo de Treinamento, com janela de 1360 × 728 na versão 3.4.7. Em batalha, no login ou com outros menus abertos, as regiões mostram o que estiver desenhado nesses locais. Zoom e escala diferentes podem mudar o enquadramento. O apontamento exige que as dimensões da imagem e da janela coincidam. Não há leitura numérica por OCR. As imagens não alimentam o SQLite.

## Evidência da sessão de 17/12/2026

O cliente aberto no S889 mostrou nível 22 e força 2.395. O banco do treino estava em nível 50. O teste com dois cliques normais no solo deslocou o personagem e o trouxe de volta à região da placa. O teste separado na prévia apontou o cursor sem caminhar. Foram conferidas as duas regiões no executável empacotado. Nenhum teleporte foi consumido ou nível do serviço foi alterado.

Nos arquivos ActionScript fornecidos em `bno-hack/out/include_src/scripts/serverProto`, `user/ProtoGetPlayerInfoResponse.as` contém um `ProtoPlayerInfo` que lê nível e XP da mensagem. `player/ProtoUseSceneTeleportResponse.as` inclui retorno, localização e informações de uso. `player/ProtoSceneTeleportTimesInfo.as` contém campos para usos gratuitos e itens. Isso documenta a participação do servidor nos fluxos descritos por esses arquivos. Não foi confirmada a correspondência exata dos SWFs com a sessão atual, nem o custo de uma viagem.

O botão **Aplicar seleção** escreve apenas no perfil de treino em `data/lab.sqlite3`, na pasta do executável. Os recursos abaixo não alteram a conta, as partidas ou as compras do Naruto Online.

## Uso no treino

- Em **Combate**, escolha **Treino completo** para liberar a arena, a loja e o teste, ativar os seis modificadores, recrutar todo o elenco local, concluir 10 etapas, registrar a medalha, preencher os três itens até 999 e vencer uma luta. Cada execução registra uma vitória e até 10 XP. Se houver combate ativo, o painel encerra esse combate. O treino mantém as moedas, o nível, a força e o dano configurado.
- Para testar os efeitos separadamente, desmarque **Vitória automática** e **Instakill**, clique em **Aplicar seleção** e inicie uma luta. O dano por golpe soma dano base e força. **God mode** impede dano à vida durante a luta. **Saúde infinita** mantém cheio o recurso de missão. Cada opção atua de forma independente.
- Em **Personagem**, edite nível de 1 a 999, vida máxima e saúde máxima de 1 a 1 bilhão e os demais valores de 0 a 1 bilhão. O XP é independente do nível. Use **Ctrl+S** antes de iniciar ações em outras abas.
- Em **Inventário**, o limite é 999 por item. Para comprar com a bolsa cheia, reduza a quantidade do item e salve. Compras gratuitas mantêm o saldo em ryos. Pergaminhos ilimitados permitem recrutar mesmo com saldo zero.
- Em **Ninjas e teste**, pesquise por ID ou por nome quando disponível. Um recrutamento individual consome um pergaminho, salvo quando ilimitado. O lote é gratuito. A medalha só pode ser recebida uma vez. Com 999 medalhas o treino completo contabiliza a recompensa dentro do limite.
- Em **Histórico**, crie ou restaure uma cópia. **F5** recarrega o perfil. O painel recusa uma edição se o estado tiver mudado em outra janela.

## Alcance da inspeção

Foram conferidos 96 arquivos em `C:\Program Files (x86)\Naruto Online`. O executável 3.4.7 tem dependências de .NET, CefSharp e Flash. Os hashes coincidiram com o inventário anterior. Não foram identificados um servidor local de partidas, um save editável da conta ou uma interface de edição de progressão nessa instalação. O painel anterior e este usam bancos próprios. O arquivo `verificacao.json` registra os hashes conferidos.

O catálogo contém os 797 IDs de entrada distintos de `Downloads\BNO\Elenco.csv` e três personagens de treino. Foram descartadas três linhas sem ID de entrada. Há 39 nomes associados por ID em `Personagens.csv`. São referências visuais, incluindo variantes e NPCs. A lista não comprova quem pode ser recrutado no serviço online. Os três itens, preços, efeitos e etapas são regras da simulação.

## Preservação e recuperação

O aplicativo cria uma cópia SQLite validada antes de cada alteração. Depois da confirmação, atualiza `data/lab.sqlite3.backups/atual.sqlite3`. Não apaga cópias datadas automaticamente. A confirmação de estado e histórico ocorre em uma única transação. O limite de aquisição da trava de escrita é de três tentativas. O painel registra falhas em `logs/painel.log` e a linha de comando em `logs/lab.log`.

Se o banco não puder ser validado ao abrir, o painel oferece recuperar o perfil em um novo arquivo. Verifica até três cópias, começando por `atual.sqlite3`. Uma falha ao atualizar essa cópia pode deixar a recuperação uma ou mais operações atrás. O arquivo original permanece no disco. O novo banco contém o estado recuperado e inicia outro histórico. Guarde o caminho exibido. Na abertura seguinte, escolha **Não** na pergunta de recuperação para selecionar um perfil já recuperado ou informe o caminho com `--db`.

## Ferramentas

### Servidor local persistente

`server.py` expõe as regras do treino em `127.0.0.1:8766`. Use um token próprio e o mesmo banco SQLite do painel. A API aceita `GET /state` e `POST /command` com cabeçalho `X-Local-Token`. O corpo JSON contém `command`, `key` e `value`. A confirmação de cada comando passa pelas mesmas transações, cópias de segurança e limites do painel.

```powershell
python server.py --token meu-token-local
curl.exe -H "X-Local-Token: meu-token-local" http://127.0.0.1:8766/state
curl.exe -X POST -H "X-Local-Token: meu-token-local" -H "Content-Type: application/json" -d '{"command":"flag","key":"infinite_health","value":true}' http://127.0.0.1:8766/command
curl.exe -X POST -H "X-Local-Token: meu-token-local" -H "Content-Type: application/json" -d '{"command":"mission","value":10}' http://127.0.0.1:8766/command
```

A saúde de missão começa em `300/300`. `mission` consome saúde, salvo quando `infinite_health` está ativo. `god` protege somente a vida de combate. Perfis antigos recebem os campos de saúde na leitura e passam a gravá-los na próxima alteração. Esta API usa o estado local do laboratório e não se conecta ao S889.

O ZIP não inclui bancos ou logs de uso. Extraia em uma pasta própria. A primeira execução nessa pasta cria um perfil vazio. Para repetir o treino, use o botão **Treino completo**.

Com Python 3.14 e Tk, na pasta do programa, os comandos abaixo executam os testes, listam o catálogo, fazem um treino em banco separado e recuperam uma cópia.

```powershell
python -m unittest discover -v
python lab.py catalog
python lab.py --db data\exemplo.sqlite3 init
python lab.py --db data\exemplo.sqlite3 complete
python lab.py --db data\exemplo.sqlite3 recover
```

Para recompilar com PyInstaller 6.22.3, feche o executável de destino e execute o comando abaixo.

```powershell
python -m PyInstaller --onefile --windowed --noupx --name ShinobiSessao --icon (Resolve-Path .\shinobi.ico).Path --add-data ((Resolve-Path .\elenco.json).Path + ";.") --distpath . --workpath ..\build-sessao\work --specpath ..\build-sessao painel.py
```

Os 31 testes em `testes-sessao.txt` cobrem as regras locais, os controles Tk, a persistência, limites, falhas simuladas e quatro casos da visualização. Os erros registrados nos casos de falha são deliberados. Minimização e troca de processo foram simuladas nos testes. Os testes de interação usam o código-fonte e simulam as respostas aos diálogos.

Na máquina de desenvolvimento, o backup anterior à integração está em `..\ShinobiLab2-antes-da-sessao.zip`. Para recuperar os fontes anteriores, feche o painel e extraia o backup em outra pasta. Preserve o perfil mais recente se ele tiver sido editado depois da cópia. O ZIP de distribuição não inclui perfis, imagens de sessão ou logs de uso.
