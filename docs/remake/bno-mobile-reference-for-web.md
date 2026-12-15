# BNO Mobile como referência para o BNO Web Lab

## Decisão

**Sim: o APK Android é uma referência real útil para mostrar e investigar como o BNO funciona. Não é, porém, um executável que o navegador possa abrir diretamente.** Vamos reutilizar seu fluxo, contratos observáveis, nomes de recursos, diagnóstico e lógica de carregamento como especificação para o cliente web.

A primeira versão do Web Lab aceita APK como arquivo ZIP local, lê o descriptor AIR, identifica package/version, bibliotecas ARM64 e SWFs embutidos, e marca `NarutoAir.swf` como bootstrap AIR de inspeção (não tenta executá-lo como Flash Player). O APK não é enviado ao Worker.

## Fontes Android verificadas

Repositório: [W2CAPITAL/Naruto-online-mobile-](https://github.com/W2CAPITAL/Naruto-online-mobile-), branch `main`, commit `542a715151c4b0c284fe8b889cad5b74b55a3431`.

- README e arquitetura: [README.md](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/README.md), blob `93c03392f84ff9363e6666f32ea880ed9c1065e0`.
- Descriptor AIR: [NarutoAir-app.xml](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/NarutoAir-app.xml), versão de fonte 1.3.18.
- [BrowserLoader.as](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/src/br/davi/narutoair/compat/BrowserLoader.as): intercepta cargas Loader de SWFs oficiais, baixa via URLStream, preserva parâmetros e importa bytes adaptados; limite por SWF de 32 MiB.
- [BrowserResources.as](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/src/br/davi/narutoair/compat/BrowserResources.as): resolve somente a origem oficial `cdnnaruto-pt.oasgames.com`, mantém versão e query, normaliza caminhos e conta recursos pendentes/concluídos/erro/fechados.
- [BrowserSocket.as](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/src/br/davi/narutoair/compat/BrowserSocket.as): deriva de `flash.net.Socket` e preserva o transporte TCP, host, porta e bytes de protocolo.
- [ClientLoadScheduler.as](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/src/br/davi/narutoair/compat/ClientLoadScheduler.as): limita downloads simultâneos a dois e aplica marca de pressão de 8 MiB para importações, pausando em segundo plano.
- [BrowserSound.as](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/src/br/davi/narutoair/compat/BrowserSound.as): conserva Sound nativo e resolve URLs externas.
- [MobileInputBridge.java](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/bridge-src/br/davi/narutoair/portal/MobileInputBridge.java): converte toques/teclas em eventos enviados à superfície AIR Android.
- [GraphicsBridge.java](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/bridge-src/br/davi/narutoair/portal/GraphicsBridge.java): altera a superfície AIR, escala e dica de atualização; FSR é um caminho GLES opcional, não uma API de navegador.
- [AudioDiagnostic.java](https://github.com/W2CAPITAL/Naruto-online-mobile-/blob/main/bridge-src/br/davi/narutoair/portal/AudioDiagnostic.java): coleta snapshot de diagnóstico de áudio após ação explícita.

### Proveniência das versões

O README da base pública descreve 1.3.18. O relatório de entrega Play de 11/12 documenta um APK Android 1.3.21-Play, montado a partir do APK 1.3.20 fornecido e de fontes públicas 1.3.18, com portal nativo/runtime AIR preservados e 19 classes Java recompiladas. O relatório registra o binário `BNO-Android-1.3.21-Play.apk`, 12.798.900 bytes, SHA-256 `037cb8a57e1450789804d4f06075ef00d68f5db1ff5e4f812366255d8d249df1`. A Biblioteca atual não contém o APK binário 1.3.21/1.3.23; não declarar inspeção binária da versão mais nova sem receber o arquivo. A conversa anterior registra a evolução até 1.3.23 e que a primeira missão ainda precisava de validação em aparelho.

## O que o APK demonstra

1. O portal BR é uma etapa WebView separada do runtime do jogo.
2. O cliente Flash/AVM2 é carregado depois, dentro do AIR Android.
3. O cliente baixa `entry.swf` e módulos adicionais do CDN conforme navegação, telas e batalhas.
4. O adaptador Android observa downloads, imports, MapInfo, sockets e áudio sem gravar credenciais ou conteúdo de sessão nos diagnósticos.
5. A tela de jogo usa a superfície AIR nativa e pontes Android para toque, teclado, áudio e gráficos.

O APK é, portanto, uma referência de comportamento e diagnóstico; não contém todos os recursos do jogo. A captura anterior documentou 57.806 caminhos declarados e 8.344.500.149 bytes, enquanto a captura Android continha 662 caminhos; a comparação PC/Android de 14/12 totalizou 1.633 caminhos únicos, 2,82% do catálogo. O relatório Play anterior registrou 667 arquivos de recursos (50.347.024 bytes) e apenas quatro descritores de mapa na pasta de cenas dessa captura. Não usar essa amostra como cobertura total.

## Por que não executar o APK dentro do navegador

- APK é um pacote Android (DEX, bibliotecas nativas, descriptor AIR e recursos), não uma página HTML.
- O wrapper `NarutoAir.swf` depende do runtime Adobe AIR e extensões nativas Android. O Ruffle é um emulador de Flash Player; seu suporte AIR-only é limitado e não substitui o runtime/ANE do APK.
- O cliente também usa `flash.net.Socket` nativo TCP. Uma página web não ganha sockets TCP arbitrários; uma ponte WebSocket/TCP seria outro serviço, com autenticação, protocolo, autorização do servidor e testes próprios.
- O APK usa Stage3D/OpenGL ES e uma Surface Android. O navegador precisa de outra implementação de renderização e entrada.
- O login oficial e cookies não devem ser copiados do APK para o Web Lab. A primeira prova não lê perfil, cookies, local storage, credenciais ou URLs de sessão.

## Como o Web Lab usa o APK agora

- Aceita `.apk` como contêiner ZIP, além de `.zip` e `.swf`.
- Lê localmente `META-INF/AIR/application.xml` (quando presente) para mostrar id, nome e versão.
- Conta bibliotecas `lib/arm64-v8a/*.so` e lista SWFs seguros.
- Marca `NarutoAir.swf` como bootstrap AIR e não o executa no Ruffle Flash Player.
- SWFs de cliente/efeitos que forem fornecidos separadamente podem ser testados isoladamente.
- Não existe endpoint de upload; a importação permanece na aba do usuário.

## Bloqueios conhecidos a resolver antes de tentar jogo online completo

| Componente | APK/AIR | Web Lab atual |
|---|---|---|
| Portal BR | WebView Android | Não integrado; deve abrir separado |
| Loader/AVM2 | AIR nativo e adaptador de bytes | Ruffle Flash Player, AVM2 parcial |
| Dependências SWF | URLStream + resolvedor de build/CDN | ZIP local; sem filesystem virtual |
| TCP do jogo | Socket nativo | Sem transporte TCP |
| Input | Touch/KeyEvent nativos | Pointer/touch browser |
| Stage3D/FSR | AIR Surface + GLES | Canvas/WebAssembly Ruffle |
| Áudio | Sound AIR + ponte Android | Áudio do Ruffle ainda não validado |
| Login/sessão | Portal oficial e cookies do app | Não integrado e não copiado |

## Cloudflare e custo

O Worker é público no `workers.dev`, sem Cloudflare Access/Zero Trust, sem R2 e sem cartão. A página é pública e contém apenas a interface e o player; os APKs, ZIPs, SWFs, recursos do jogo e logs permanecem no navegador do usuário. O Worker não aceita POST/PUT e não possui upload. Qualquer pessoa que conheça a URL poderá abrir o laboratório, mas não receberá os arquivos locais de quem o utiliza.

## Testes e pendências

- Node tests verificam classificação de arquivos, path traversal, dados sensíveis, extensão APK/ZIP, detecção de `NarutoAir.swf` e leitura do descriptor AIR.
- A suíte deve ser executada em CI após cada alteração.
- Ainda falta abrir um APK real no navegador e comparar o metadata parse com o descriptor presente no binário.
- Ainda falta testar SWFs reais de entrada/módulos com Ruffle e registrar erros AVM2/API.
- Ainda falta resolver dependências locais e estudar, separadamente, a possibilidade de transporte web autorizado. Não declarar login, batalha ou primeira missão funcionais.

