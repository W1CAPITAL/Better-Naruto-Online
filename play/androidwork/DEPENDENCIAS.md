# Dependências do empacotamento Android

O código de compilação precisa de JDK 21, Python 3.11 ou superior, Git e das seguintes entradas. Os hashes abaixo identificam as cópias usadas nesta edição.

| Entrada | Local ou uso | SHA-256 |
| --- | --- | --- |
| APK 1.3.20 Storm do mantenedor | Primeiro argumento. Não versionar. | 7064805be1bbabfa7629026e06b1e056dc783cfd45196f324687c33c545a8071 |
| [Flex SDK 4.6.0-0](https://registry.npmjs.org/flex-sdk/-/flex-sdk-4.6.0-0.tgz) | Extrair e usar o diretório package/lib/flex_sdk | 0e6d4c0bb4422b122cbdf496f1e76b54ed88b8f67ff2243cbecbbe57aa4dc422 |
| [Android Build Tools 35](https://dl.google.com/android/repository/build-tools_r35_linux.zip) | Extrair e usar o diretório android-15 com zipalign, lib/d8.jar e lib/apksigner.jar | bd3a4966912eb8b30ed0d00b0cda6b6543b949d5ffe00bea54c04c81e1561d88 |
| [dexlib2 2.5.2](https://repo.maven.apache.org/maven2/org/smali/dexlib2/2.5.2/dexlib2-2.5.2.jar) | play/dexlib2.jar | 5a5c8982d8bd7d6e3bb1a0713049e3c78b719ec32b20f6b619885cec30a0dd61 |
| [Guava 27.1 Android](https://repo.maven.apache.org/maven2/com/google/guava/guava/27.1-android/guava-27.1-android.jar) | play/guava.jar | 686404f2d1d4d221911f96bd627ff60dac2226a5dfa6fb8ba517073eb97ec0ef |

A compilação usa o compilador do Flex e o perfil AIR. O runtime nativo continua sendo o do APK fornecido. A pasta mobile deve corresponder à revisão W2 e ao patch indicados no README. Os termos do runtime e dos demais componentes de terceiros continuam aplicáveis.
