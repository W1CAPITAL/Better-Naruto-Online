# S1 Luna para Windows

O S1 Luna é uma versão de testes. Cada jogador executa o cliente e um servidor local em Python. O serviço online compartilha contas, progresso, presença na cena e chat. As regras de exploração e evolução ainda rodam no computador do jogador. O serviço não tem PvP, combate em grupo ou um mundo inteiro simulado na nuvem.

## Instalação

1. Instale Python 3.11 ou posterior com Tcl/Tk e o comando `python` no PATH. O host usa o compilador x86 do .NET Framework 4. Os testes foram feitos no Windows com Python 3.14 e Node 24 para o Worker.
2. Prepare uma pasta gravável e separada da instalação original, com uma cópia dos recursos compatíveis que você tem autorização para usar. Coloque nela `resource.cfg` da build `PT_NarutoAlpha9.44Build300`, `cdn_full` com suas subpastas de versões e `NarutoOnline_Game`. O pacote do Luna inclui somente código e instruções. Cada jogador fornece seus próprios arquivos do cliente.
3. Extraia o ZIP, abra a pasta `luna` e execute **INSTALAR-LUNA.cmd**. Selecione a pasta que contém os três itens. A instalação verifica o índice, a entrada e as dependências principais. Ela recusa substituir uma instalação existente. Para verificar um Luna já instalado, execute `python offline-bootstrap\\run.py --check` na pasta dele.
4. Na pasta instalada, execute **JOGAR-LUNA-ONLINE.cmd**, escolha **Criar conta**, preencha usuário, senha, confirmação, personagem e classe. Use uma senha exclusiva de 12 a 128 caracteres. Para voltar ao mesmo personagem, escolha **Entrar**. Uma nova sessão substitui a anterior. Feche o cliente antes de mudar de computador. Não há recuperação de senha nesta versão.
5. Para jogar localmente com outro perfil, use **PREPARAR-LUNA.cmd** na primeira vez e **ABRIR-CLIENTE-LOCAL.cmd** nas próximas. Feche a janela anterior antes de alternar.

O runtime compatível requer CefSharp, libcef, CefSharp.BrowserSubprocess.exe, Plugins/pepflashplayer32.dll e Naruto Online.exe.config. Use uma cópia isolada e fontes de confiança. Mantenha os serviços de 127.0.0.1 restritos a este computador.

## Conta, progresso e chat

O atalho online acessa `https://luna-s1.corporacaow1capital.workers.dev`. O cliente deriva as chaves da senha com scrypt e envia o material de autenticação por HTTPS. A sessão dura até 12 horas. O servidor armazena o progresso, inclusive personagem, coordenadas, equipe e inventário. O save tem assinatura e revisão para detectar alterações e gravações concorrentes. O serviço confere os saldos de lingotes e cupons no D1. Contas novas começam com zero nas duas moedas.

A sincronização verifica mudanças a cada minuto e ao fechar a janela. Depois de três falhas seguidas no envio, o processo de sincronização pausa e tenta gravar ao encerrar. Antes de reabrir após uma falha, preserve `offline-bootstrap/data/profiles`, onde fica a cópia SQLite de cada sessão. O último minuto pode não ter sido enviado se o programa foi interrompido. A próxima entrada recupera o save confirmado no servidor. Faça cópias de segurança com o jogo fechado. Mantenha toda a pasta `data` privada.

Jogadores na mesma cena veem nome, classe, nível e posição. A presença é atualizada aproximadamente a cada 25 segundos de atividade e expira após 40 segundos. O limite interno de 8.000 atualizações de presença por dia UTC é compartilhado. Consultas de conta, chat e outras operações também usam a cota do provedor. A disponibilidade gratuita depende do uso.

No chat do jogo, use **Mundo** para todo o S1 ou **Atual** para a sua cena. Envie texto simples de até 180 caracteres com dois segundos de intervalo. O cliente consulta o chat a cada oito segundos e mostra as mensagens quando há atividade do jogo. Ao entrar, podem aparecer até 20 mensagens dos últimos 15 minutos. A limpeza horária remove mensagens com mais de uma hora. Não publique dados pessoais.

## Atualizar uma instalação anterior

Feche o jogo e aguarde a sincronização. Faça uma cópia de segurança da pasta instalada. Extraia o ZIP em outra pasta. Copie os arquivos de código de `luna/offline-bootstrap` para `offline-bootstrap` da instalação, substituindo somente arquivos com o mesmo nome. Faça o mesmo com os três atalhos de jogo e preparação na raiz. Preserve a pasta `data` inteira, os recursos e o runtime. Execute `python offline-bootstrap\run.py --check` antes de abrir o atalho online.

