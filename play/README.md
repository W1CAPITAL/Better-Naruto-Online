# Better Naruto Online Play

Edição experimental para acessar o portal brasileiro. O Windows inicia o cliente instalado. O Android usa a ponte de login e o runtime AIR fornecidos pelo mantenedor. A escolha do servidor e a autenticação ficam com o usuário no [portal BR](https://naruto.narutowebgame.com/pt/serverlist/).

**Estado de 11/12/2026** · EXE x64 0.4.1 empacotado e APK ARM64 1.3.21 assinado. Falta validar login, primeira missão e transições de mapa em aparelhos reais. Não há medição de FPS ou tempo de abertura dessas versões.

## Windows

Use a pasta do cliente que contém `Naruto Online.exe`. A janela separada é o padrão. Para incorporar o cliente, marque **Jogar dentro do launcher** antes de iniciar. O launcher monitora o processo iniciado, verifica os arquivos em segundo plano e permite salvar um diagnóstico na aba Instalação. Esta edição não inclui o Inspector nem o Companion.

Para compilar em Windows x64, instale Python 3.11 com Tk. Execute `windows\build_windows.bat`. O resultado fica em `windows\dist`. Inno Setup 6 é opcional para gerar o instalador.

O EXE experimental foi empacotado em Linux usando o bootloader, Python 3.11, dependências e imagens da versão 0.3.5 do próprio projeto, com o launcher e módulos bno recompilados. Para esse processo alternativo, use Python 3.11 com PyInstaller 6.16 e pefile, gere as imagens com `python windows/scripts/generate_assets.py` ou coloque as artes fornecidas em `windows/assets`. A partir de play, execute `python windows/scripts/package_runtime.py windows CAMINHO_DO_EXE_035 DESTINO.exe`. O script exige o hash da base conhecida. A compilação nativa pode produzir um hash diferente.

## Android

A versão 1.3.21 é um pacote independente, `air.br.davi.narutoair.c71bno2026`, para Android 7 ou posterior com ARM64. Use **Controles → Copiar diagnóstico** para registrar a carga dos recursos. MapInfo recebido indica que o descritor foi entregue ao carregador. Isso não prova que todos os elementos da cena foram carregados.

O patch usa o código público W2 na revisão 542a715151c4b0c284fe8b889cad5b74b55a3431. Para contornar a ausência do portal.jar histórico na distribuição de fontes, a compilação reaproveita o portal e o AIR do APK 1.3.20 do mantenedor. Recompila o aplicativo AS3 e os componentes Java de transporte, cache, áudio e integração. As classes de coleta de arquivos e Storm saem do DEX. As assinaturas auxiliares usadas pelo compilador não são distribuídas. A chave da edição experimental não faz parte do repositório.

### Reproduzir em Linux x64

Na pasta play, use JDK 21, Python 3.11 ou superior e Git. Obtenha as dependências nas versões descritas em [dependências](androidwork/DEPENDENCIAS.md). Mantenha as credenciais de assinatura fora do repositório.

```sh
git clone https://github.com/W2CAPITAL/Naruto-online-mobile-.git mobile
git -C mobile checkout --detach 542a715151c4b0c284fe8b889cad5b74b55a3431
git -C mobile apply ../androidwork/mobile-1.3.21.patch
```

Disponibilize no ambiente a variável BNO_ANDROID_PASSWORD com a senha da sua chave PKCS12. Aponte para os caminhos reais da cópia autorizada do APK, SDK e chave.

```sh
python3 androidwork/build_mobile.py /caminho/base-1.3.20.apk BNO-Play.apk /caminho/flex_sdk /caminho/android-15 /caminho/assinatura.p12
```

O script é específico da base indicada e depende da estrutura original. A assinatura usada na recompilação precisa ser a mesma em atualizações futuras do mesmo pacote. A arte, o runtime, os recursos e o jogo de terceiros conservam suas licenças. O patch inclui apenas alterações da camada própria.

## Escopo da versão

O pacote não instala serviços no servidor. A proteção da economia, da progressão e das ações depende do operador. A documentação dos demais protótipos e os downloads anteriores permanecem no histórico do repositório.
