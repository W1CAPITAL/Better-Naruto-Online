# S1 Luna

O Luna executa um servidor Python local para um cliente Windows compatível já disponível no computador. O modo online compartilha a presença na mesma cena por HTTPS. O personagem, a formação, os itens e o progresso ficam em SQLite local. Não há importação de contas, economia compartilhada, PvP ou sincronização de saves entre computadores.

O repositório contém o código do Luna. Cada instalação precisa fornecer o próprio cliente compatível e os recursos que tiver autorização para usar. Não estão incluídos arquivos do jogo, runtime, conta, chaves ou utilitários de download.

## Instalação no Windows

1. Copie esta pasta `luna` para uma pasta gravável e separada da instalação original. Use Python 3.11 ou posterior. Os testes desta revisão foram executados com Python 3.14 no Windows e Node 24 para o Worker.
2. Coloque o índice local `resource.cfg` da build `PT_NarutoAlpha9.44Build300`, a árvore de recursos `cdn_full` e o runtime `NarutoOnline_Game` ao lado dos arquivos CMD. Mantenha os subdiretórios das versões de cada recurso.
3. Execute `python offline-bootstrap\run.py --check`. O verificador confere o hash do índice, a entrada, os catálogos principais, o compilador e as dependências básicas. Recursos opcionais ainda podem faltar.
4. Para criar um perfil e entrar online, dê dois cliques em **JOGAR-LUNA-ONLINE.cmd**. Informe um nome de até 24 caracteres. Para a presença, use letras latinas, números, espaços, ponto, hífen e sublinhado.
5. Para começar offline com o mesmo kit, use **PREPARAR-LUNA.cmd**. Nas próximas vezes use **ABRIR-CLIENTE-LOCAL.cmd**. Feche a janela anterior antes de alternar.

```text
luna/
  ABRIR-CLIENTE-LOCAL.cmd
  JOGAR-LUNA-ONLINE.cmd
  PREPARAR-LUNA.cmd
  offline-bootstrap/
  cloudflare/
  resource.cfg          (fornecido pelo jogador)
  cdn_full/             (fornecido pelo jogador)
  NarutoOnline_Game/    (fornecido pelo jogador)
```

O host compila em x86 com o compilador do .NET Framework. O runtime compatível inclui CefSharp, libcef, CefSharp.BrowserSubprocess.exe, Plugins/pepflashplayer32.dll e Naruto Online.exe.config. Use apenas recursos confiáveis e uma cópia isolada. O host e o protocolo local usam 127.0.0.1. Não exponha essas portas à internet.

## Perfil e progresso

A preparação cria um perfil no nível 1, classe 2, com três companheiros, equipamento inicial, comida, fragmentos e itens de treino. Para escolher outra classe antes da criação, use `python offline-bootstrap\prepare.py --name Luna --class-id 2` com um número de 1 a 5. A criação recusa substituir um perfil existente.

A rota local oferece seis entregas a NPCs e duas missões de exploração. Comece pelo Terceiro Hokage na cena 2015003, perto de (1057, 655). A ordem das entregas é 10001, 10006, 10016, 10026, 10036 e 10046. A rota segue para 12121 e 13501. As fases de combate intermediárias continuam fora do histórico. O servidor verifica a proximidade, contabiliza XP e ryos e registra cada entrega uma única vez. Missões já concluídas são preservadas.

A classificação de nível usa os jogadores visíveis na mesma cena. A força e a quantidade de ninjas consideram apenas o personagem desta instalação. Os rankings de eventos sem resultados ficam sem classificação. Quando o cliente solicita a próxima fase do catálogo após uma entrega, o servidor aponta para a próxima missão disponível da rota local, sem atribuir vitória nem XP pela fase omitida.

O servidor suporta formação, progressão com comida, estrelas, despertar a partir de três estrelas, treino de atributos e uma seleção de itens locais. A força, os bônus, custos e limites são regras locais. Os encontros comuns e a captura de invocações usam resolução rápida da equipe ativa. A captura exige o nível do catálogo e proximidade do NPC e permite até três tentativas por espécie e dez no total por dia UTC. A posse é persistente. A tela de batalha animada, equipar invocações, humor, eventos, campanha integral e parte dos sistemas de interface ainda estão incompletos.

Faça uma cópia de `offline-bootstrap/data` com o cliente fechado antes de administrar o perfil. O arquivo `account.sqlite3` contém o progresso e `luna.key` identifica a presença. Mantenha ambos privados. Para perfis antigos, os três comandos de ativação são opcionais e podem ser repetidos sem repor itens já usados.

```powershell
python offline-bootstrap\manage_roster.py list
python offline-bootstrap\manage_roster.py starter-kit
python offline-bootstrap\manage_roster.py training-kit
python offline-bootstrap\manage_roster.py intro
```

## Presença online

O atalho online envia nome, classe, nível, cena e coordenadas ao Worker do S1 Luna em `https://luna-s1.corporacaow1capital.workers.dev`. Outros jogadores na mesma cena podem ver esses dados. Cada instalação tem um identificador aleatório, e o banco mantém seu hash. Nomes não são exclusivos. Os dados informados pelo cliente não são verificados contra um servidor de combate.

O envio ocorre aproximadamente a cada 25 segundos durante atividade. O servidor devolve até 24 jogadores na mesma cena, ignora posições antigas depois de 40 segundos e tem limpeza horária de registros com mais de uma hora. O desenho depende das mensagens de visualização e movimento do cliente. É uma presença periódica, sem combate em grupo ou controle remoto do personagem. Se três trocas falharem, o cliente pausa a conexão externa até a próxima abertura e preserva o jogo local.

O Worker aceita no máximo 8.000 sincronizações válidas por dia UTC, compartilhadas por todo o servidor. Esse limite interno não garante disponibilidade nem equivale ao total de operações cobradas pela plataforma. Consultas, índices e limpeza também usam recursos. Para uma instalação própria, consulte [a configuração do D1](https://developers.cloudflare.com/d1/get-started/), [os limites do D1](https://developers.cloudflare.com/d1/platform/pricing/) e [os limites dos Workers](https://developers.cloudflare.com/workers/platform/limits/).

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
