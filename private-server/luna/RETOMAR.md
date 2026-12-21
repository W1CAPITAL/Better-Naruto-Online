# S1 Luna · continuidade da versão 1.4.4

Trabalhe em `private-server/luna` na versão atual de `main`. A revisão anterior do GitHub era `24f0392` (1.4.2). Parte das correções de dezembro existia apenas na cópia de desenvolvimento. A integração preserva os caminhos BNO e Kaguya da 1.4.2 e recupera o roteiro da escola, prêmios, animações, eventos, regras de alvo e visuais da Zero Four.

## Reprodução em outro computador

Em um checkout limpo com Python 3.12 e Node 24, execute a partir desta pasta

```sh
node --test cloudflare/test-worker.mjs
python -B -X utf8 -m unittest discover -s offline-bootstrap -p test_cloud.py
python -B -X utf8 -m unittest discover -s offline-bootstrap -p test_updates.py -k manifest -k downgrade -k rollback -k profile -k reset
```

Os testes portáteis usam perfis sintéticos. No Windows, para a suíte de integração, use a instalação BR compatível com os catálogos e mapas, o índice verificado e o pacote de mídia. A partir de `offline-bootstrap`, rode `python -B -X utf8 run.py --check` e `python -B -X utf8 -m unittest discover -v`. Os testes que dependem de capturas privadas precisam de fixtures locais. Nunca envie perfis, tokens, banco, logs, binários do cliente ou a pasta de recursos do jogador ao Git.

## Onde está o estado

- O Worker S1 e o D1 mantêm contas, revisões, saldos, compras, salão, guildas e recibos. A presença usa a cena e o chat usa WebSocket. A conta online independe de outro jogador ligado.
- O cliente ainda executa o adaptador Flash, a simulação das batalhas e parte da progressão em Python. `accounts.py` exporta um perfil assinado. Em `cloudflare/accounts.mjs`, o S1 verifica a revisão, o saldo e, para `journey=2`, o histórico de fases e recibos. Isso ainda não comprova cada ação de combate. Preservar o histórico antigo sem cobrar de novo.
- `/v1/content` abastece preços, parâmetros de combate e terrenos. `/v1/updates` consulta GitHub Releases e, se a API falhar, verifica o manifesto do lançamento público. O instalador inclui o índice, a biblioteca BNO e Kaguya e Python. Em uma máquina limpa, o jogador precisa confirmar o assistente do fornecedor. Recursos adicionais vêm do CDN conforme o uso.

## Publicar e validar

1. Confira `VERSION`, `offline-bootstrap/updater.py`, o título em `LunaSetup.cs` e `RELEASE.md`. A publicação de uma nova versão em main aciona `.github/workflows/luna-s1-release.yml`. Windows testa, compila, verifica o EXE e testa a extração do ZIP. A etapa seguinte valida SHA-256 e publica os dois pacotes e os respectivos metadados.
2. O Worker tem implantação independente. Use a configuração privada da instância com os bindings corretos e preserve as variáveis. Aplique também a migração aditiva `cloudflare/battles.sql` antes de ativar o Worker 1.4.4. A tabela mantém o último confronto por perfil. O cliente envia HP final, o servidor valida equipe, turno, vida e uso único do recibo, sem reexecutar os golpes. A versão 1.4.3 foi publicada em 3b6f356. A versão 1.4.4 também corrige a abertura do instalador oficial pelo Windows e as cinco posições das magatamas. Confira os dois endpoints depois da publicação e compare versão, nomes, tamanhos e hashes com o GitHub.
3. Teste em Windows limpo sem Python global. Entre com duas contas de teste em máquinas distintas, valide chat, mudança de mapa, salvamento e reconexão. No segundo PC o primeiro deve estar desligado. Uma compilação verde sozinha não confirma esse fluxo.

## Próximas verificações

1. **Escola**. Teste 2031, duas lutas e o encerramento da segunda com o diálogo final interrompido. Confira a volta ao mapa, missão 10021, saldo de 80 fragmentos do Sasuke e ausência de crédito em dobro. Reabrir uma sessão antiga com as quatro condições de vitória deve recuperar a saída. A sala corresponde a 30104. Verifique AUTO e alterações manuais no cliente.
2. **Progressão**. Conferir tipo e posição de cada magatama, limites por peça e receitas de Despertar com origem dos materiais no catálogo. Comparar recompensa mostrada, entregue e retroativa. Conferir o salão F9, os sete dias, a arte de Itachi e o tamanho do banner nativo.
3. **Combate**. Confrontar ações, passivas, invocados, imunidades, efeitos e alvos nas duas equipes com o catálogo. Priorizar Kabuto, Orochimaru e o main personalizado. Validar Zero Four em Desenvolver, diálogo e onsen. Conferir chakra e rodadas até o turno 10.
4. **Hospedagem**. Migrar o restante da simulação com estado autoritativo por sessão, repetição segura de ações e testes de reconexão. Manter os dados necessários ao jogo fora da máquina do desenvolvedor. Não confundir teste do Worker com partida completa.
