# BNO Mundo Local — Android 1.0

Aplicativo de desenvolvimento totalmente independente. Os dados sao ficticios e persistem no aparelho. Nao acessa nem modifica o Naruto Online ou outros aplicativos; nao possui permissao de rede.

- [ZIP de codigo-fonte](BNO-Mundo-Local-Android-1.0-SOURCE.zip)
- [Workflow Android e artefatos](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/workflows/build-android-local.yml)

Android 8+ (API 26), target 34. Java nativo. Cinco moedas de teste, movimento com velocidade variavel, tres mapas ficticios, sistemas de teste, compras locais, auditoria e persistencia.

A logica Java independente passou em 19 verificacoes. O APK deve ser compilado pelo workflow, que valida a assinatura e a ausencia de permissoes. Nao foi testado em aparelho real. A assinatura de debug e especifica da compilacao; nao e uma assinatura de producao.

Para compilar manualmente, extraia o ZIP e execute `bash build.sh` com JDK e SDK Android 35 / Build Tools 35.0.0.
