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

## Jogabilidade

O perfil inicial tem nível 1, três companheiros e um kit local. A rota de introdução inclui seis entregas a NPCs e duas missões de exploração com XP e ryos. A primeira entrega começa no Terceiro Hokage. A formação, a comida, as estrelas, o treino e o despertar têm regras locais. Os catálogos do cliente determinam a aparência e as habilidades das variantes. O nível de quatro estrelas mantém a forma de três estrelas.

O menu **Fases** do cliente recebe uma seleção de cinco fases de história e seis de elite. A luta nativa ainda não está disponível. Iniciar uma luta não concede recompensa ou conclusão automática. A campanha completa, as invocações em combate, o humor, lojas, medalhas, eventos e outros sistemas continuam incompletos.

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
