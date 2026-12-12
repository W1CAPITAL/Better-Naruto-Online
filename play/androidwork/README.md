# BNO Play para Android 1.3.22

Ao instalar, abra **Naruto Online BR - BNO 1.3.22**. O pacote `air.br.davi.narutoair.c71bno1322` tem assinatura própria e fica ao lado da versão anterior. Na primeira abertura, faça login novamente. Não é necessário desinstalar a 1.3.21.

## Diagnóstico no celular

- A barra do portal já traz **Copiar logs**, **Scraper**, **Recarregar** e **Servidores**. Toque no título para consultar o diagnóstico e no logo para abrir os links de suporte.
- **Conectado** indica que o portal mostrou uma opção visível de saída. **Sessão recente** indica confirmação anterior no mesmo aplicativo, por até cinco minutos. A presença de um formulário de login, sozinha, não determina se a conta está conectada.
- Se a página do servidor ficar sem resposta, copie os logs antes de recarregar. Durante o jogo, abra **Controles**. Se a entrada falhar, os botões também ficam na tela de erro.
- O **Scraper** mostra a contagem dos recursos informados pela página atual e o histórico das transferências de arquivos do jogo que passam pelo transporte local. O JSON registra caminho estático, etapa, HTTP, bytes e tempo relativo. A lista mantém os 2.000 eventos mais recentes e mostra uma prévia dos últimos 30. Várias etapas podem corresponder ao mesmo arquivo.
- A coleta de metadados começa ao abrir o aplicativo e fica na memória. Você pode pausar, retomar, limpar e copiar. Em Android 10 ou mais recente, **Salvar** grava o relatório em Downloads. A coleta não inclui formulários, senhas, cookies, parâmetros de URL, mensagens de rede nem cópias dos arquivos do jogo.

## O que mudou

A janela aberta ao escolher o servidor agora inicializa a mesma integração WebView da janela principal. O pacote inclui AndroidX WebKit. Quando o WebView não tem suporte à inicialização antecipada, o caminho anterior continua disponível. O portal aguarda a sessão e a entrada oficial versionada. Uma observação de rede sem os dados da página deixou de consumir a única tentativa de abertura.

O importador AIR reconhece o cabeçalho legado de módulos compatível com o leitor W1 0.4.0. A conversão só ocorre no momento da importação e mantém as validações de tamanho e estrutura. O aplicativo conserva a versão específica de cada recurso, corrige caminhos duplicados e comporta até 160 solicitações em espera com quatro transferências simultâneas. O mod visual inicia desligado. Uma falha transitória pode gerar uma única repetição de GET estático elegível, sem credenciais e sem corpo.

## Validação de 12/12/2026

- Simulação do adaptador incorporado ao APK com sessão atrasada, chamadas repetidas, janela sem confirmação, falha temporária e entrada inválida. Passaram também 18 scripts de regressão do cliente.
- Reprodução local de 663 arquivos de origem da captura privada. As 239 solicitações dos quatro mapas passaram também em lotes, com comparação dos bytes da resposta. Os 169 SWFs de origem passaram pelo adaptador, incluindo os 80 com cabeçalho legado que falhavam no teste direto anterior. As outras quatro entradas da captura são cópias locais de outras etapas.
- Verificação de assinatura v2/v3, alinhamento, integridade ZIP, pacote ARM64, cache, pausa e limite do inventário. O teste de transporte de 64 MiB usou uma JVM com heap de 24 MiB.
- O registro de um MapInfo recebido confirma a entrega do descritor. A renderização do mapa, o login real e a conclusão da primeira missão ainda precisam de validação em aparelho Android. Não foram usados dados de acesso de uma conta.

## Compilação

Use Linux x64 com JDK 21, Python 3.11+, Node 22+, Git e os arquivos em [Dependências](DEPENDENCIAS.md). A partir da raiz do repositório, coloque a base Play 1.3.21 em `base.apk` e as dependências em `deps/`. O binário anterior pode ser obtido na [publicação 1.3.21](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/play-win-0.4.1-android-1.3.21/BetterNarutoOnline.apk).

```sh
git clone https://github.com/W2CAPITAL/Naruto-online-mobile-.git play/mobile
git -C play/mobile checkout --detach 542a715151c4b0c284fe8b889cad5b74b55a3431
git -C play/mobile apply ../androidwork/mobile-1.3.22.patch
bash play/androidwork/test.sh deps base.apk
python3 play/androidwork/build_mobile.py base.apk BNO.apk deps/package/lib/flex_sdk deps/android-15 /caminho/chave.p12 deps/android-35/android.jar deps
```

O terceiro argumento opcional de `test.sh` é o ZIP privado da captura. Sem ele, a suíte usa dados sintéticos. O teste de entrega do portal roda dentro do build, com o JavaScript lido do próprio adaptador. Defina a senha de assinatura na variável de ambiente `BNO_ANDROID_PASSWORD`. Uma chave diferente impede atualizar uma instalação do mesmo pacote. Mantenha a chave e a captura fora do repositório.

O código da camada mobile W1/W2 segue a licença incluída nesta pasta. A distribuição do AIR e do conteúdo de terceiros continua sujeita às licenças de seus titulares.
