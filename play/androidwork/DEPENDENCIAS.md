# Dependências do empacotamento Android

O código de compilação precisa de JDK 21, Node 22+, Python 3.11 ou superior, Git e das seguintes entradas. Os hashes abaixo identificam as cópias usadas nesta edição.

| Entrada | Local ou uso | SHA-256 |
| --- | --- | --- |
| APK Play 1.3.21 | base.apk | 037cb8a57e1450789804d4f06075ef00d68f5db1ff5e4f812366255d8d249df1 |
| [Flex SDK 4.6.0-0](https://registry.npmjs.org/flex-sdk/-/flex-sdk-4.6.0-0.tgz) | Extrair e usar o diretório package/lib/flex_sdk | 0e6d4c0bb4422b122cbdf496f1e76b54ed88b8f67ff2243cbecbbe57aa4dc422 |
| [Android Build Tools 35](https://dl.google.com/android/repository/build-tools_r35_linux.zip) | Extrair e usar o diretório android-15 com zipalign, lib/d8.jar e lib/apksigner.jar | bd3a4966912eb8b30ed0d00b0cda6b6543b949d5ffe00bea54c04c81e1561d88 |
| [dexlib2 2.5.2](https://repo.maven.apache.org/maven2/org/smali/dexlib2/2.5.2/dexlib2-2.5.2.jar) | deps/dexlib2-2.5.2.jar | 5a5c8982d8bd7d6e3bb1a0713049e3c78b719ec32b20f6b619885cec30a0dd61 |
| [Guava 27.1 Android](https://repo.maven.apache.org/maven2/com/google/guava/guava/27.1-android/guava-27.1-android.jar) | deps/guava-27.1-android.jar | 686404f2d1d4d221911f96bd627ff60dac2226a5dfa6fb8ba517073eb97ec0ef |
| [Android Platform 35](https://dl.google.com/android/repository/platform-35_r02.zip) | Extrair em deps para obter android-35/android.jar | 0988cacad01b38a18a47bac14a0695f246bc76c1b06c0eeb8eb0dc825ab0c8e0 |
| [AndroidX WebKit 1.9.0](https://dl.google.com/dl/android/maven2/androidx/webkit/webkit/1.9.0/webkit-1.9.0.aar) | deps/webkit.aar | 27bc203135f05b984fc218d5a9c709f0949a19a488615f2349ebdcd9e6f722a2 |
| [AndroidX Core 1.1.0](https://dl.google.com/dl/android/maven2/androidx/core/core/1.1.0/core-1.1.0.aar) | deps/core.aar, somente Pair | 76c7cfbe596fe3c09a6983bf1c89e889299c08ac9a3b52ce5182a088d056647e |
| [LZMA Java 1.3](https://repo.maven.apache.org/maven2/com/github/jponge/lzma-java/1.3/lzma-java-1.3.jar) | deps/lzma.jar, apenas testes locais | 75ccc0e24d37ed5b8916e1bcffad1e067c2b1cfa21b635287f968db5c3c1963a |

A compilação usa o compilador do Flex e o perfil AIR. O runtime nativo continua sendo o do APK fornecido. A pasta mobile deve corresponder à revisão W2 e ao patch indicados no README. Os termos do runtime e dos demais componentes de terceiros continuam aplicáveis.
