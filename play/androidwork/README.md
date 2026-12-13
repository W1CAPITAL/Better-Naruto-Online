# BNO Play para Android 1.3.23

Ao instalar, abra **Naruto Online BR - BNO 1.3.23**. O pacote `air.br.davi.narutoair.c71bno1323` tem assinatura própria e fica ao lado da versão anterior. Na primeira abertura, faça login novamente. Não é necessário desinstalar a 1.3.22.

## Primeira missão

A 1.3.22 chamava a rotina de encerramento da sessão para toda exceção não tratada do jogo. Essa rotina desligava a conexão, descarregava o cliente e removia a interface. Na 1.3.23, quando a entrada já terminou e o cliente recebeu um descritor de mapa, a exceção produz um aviso. O BNO mantém a conexão e a interface disponíveis e deixa o jogo continuar se conseguir. Falhas de inicialização e de carregamento obrigatório ainda abrem a tela de erro. Nenhuma ação de combate é repetida.

Se **CONTROLES !** aparecer e o jogo continuar, prossiga com a missão. Se a imagem parar, abra **Controles → Copiar logs**, cole o texto e salve também o JSON em **Scraper → Salvar**. Depois use **Servidores** para reabrir o portal. O primeiro aviso preserva o estado da conexão, a fila, as falhas e os recursos recentes de batalha. Repetições são contadas e os avisos detalhados são limitados a um a cada dois segundos.

O JSON inclui até 60 eventos do AIR em `eventosAIR`. Os registros de transporte separam erros de escrita local (`OUTPUT_ERROR`), tempo esgotado, leitura incompleta, TLS e outras falhas. Uma escrita interrompida por si só não determina quem encerrou a transferência. O caminho sem versão de `propertyIcon/defConfig.xml` entrou no diagnóstico. Ele não consta no catálogo examinado e permanece sem redirecionamento.

## Diagnóstico no celular

- A barra do portal já traz **Copiar logs**, **Scraper**, **Recarregar** e **Servidores**. Toque no título para consultar o diagnóstico e no logo para abrir os links de suporte.
- **Conectado** indica que o portal mostrou uma opção visível de saída. **Sessão recente** indica confirmação anterior no mesmo aplicativo, por até cinco minutos. A presença de um formulário de login, sozinha, não determina se a conta está conectada.
- Se a página do servidor ficar sem resposta, copie os logs antes de recarregar. Durante o jogo, abra **Controles**. Se a entrada falhar, os botões também ficam na tela de erro.
- O **Scraper** mostra a contagem dos recursos informados pela página atual e o histórico das transferências de arquivos do jogo que passam pelo transporte local. O JSON registra caminho estático, etapa, HTTP, bytes e tempo relativo. A lista mantém os 2.000 eventos mais recentes e mostra uma prévia dos últimos 30. Várias etapas podem corresponder ao mesmo arquivo.
- A coleta de metadados começa ao abrir o aplicativo e fica na memória. Você pode pausar, retomar, limpar e copiar. Em Android 10 ou mais recente, **Salvar** grava o relatório em Downloads. A coleta não inclui formulários, senhas, cookies, parâmetros de URL, mensagens de rede nem cópias dos arquivos do jogo.

## Mudanças herdadas da 1.3.22

A janela aberta ao escolher o servidor agora inicializa a mesma integração WebView da janela principal. O pacote inclui AndroidX WebKit. Quando o WebView não tem suporte à inicialização antecipada, o caminho anterior continua disponível. O portal aguarda a sessão e a entrada oficial versionada. Uma observação de rede sem os dados da página deixou de consumir a única tentativa de abertura.

O importador AIR reconhece o cabeçalho legado de módulos compatível com o leitor W1 0.4.0. A conversão só ocorre no momento da importação e mantém as validações de tamanho e estrutura. O aplicativo conserva a versão específica de cada recurso, corrige caminhos duplicados e comporta até 160 solicitações em espera com quatro transferências simultâneas. O mod visual inicia desligado. Uma falha transitória pode gerar uma única repetição de GET estático elegível, sem credenciais e sem corpo.

## Validação de 13/12/2026

- A reprodução local da sequência de 568 registros incluiu os mapas 30100 e 10004. O teste injetou uma exceção genérica 620 ms após a última transferência e verificou a preservação da sessão, o limite de avisos e a limpeza ao reiniciar. A simulação usa os métodos do ActionScript com as anotações de tipo removidas. Para repetir com uma exportação compatível da 1.3.22, execute `node play/mobile/resource-tests/test-mission-recovery.mjs /caminho/recursos.json`. Sem arquivo, o teste usa uma sequência sintética.
- O teste local de transporte validou um XML ausente, uma resposta curta, tempo esgotado e interrupção da escrita local. O registro de eventos aceita apenas categorias previstas. A mensagem original, a pilha da exceção e parâmetros de acesso ficam fora da exportação.

- Simulação do adaptador incorporado ao APK com sessão atrasada, chamadas repetidas, janela sem confirmação, falha temporária e entrada inválida. Passaram também 19 scripts de regressão do cliente.
- Reprodução local de 663 arquivos de origem da captura privada. As 239 solicitações dos quatro mapas passaram também em lotes, com comparação dos bytes da resposta. Os 169 SWFs de origem passaram pelo adaptador, incluindo os 80 com cabeçalho legado que falhavam no teste direto anterior. As outras quatro entradas da captura são cópias locais de outras etapas.
- Verificação de assinatura v2/v3, alinhamento, integridade ZIP, pacote ARM64, cache, pausa e limite do inventário. O teste de transporte de 64 MiB usou uma JVM com heap de 24 MiB.
- O registro de um MapInfo recebido confirma a entrega do descritor. A renderização do mapa, o login real e a conclusão da primeira missão ainda precisam de validação em aparelho Android. Não foram usados dados de acesso de uma conta.

## Compilação

Use Linux x64 com JDK 21, Python 3.11+, Node 22+, Git e os arquivos em [Dependências](DEPENDENCIAS.md). A partir da raiz do repositório, coloque a base Play 1.3.21 em `base.apk` e as dependências em `deps/`. O binário anterior pode ser obtido na [publicação 1.3.21](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/play-win-0.4.1-android-1.3.21/BetterNarutoOnline.apk).

```sh
git clone https://github.com/W2CAPITAL/Naruto-online-mobile-.git play/mobile
git -C play/mobile checkout --detach 542a715151c4b0c284fe8b889cad5b74b55a3431
git -C play/mobile apply ../androidwork/mobile-1.3.23.patch
bash play/androidwork/test.sh deps base.apk
python3 play/androidwork/build_mobile.py base.apk BNO.apk deps/package/lib/flex_sdk deps/android-15 /caminho/chave.p12 deps/android-35/android.jar deps
```

O terceiro argumento opcional de `test.sh` é o ZIP privado da captura. Sem ele, a suíte usa dados sintéticos. O teste de entrega do portal roda dentro do build, com o JavaScript lido do próprio adaptador. Defina a senha de assinatura na variável de ambiente `BNO_ANDROID_PASSWORD`. Uma chave diferente impede atualizar uma instalação do mesmo pacote. Mantenha a chave e a captura fora do repositório.

O código da camada mobile W1/W2 segue a licença incluída nesta pasta. A distribuição do AIR e do conteúdo de terceiros continua sujeita às licenças de seus titulares.
