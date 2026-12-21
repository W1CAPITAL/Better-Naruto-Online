# S1 Luna para Windows

**Ecos da Brasa** é a nova aventura 3D de ação do S1. Abra no navegador com teclado e mouse. A conta do S1 funciona nos dois jogos, com sessões separadas. [Jogar Ecos da Brasa](https://luna-s1.corporacaow1capital.workers.dev/ecos/)

**[Baixar o instalador 1.5.2 para Windows x64](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/luna-s1-v1.5.2/Instalar-Luna-S1-BNO.exe)** · [Arquivos e SHA-256](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/tag/luna-s1-v1.5.2)

Em **Benefícios**, abra **Pacote de 7 dias** para conferir o calendário e **Expedições** para organizar as atividades automáticas. Na Floresta do País do Fogo, o Grupo da Brasa mostra a fase, a postura e o turno de impacto. O alvo marcado indica quem precisa de proteção.

Abra o instalador, mantenha a pré-carga marcada se tiver espaço e confirme o assistente oficial do cliente brasileiro quando solicitado. Depois abra **S1 Luna.exe** e crie uma conta individual. Para conversar com amigos, entrem no S1 e usem o canal Mundo. Não é preciso abrir portas no roteador ou manter a máquina de quem criou o projeto ligada.

O S1 Luna é uma versão de testes. Cada jogador executa o cliente e o adaptador de protocolo em Python. O Worker do S1 calcula atributos dos adversários, registra as lutas online e confere o resultado antes do pagamento. O serviço online compartilha contas, progresso, presença na cena e chat. As regras de exploração e evolução ainda rodam no computador do jogador. Na atividade Dupla, o servidor calcula os turnos dos dois participantes. A simulação integral do mundo e PvP entre contas seguem pendentes.

Consulte também [Continuidade e testes no Codex Cloud](RETOMAR.md).

## Encontre outros jogadores

Use `/online` no chat para consultar as outras conexões do S1 e saber em qual mapa cada jogador está. Use `/jogadores` para incluir os personagens desconectados. As listas excluem seu próprio personagem e mostram até oito nomes por página. Use `/jogadores 2` para ver a página seguinte.

Os rankings de força, nível e quantidade de ninjas consultam todos os personagens salvos. Uma conta antiga ainda sem força publicada aparece com zero até entrar na versão atual. Use `/privado Nome|mensagem` para conversar. Salvar um contato na lista do personagem não cria amizade recíproca.

## Enfrente o Guardião com um amigo

1. Entrem com duas contas distintas na mesma área do mapa aberto. Pelo chat, envie `/dupla NomeDoAmigo`. O convidado tem 60 segundos para escrever `/dupla aceitar`.
2. No canal Sistema, acompanhem o alvo, a vida e o vigor. Cada um escolhe uma ação. O servidor calcula a rodada quando recebe as duas escolhas.
3. Use `/dupla atacar` para recuperar dois pontos de vigor ou `/dupla tecnica` para gastar dois e derrubar a postura. Contra o corte, tente `/dupla aparar`. Contra a onda, use `/dupla esquivar`. Para cobrir seu aliado, use `/dupla proteger`. Cada defesa custa um ponto.
4. Com a postura em zero, use `/dupla executar`. Abaixo de 40% de vida, o Guardião usa ondas sucessivas. A dupla vence se derrotá-lo em até dez rodadas com ambos vivos.
5. Use `/dupla status` para consultar o turno e `/dupla sair` para encerrar. Sair da área, perder a conexão ou ficar três minutos sem jogar encerra a partida. O encontro utiliza mensagens privadas do sistema, sem arena animada, consumo de itens ou prêmio de inventário.

## Instalação

Para uma instalação nova de **S1 Luna 1.5.2 com BNO R8.8 e Kaguya 1.06**, abra **Instalar-Luna-S1-BNO.exe**, confirme a pasta do cliente BR ou deixe o campo vazio para obter o instalador oficial e clique em **Instalar**. O destino padrão é `%LOCALAPPDATA%/S1Luna/Jogo`. Use **S1 Luna.exe** na Área de Trabalho ou **Jogar Luna.exe** na pasta escolhida. O assistente reaproveita Python 3.11 ou posterior com Tcl/Tk, ou instala a cópia de Python 3.14.11 x64 incluída no perfil do usuário.

O pacote inclui o índice `resource.cfg` verificado. O assistente copia somente os arquivos de execução necessários do cliente BR, nunca os dados de conta. Usa HTTPS para baixar os catálogos iniciais de cdnnaruto-pt.oasgames.com. Com `.luna-downloads` presente, outros recursos do índice são baixados durante o jogo e guardados em `cdn_full`. Por padrão o assistente oferece obter o restante da biblioteca em segundo plano ao jogar (cerca de 8 GB). O download é retomado na próxima sessão e pausa se restarem menos de 2 GB mais a margem de um arquivo. A primeira visita a uma cena pode demorar. É preciso internet e a disponibilidade dos serviços externos. Não é uma cópia offline do acervo. O mesmo S1 agora inclui benefícios e catálogo de versões.

O serviço S1 na Cloudflare independe do computador de qualquer jogador. Nos modos tradicionais, cada instalação ainda resolve os golpes e parte da progressão e envia as vidas finais ao S1. Contas, presença, chat e guildas usam a mesma instância online. O Teste Shinobi em grupo usa adversários e aliados simulados localmente.

1. Instale Python 3.11 ou posterior com Tcl/Tk e o comando `python` no PATH. O host usa o compilador x86 do .NET Framework 4. Os testes foram feitos no Windows com Python 3.14 e Node 24 para o Worker.
2. Use o cliente BR e recursos que você tem autorização para usar. Escolha uma pasta gravável e separada da instalação original.
3. Extraia o ZIP, abra a pasta `luna` e execute **INSTALAR-LUNA.cmd**. A instalação verifica o índice, a entrada e as dependências principais. Ela recusa substituir outra instalação. Para verificar um Luna já instalado, execute `python offline-bootstrap\\run.py --check` na pasta dele.
4. Na pasta instalada, execute **Jogar Luna.exe** (ou **JOGAR-LUNA-ONLINE.cmd** se a compilação falhar), escolha **Criar conta**, preencha usuário, senha, confirmação, personagem e classe. Use uma senha exclusiva de 12 a 128 caracteres. Para voltar ao mesmo personagem, escolha **Entrar**. Uma nova sessão substitui a anterior. Feche o cliente antes de mudar de computador. Não há recuperação de senha nesta versão.
5. Para jogar localmente com outro perfil, use **PREPARAR-LUNA.cmd** na primeira vez e **ABRIR-CLIENTE-LOCAL.cmd** nas próximas. Feche a janela anterior antes de alternar.

O runtime compatível requer CefSharp, libcef, CefSharp.BrowserSubprocess.exe, Plugins/pepflashplayer32.dll e Naruto Online.exe.config. Use uma cópia isolada e fontes de confiança. Mantenha os serviços de 127.0.0.1 restritos a este computador.

## Imagem no Windows

O jogo abre em tela cheia, sem captura nem ampliador externo. **Esc** volta à janela e **F11** alterna os modos sem reiniciar a sessão. O cliente usa a resolução em vigor no Windows, inclusive 3840 × 2160 quando configurada. Isso não acrescenta detalhes a sprites de resolução menor. A frequência do monitor não é a taxa do motor: a entrada e o núcleo do Flash indicam 24 FPS. O cliente não acelera o relógio de animação nem interpola quadros.

A biblioteca `offline-bootstrap/BNO.pack` vem no instalador. As imagens, músicas e poses compatíveis são carregadas diretamente, sem o executável do BNO. Os demais recursos vêm do índice do Luna. A biblioteca não concede vestes ou personagens à conta, nem altera o histórico de missões. Um visual personalizado já selecionado tem prioridade. Se uma animação não tiver sequência e dimensões compatíveis, o cliente preserva a animação correspondente do S1.

O catálogo do S1 entrega 13 grades BNO completas (1.359 blocos), conferidas por tamanho, SHA-256, posição e grade do cliente. Um mapa incompatível fica com o terreno original inteiro, sem ampliar o minimapa. Nos SWFs de personagens, o servidor local troca imagens incorporadas compatíveis mantendo a sequência de ações e os tamanhos. A biblioteca contém 673 conjuntos de poses, 58 faixas e 30 vídeos. Isso não significa que toda cena de vídeo já tenha um gatilho no jogo.

Para compilar no Windows, coloque o índice verificado na raiz do projeto ou na pasta desta documentação e use `python -B bno_pack.py "BNO-Windows-R8.8-Completo.zip" "C:\Acervos\Naruto Online Morningstar Kaguya v1.06"` com o [arquivo de origem R8.8](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/tag/windows-r8.8) e o diretório de mídia autorizado. Somente imagens, áudio e vídeo mapeados em `kaguya_pack.py` entram do segundo acervo. Depois execute `python package.py` e `python build_setup.py Luna-S1.zip Instalar-Luna-S1-BNO.exe`. Os avisos de licença do BNO estão em `notices/` na biblioteca.

## Salão de benefícios e loja

No mapa, há atalhos recolhíveis sob o retrato para Benefícios, Loja da guilda e Técnicas. Eles desaparecem durante o combate. O menu nativo também é atualizado no arquivo de inicialização `flash/archives/item1.pkg`. Todos esses ajustes são feitos nos dados entregues à janela do jogo, preservando o pacote original em disco.

No mapa, fora de combate, **F9** abre o salão do S1 online. O jogador pode resgatar 150 cupons do launcher uma vez por perfil. O calendário repete a cada sete dias resgatados (10, 15, 20, 25, 30, 40 e 75 cupons). O contador avança por resgate, não por dia consecutivo. A virada diária ocorre às 00:00 UTC. As tarefas são vencer PvE, concluir fase ou missão, vencer dois inimigos de campo e completar o desafio de três vitórias. Os objetivos são informados pelo progresso salvo localmente; não há simulação antifraude dos combates na nuvem.

Os botões do HUD de benefícios e de loja da guilda chamam o mesmo painel dentro da janela do jogo. **F9** abre Benefícios e **F10** abre Mercado. A aba Guilda tem 15 itens por cupons, com quantidade, preço total e confirmação. O servidor verifica filiação, preço e saldo na aplicação do recibo. Limite de 99 unidades na guilda, respeitando espaço e saldo. A aba Técnicas equipa os cinco espaços do main ou da Zero Four fora da batalha. A partir do nível 3, use **Jardim** na barra inferior para entrar na cena do jogo. Regue a árvore e escolha um prêmio por dia. O banho compartilha o intervalo de seis horas com Jardim Termal.

Cada perfil recebe quatro conjuntos de cinco peças básicas sem depender do resgate. O **Prêmio inicial** em Eventos Limitados inclui Itachi [Oriental], 200 Pacotes de Força, 40 fragmentos, 20 pergaminhos e 40 refinos. O resgate é único, inclusive para quem recebeu uma versão anterior do pacote.

Em **Trocar classe → Zero Four → Vestes**, selecione e salve o traje. O traje de banho e o yukata têm poses próprias no mapa e usam os movimentos de combate da roupa padrão. Se a janela conservar o visual antigo, recarregue com F8 fora da fase.

Antes de publicar um Worker novo sobre um S1 existente, aplique `cloudflare/hall.sql`, `cloudflare/battles.sql` e `cloudflare/vigilia.sql` ao D1 após o esquema principal e as migrações existentes. Não reinicialize as contas. O Worker usa `POST /v1/hall` e `POST /v1/vigilia` autenticados e `GET /v1/updates` público, com cache de até cinco minutos. Execute os testes com `node --test cloudflare/test-worker.mjs` no Node 24.

O cliente 1.5.2 consulta `GET /v1/content` no login para obter as grades, diálogos, menus, preços e parâmetros de combate. Os arquivos de terreno vêm de uma revisão fixa do GitHub. O catálogo não injeta código arbitrário. Clientes sem esse protocolo precisam de uma primeira migração, inclusive o rascunho 1.4.0 que não aceita ICO e JPG. O launcher online consulta a Cloudflare e usa o GitHub Releases como segunda fonte se o catálogo falhar. Somente releases estáveis `luna-s1-vX.Y.Z` com `Luna-S1.zip` e `Instalar-Luna-S1-BNO.exe` são oferecidas. O usuário confirma a atualização. O launcher valida o tamanho e o SHA-256 do ZIP no GitHub, troca os arquivos de jogo e preserva os perfis, o runtime e o cache. O atualizador não modifica o executável da Área de Trabalho ou o próprio Python. Versões anteriores não consultam o catálogo: siga a migração manual abaixo.

## Conta, progresso e chat

O atalho online acessa `https://luna-s1.corporacaow1capital.workers.dev`. O cliente deriva as chaves da senha com scrypt e envia o material de autenticação por HTTPS. A sessão dura até 12 horas. O servidor armazena o progresso, inclusive personagem, coordenadas, equipe e inventário. O save tem assinatura e revisão para detectar alterações e gravações concorrentes. O serviço confere os saldos de lingotes e cupons no D1. Contas novas começam com zero nas duas moedas.

A sincronização verifica mudanças a cada minuto e ao fechar a janela. Depois de três falhas seguidas no envio, o processo de sincronização pausa e tenta gravar ao encerrar. Antes de reabrir após uma falha, preserve `offline-bootstrap/data/profiles`, onde fica a cópia SQLite de cada sessão. O último minuto pode não ter sido enviado se o programa foi interrompido. A próxima entrada recupera o save confirmado no servidor. Faça cópias de segurança com o jogo fechado. Mantenha toda a pasta `data` privada.

Jogadores na mesma cena veem nome, classe, nível e posição. O mapa usa posições via WebSocket, limita os envios de movimento a uma atualização a cada 400 ms e descarta dados antigos. A consulta HTTP de contingência ocorre aproximadamente a cada 25 segundos. O limite interno de 8.000 atualizações de presença por dia UTC é compartilhado. Consultas de conta, chat e outras operações também usam a cota do provedor. A disponibilidade gratuita depende do uso.

## Conversas e guildas

O **Mundo** alcança os jogadores conectados ao S1 com chat ativo. **Atual** restringe a entrega à mesma cena. Use **Guilda** ou `/g mensagem` para os membros online. Em **Privado**, escolha o destinatário ou digite `/privado Nome | mensagem`. São até 180 caracteres de texto simples e dois segundos de intervalo. O servidor repassa o texto e não mantém um histórico. Mensagens durante desconexões não são recuperadas. Atualize os clientes antigos para receber o novo chat.

A lista de até 100 mensagens fica em `%LOCALAPPDATA%\S1Luna\Chat` em um arquivo `chat-cache.json` por perfil. Ao entrar, o cliente pode reapresentar as últimas 20. Digite `/limpar` para apagar o cache desse usuário. Reabra o jogo para retirar as linhas que o Flash já desenhou. A limpeza vale só para o computador em que foi feita.

A criação é grátis. A entrada nas guildas é direta. A liderança altera cargos, aviso e nome, remove membros e pode transferir a liderança. O nível da guilda determina a capacidade e limita as melhorias. Use os comandos no chat para acessar as ações mesmo se os botões do cliente estiverem ocultos.

| Comando | Efeito |
|---|---|
| `/guilda`, `/guildas` | Consulte sua guilda ou veja as primeiras guildas do servidor. |
| `/criar Nome`, `/entrar ID` | Crie ou entre em uma guilda. |
| `/doar 1000`, `/upar` | Cada 100 ryos geram 1 ponto e 1 fundo. A liderança paga 100 fundos por nível atual. |
| `/giro` | O primeiro giro do dia é grátis. Os seguintes consomem 10 pontos. |
| `/transporte` | Inicie uma rota de 120 s. Repita depois do prazo para entregar. A recompensa é de 80 pontos ou 50 se ocorrer saque. |
| `/saque`, `/saque ID` | Liste as rotas de outras guildas e desafie uma escolta. Apenas a primeira vitória confirmada antes do prazo recebe 30 pontos. |

O limite é de três transportes e três saques bem-sucedidos por dia UTC. As rotas são compartilhadas no S1. O combate ocorre contra uma equipe local de escolta. Não há duelo simultâneo entre os dois jogadores. Guerras, feras, convites, pedidos de ajuda de escolta e demais eventos coletivos ainda estão incompletos.

## Atualizar uma instalação anterior

Feche o jogo e aguarde a sincronização. Faça uma cópia de segurança da pasta instalada. Extraia o ZIP em outra pasta. Copie o arquivo `BNO.pack`, os arquivos de código (inclusive novos) e todas as imagens PNG, JPG e o ícone ICO de `luna/offline-bootstrap` para `offline-bootstrap` da instalação, substituindo somente arquivos com o mesmo nome. Faça o mesmo com os três atalhos de jogo e preparação na raiz. Preserve a pasta `data` inteira, os recursos e o runtime. Na pasta do jogo execute `python offline-bootstrap/run.py --check` e depois `python offline-bootstrap/build_launcher.py`. Abra **Jogar Luna.exe**. Para compilar **S1 Luna.exe** diretamente na Área de Trabalho, execute `python offline-bootstrap/build_launcher.py --desktop`. O executável aponta para a instalação atual.

## Criador por clã

O criador abre após cadastrar o personagem. Na próxima entrada, marque **Escolher clã e habilidades ao entrar** ou abra **Personagem → Trocar classe**. Sua classe atual aparece no alto. Termine de editar antes de mudar a classe. Cada classe permite salvar até 12 variações. Os perfis compartilham os itens e a experiência da conta. **Usar padrão** restaura os talentos da classe e o visual básico. Fechar a janela ou cancelar mantém a escolha anterior.

Escolha uma esotérica, um ataque comum, uma perseguição e até duas passivas. Há 21 grupos na configuração inicial. O grupo Uzumaki inclui os seis caminhos de Pain como regra local. As versões de descoberta estão identificadas e duas versões da mesma passiva não podem ocupar os dois espaços. O catálogo inclui ninjas cujos fragmentos aparecem em algum baú do Luna, mesmo se o personagem ainda não tiver nível para abrir esse baú. Cada habilidade vem da lista do ninja correspondente. O criador rejeita habilidades repetidas ou de outro clã. As escolhas de nível superior ficam salvas até o desbloqueio.

Os cinco originais começam inteiros. O sexto retrato seleciona **Zero Four**. Clique em **+** para criar uma variação com nome próprio. Salve antes de mudar de perfil. A Zero Four tem traje próprio no retrato e 41 poses distribuídas entre mapa e combate. As animações reutilizam poses nas sequências da classe. No mapa, a Zero Four aceita apenas seu visual padrão, traje de banho e yukata de verão. A toalha é exclusiva do onsen. O traje de banho e o yukata têm 16 poses de combate próprias cada um. Recursos de personagem que o cliente já carregou podem exigir nova entrada. Outros personagens com o mesmo identificador de modelo podem compartilhar a aparência neste cliente.

Na aba **Equipe**, arraste peças do mesmo tipo entre os ninjas, escolha invocações ou redistribua equipamentos na ordem de ação. Clique em **Salvar personagem** para confirmar.

Na aba **Aparência**, personalize cabelo, rosto, porte, pele, olhos e roupa no retrato. O retrato muda na próxima leitura das imagens do personagem. Se necessário, feche e reabra o jogo. Os modelos animados do mapa têm visuais próprios. Clique num retrato para conferir o gênero e o visual do mapa. A classe de combate é independente. Na aba Vestes, a peça aparece como miniatura e a roupa completa é aplicada no mapa. Use a busca para filtrar por ninja, nome ou descrição. Passe o mouse na técnica para consultar o texto original. A linha **Luna** explica o efeito da simulação.

O PvE do Luna usa o chakra e a recarga da esotérica. A perseguição segue o golpe especial se o alvo sobreviver. Cada passiva liberada acrescenta 10% dos atributos básicos do ninja de origem, com arredondamento para baixo. São regras locais simplificadas. O modelo do main executa os movimentos básicos de sua própria classe. Os efeitos específicos do texto do catálogo ainda não são reproduzidos integralmente. Se uma ação não for confirmada por 45 segundos, o servidor encerra o encontro sem conceder vitória na próxima verificação. O registro local guarda o ID da técnica e o movimento enviado. Na escola, ao reabrir a conversa interrompida, o servidor pode solicitar a luta pendente diretamente.

## Jogabilidade

### Chefes e vigor

Os chefes de campo e os chefes de cada quinto andar do Teste Shinobi marcam um ninja nas rodadas ímpares. O golpe pesado substitui o primeiro ataque comum do chefe na rodada seguinte. Na fase inicial ele prioriza quem está na sua linha. A partir de metade da vida, na próxima marcação ele caça quem tem a menor porcentagem de vida. O golpe passa de 175% para 225% do dano comum.

Para controlar a reação, desligue **Auto** antes de usar uma esotérica. Com Auto ligado, a equipe tenta aparar primeiro. O grupo começa com três pontos de vigor e recupera um a cada nova marcação, até três. O custo normal de chakra continua valendo.

- Acerte o chefe com a esotérica para aparar por dois pontos. A esotérica ganha 50% de dano e a equipe evita o golpe marcado.
- Acerte um dos acompanhantes para esquivar por um ponto. A equipe evita o golpe, sem o bônus de dano.
- Uma cura ou um acerto sem dano preserva o vigor. Só vale uma reação por marcação. As outras técnicas do chefe continuam perigosas.

### Caças de campo

Cada vitória no mapa acumula um adicional de 10% a 50% dos ryos da luta, conforme a sequência. Use **Voltar à Aldeia da Folha** ou tome um banho disponível no **Onsen** para guardar o adicional. Após derrota ou recuo, vença uma caça na região da queda antes de perder outra vez. O bônus fica disponível para recuperação mesmo depois de sair e entrar na conta. A carteira e o prêmio normal da luta ficam intactos.

Com o modo livre do S1, o catálogo inclui 167 fases de história e 120 de elite. As fases adicionais usam encontros diretos com o alvo ou a forma de combate compatível, não uma reconstrução de todos os roteiros. Na fase Carne Deliciosa, aproxime-se de três coelhos. A lista de fases não concede vitórias, não inclui automaticamente toda missão secundária e não substitui a validação das cenas no Flash. Sem modo livre continuam as cinco fases de história e seis de elite iniciais. F8 recarrega a interface.

A primeira Genin e a primeira Chunin são gratuitas. Renovações após o vencimento custam 500 e 1.500 cupons, respectivamente. A Jounin custa 1.500 lingotes e inclui 3.600 cupons na primeira ativação. Cada medalha dura 30 dias. O benefício de maior nível ativo aumenta atributos e a experiência de combate nas fases. A ativação concede um companheiro na reserva uma vez por perfil.

Os baús de cartas têm uma tentativa individual gratuita por intervalo do catálogo. O sorteio de dez exige os pergaminhos do baú. Cada sorteio de ninja dá um fragmento e tem 5% de chance de tentar recrutar o ninja correspondente, desde que haja uma forma compatível, uma vaga e o ninja não esteja no elenco. Os dois primeiros blocos de fases, cinco da história e seis de elite, dão um ninja compatível da respectiva lista se houver algum ainda não recrutado. Essas entregas vão para a reserva. Os 19 itens da loja aceitam cupons ou lingotes pelo mesmo preço numérico. O servidor recusa uma compra sem saldo ou que ultrapasse 999 unidades. As cartas válidas têm a mesma chance no Luna. O Teste de Sobrevivência usa cinco etapas diárias e baús de runas, com renovação à meia-noite UTC. No teste comum, cada baú dá 10 runas. No de elite, 20. O fortalecimento custa 100 ryos por nível. Na regra local de refino manual, cada nível consome um selo básico, médio a partir do quinto ou avançado a partir do oitavo. O máximo é dez. O polimento consome um selo e uma proteção por atributo travado. Cada peça aceita uma magatama de nível um de cada atributo. As melhorias acompanham a peça ao trocar de ninja.

Em **Talentos**, o personagem personalizado tem até quatro alternativas por linha do clã. O criador mostra a lista completa. Em **Escolha a ajuda**, selecione um dos ajudantes para receber os bônus iniciais.

O Teste Shinobi individual começa no primeiro andar. Ao vencer, o jogador recebe experiência, ryos e uma magatama se houver espaço na pilha. Há um reinício manual por dia UTC. Nos múltiplos de cinco, a equipe do andar dá lugar a um dos sete chefes em rotação. Esses adversários também podem aparecer ao desafiar um inimigo do mapa. Os encontros de campo dão materiais. Os chefes também dão três fragmentos até o limite da pilha, com 10% de chance de tentar recrutar o próprio chefe e 25% de chance de obter uma peça fortalecida se houver espaço. Por dia UTC, a primeira vitória comum de campo rende cinco cupons e a primeira vitória contra cada chefe rende 25 cupons e cinco lingotes.

Até cinco patrulheiros automáticos podem aparecer na cena. Cada um tem nome, clã, formação e progresso gravados localmente. Fazem disputas de campo e desafios individuais. Não têm conta online e não escrevem no chat.

O servidor online mantém conta, carteira, presença e chat. As batalhas PvE rodam localmente. Esta versão cobre parte das fases, lojas, eventos e invocações. Os painéis de equipamento, táticas, ninjas e invocações podem apresentar falhas. Ainda há funções sem implementação e a sequência de diálogos precisa de validação adicional no cliente.

## Diagnóstico e testes

Com o cliente aberto, consulte [o monitor local](http://127.0.0.1:8767/status) ou `offline-bootstrap/diagnostico.json`. Ele correlaciona solicitações, respostas lentas, comandos desconhecidos, recusas e arquivos ausentes. A leitura de exceções do Flash depende dos marcadores disponíveis na instalação. As cópias instrumentadas do cliente ficam fora do pacote.

```powershell
python -m unittest discover -s offline-bootstrap -q
node --test cloudflare/test-worker.mjs
```

Os testes Python usam os recursos locais do jogador e perfis temporários. O teste do Worker usa SQLite em memória.

## Hospedar outra instância

Na pasta `cloudflare`, faça login com `npx wrangler@4 login`, crie o D1 com `npx wrangler@4 d1 create luna-s1` e copie `wrangler.example.jsonc` para `wrangler.jsonc`. Preencha o identificador do novo D1 no arquivo privado. Verifique o plano da conta antes do deploy. Use um nome exclusivo se já houver outro serviço nessa conta.

```powershell
npx wrangler@4 d1 execute luna-s1 --local --file schema.sql
npx wrangler@4 d1 execute luna-s1 --remote --file schema.sql
npx wrangler@4 deploy
```

Use a origem HTTPS retornada em `python offline-bootstrap\run.py --monitor --luna-url https://seu-worker.example`. Mantenha o arquivo de configuração real, senhas e tokens fora do Git.

## Funções no jogo

A barra da janela tem só **Limpar chat**. Crie ou entre em uma guilda pelo ícone **Guilda** na barra do jogo. A criação é gratuita. Se o formulário não abrir, digite `/criar Nome da guilda` no chat.

Use **Teste Shinobi → Grupo** para desafiar equipes simuladas. O progresso de grupo usa os 40 andares do catálogo correspondente. Há uma equipe especial a cada cinco andares. `/aliados nome` pesquisa aliados do acervo de treino e `/grupo ID ID ID` inicia o combate com até três aliados temporários. A simulação de grupo ocorre no seu computador.

O Vendedor usa ryos e cupons. O Comerciante usa ryos e lingotes. Os dois mudam as ofertas a cada hora, com preços fixos por produto e limites por raridade. O chat do jogo aceita `/loja` e `/comprar ID quantidade`. Confira o produto e a moeda antes de confirmar.

A Zero Four não pode equipar vestes dos outros modelos. Na última passiva do criador, escolha **Trocar por Perseguição II** para usar duas perseguições diferentes.

O combate aceita até dez rodadas. A vitória exige derrotar todos os adversários. Ao arrastar um ninja para a reserva, suas peças são redistribuídas e o restante vai para a mochila. Alterações de nível, refino e magatamas acompanham a peça.

No Teste de Sobrevivência, as prévias mostram a equipe completa. Runas de treino crescem com nível, dificuldade e baú. Os baús de 3 e 6 pontos incluem Pergaminhos de Selamento. O último baú do Elite também dá um Pergaminho Extremo para o modo Máxima, liberado a partir do nível 60. Orochimaru e Kabuto lideram dois encontros no entorno da base. Os rankings e os membros de guildas usam as funções disponíveis do Luna.

O selo bloqueia a esotérica enquanto durar. O controle impede a ação. A queimadura reduz a vida na virada de rodada. O Luna aplica esses efeitos nas técnicas que têm regras próprias implementadas.