## Criador por clã

O criador abre após cadastrar o personagem. Na próxima entrada, marque **Escolher clã e habilidades ao entrar** ou abra **Personagem → Trocar classe**. Sua classe atual aparece no alto. Termine de editar antes de mudar a classe. O servidor salva uma combinação por classe no mesmo personagem. **Usar padrão** restaura os talentos da classe e o visual básico. Fechar a janela ou cancelar mantém a escolha anterior.

Escolha uma esotérica, um ataque comum, uma perseguição e até duas passivas. Há 21 grupos na configuração inicial. O grupo Uzumaki inclui os seis caminhos de Pain como regra local. As versões de descoberta estão identificadas e duas versões da mesma passiva não podem ocupar os dois espaços. O catálogo inclui ninjas cujos fragmentos aparecem em algum baú do Luna, mesmo se o personagem ainda não tiver nível para abrir esse baú. Cada habilidade vem da lista do ninja correspondente. O criador rejeita habilidades repetidas ou de outro clã. As escolhas de nível superior ficam salvas até o desbloqueio.

Clique num retrato para conferir o gênero e o visual do mapa. A classe de combate é independente. Na aba Vestes, a peça aparece como miniatura e a roupa completa é aplicada no mapa. Use a busca para filtrar por ninja, nome ou descrição. Passe o mouse na técnica para consultar o texto original. A linha **Luna** explica o efeito da simulação.

O PvE do Luna usa o chakra e a recarga da esotérica. A perseguição segue o golpe especial se o alvo sobreviver. Cada passiva liberada acrescenta 10% dos atributos básicos do ninja de origem, com arredondamento para baixo. São regras locais simplificadas. O modelo do main executa os movimentos básicos de sua própria classe. Os efeitos específicos do texto do catálogo ainda não são reproduzidos integralmente. Se uma ação não for confirmada por 45 segundos, o servidor encerra o encontro sem conceder vitória na próxima verificação. O registro local guarda o ID da técnica e o movimento enviado. Na escola, ao reabrir a conversa interrompida, o servidor pode solicitar a luta pendente diretamente.

## Jogabilidade

A rota inicial contém entregas, exploração e cinco fases de história. O menu Fases também oferece seis de elite. As batalhas usam a tela nativa do cliente e regras de dano do Luna. O primeiro encontro da trilha começa na entrada. Termine o combate e o diálogo de encerramento antes de sair. Uma vitória antiga confirmada sem entrega da missão é reconciliada ao entrar na conta. A tecla F8 recarrega a interface.

A primeira Genin e a primeira Chunin são gratuitas. Renovações após o vencimento custam 500 e 1.500 cupons, respectivamente. A Jounin custa 1.500 lingotes e inclui 3.600 cupons na primeira ativação. Cada medalha dura 30 dias. O benefício de maior nível ativo aumenta atributos e a experiência de combate nas fases. A ativação concede um companheiro na reserva uma vez por perfil.

Os baús de cartas têm uma tentativa individual gratuita por intervalo do catálogo. O sorteio de dez exige os pergaminhos do baú. Cada sorteio de ninja dá um fragmento e tem 5% de chance de tentar recrutar o ninja correspondente, desde que haja uma forma compatível, uma vaga e o ninja não esteja no elenco. Os dois primeiros blocos de fases, cinco da história e seis de elite, dão um ninja compatível da respectiva lista se houver algum ainda não recrutado. Essas entregas vão para a reserva. A loja mantém os alimentos gratuitos e vende selos, pergaminhos, runas e magatamas por ryos. As cartas válidas têm a mesma chance no Luna. O Teste de Sobrevivência usa cinco etapas diárias e baús de runas, com renovação à meia-noite UTC. No teste comum, cada baú dá 10 runas. No de elite, 20. O fortalecimento custa 100 ryos por nível. Na regra local de refino manual, cada nível consome um selo básico, médio a partir do quinto ou avançado a partir do oitavo. O máximo é dez. O polimento consome um selo e uma proteção por atributo travado. Cada peça aceita uma magatama de nível um de cada atributo. As melhorias acompanham a peça ao trocar de ninja.

Em mapas pouco povoados do S1 até três personagens identificados pelo prefixo Bot fazem percursos locais. Não têm conta, não escrevem no chat e não participam de batalhas.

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
