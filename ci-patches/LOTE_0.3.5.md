# Lote 0.3.5 — compatibilidade primeiro

## Evidencia do problema

A captura enviada depois da 0.3.4 mostra 27 requisicoes HTTP, 23 recursos estaticos, 1 resposta JSON de banners, 0 WebSockets, 0 SWFs, 0 diretorios de cache Flash e nenhum modulo PPAPI identificado. O screenshot mostra que o cliente exibiu o aviso de dessincronizacao. Isso nao prova a causa, mas confirma que o Inspector nao chegou a observar uma sessao de gameplay.

## Correcao

- O modo de compatibilidade passa a ser o padrao: o cliente oficial inicia sem flags DevTools.
- O Scraper experimental e opt-in por checkbox antes de iniciar o jogo.
- A pagina Inspector so e preparada e conectada quando o Scraper experimental esta habilitado.
- O monitor TCP fica desligado por padrao.
- A captura CDP usa limites menores de buffer.
- O scanner de cache CEF/Flash faz a primeira varredura em thread de fundo; nao executa a varredura inicial na chamada de conexao.
- Os limites de leitura do cache foram reduzidos para diminuir picos de CPU e disco.

## Como validar o erro de sincronizacao

1. Iniciar o jogo sem marcar Scraper experimental.
2. Entrar no servidor e verificar se o aviso desaparece.
3. Somente depois, em uma sessao separada de teste, habilitar o Scraper.
4. Comparar o tempo de carregamento e o aviso.

Se o erro persistir sem DevTools, a causa deve ser investigada no cliente oficial, na versao do jogo, na rede ou no servidor. Nao atribuir a falha ao Inspector sem comparar os dois modos.

## Estado do PC Mod

Nenhum hack foi adicionado neste lote. O Trainer Blue fornecido e um executavel baseado em Cheat Engine, com componentes de 32/64 bits e solicitacao de administrador; a inspecao estatica nao confirmou que a tabela embutida e especifica do Naruto Online nem quais recursos ela implementa. Nao executar nem incorporar o binario sem validar a tabela e o escopo autorizado.

Teletransporte real, speedhack, edicao de nivel e desbloqueio de sistemas continuam pendentes. Os slots atuais continuam sendo macros visuais.
