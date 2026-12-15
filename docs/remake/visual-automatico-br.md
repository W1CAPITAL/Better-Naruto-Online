# Visual automático no BNO Play 0.6.7 para Windows

A atualização **Automático BR** ativa o tema visual na primeira execução. A preferência salva nas versões antigas é reativada uma vez. A opção em **Mais → Configurações** continua disponível para pausar a aplicação depois da atualização.

O launcher procura os perfis compatíveis quando abre, prepara o cache antes de iniciar o jogo e repete a operação depois que o cliente encerra. A aplicação roda em segundo plano. Se **Jogar online** for selecionado durante o preparo, o cliente abre assim que ele terminar. Os recursos inéditos que o jogo baixa durante uma sessão são tratados na próxima preparação.

O painel **Tema visual automático** informa a etapa em andamento. Em **Último preparo**, mostra quantos recursos foram gravados, quantos já estavam ativos e quantos modelos e ícones foram conferidos. Uma gravação entra na contagem depois da releitura do cache. As contagens também distinguem mapas incompletos, arquivos incompatíveis e perfis indisponíveis. O cliente usa a arte original quando não há substituição compatível. Com **Aplicar escolhas**, o estúdio continua permitindo salvar escolhas personalizadas.

A atualização ZIP substitui `BetterNarutoOnline.exe` na pasta portátil `BNO`, ao lado de `Arte` e `Naruto Online`. O executável exibe **Automático BR** no título.

Os testes cobrem a fila de abertura, progressão do trabalho, aplicação repetida sem gravar novamente e restauração. A verificação de cache confirma o conteúdo dos arquivos. A reprodução em uma partida oficial depende de validação no cliente BR.
