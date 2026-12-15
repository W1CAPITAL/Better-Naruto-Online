# BNO Web Lab — Lote 02 (APK como referência; hospedagem pública local-only)

## Resultado desta rodada

A primeira versão do BNO Web Lab foi ampliada para aceitar **SWF, ZIP e APK Android** como arquivos locais. O APK é reconhecido como contêiner ZIP; a aplicação tenta ler `META-INF/AIR/application.xml`, extrai id/nome/versão, conta bibliotecas ARM64 e lista SWFs embutidos. `NarutoAir.swf` é marcado como bootstrap AIR para inspeção e não é executado no Ruffle Flash Player.

A página deixa claro que é pública, não exige Cloudflare Access/Zero Trust, não usa R2 e não recebe uploads. Arquivos permanecem no navegador local. A versão de Worker foi atualizada para servir o HTML/CSS/JS e o filtro de segurança com cabeçalhos CSP e sem endpoint POST/PUT.

## APK como referência técnica

A análise detalhada está em [bno-mobile-reference-for-web.md](bno-mobile-reference-for-web.md). O projeto Android usa portal BR em WebView, AIR/AVM2 e Stage3D, resolvedor de recursos, Loader/URLStream, sockets TCP nativos, pontes Android para input/áudio/gráficos e fila de carregamento. Isso é uma referência útil para mapear os recursos e o fluxo do jogo, mas o APK não é executável dentro do navegador e não pode ser tratado como um SWF isolado.

A base pública W2 consultada está em 1.3.18. O relatório Play anterior documenta 1.3.21-Play. A conversa registra evoluções posteriores até 1.3.23, mas o APK binário mais recente não está na Biblioteca desta rodada; a tela de importação permitirá inspecionar o APK real localmente quando for selecionado.

## Implementação

- `play/web-lab/index.html` — interface pública, importação SWF/ZIP/APK e painel de referência Android.
- `play/web-lab/styles.css` — estilos do painel APK e identificação do bootstrap AIR.
- `play/web-lab/config.js` — Ruffle explicitamente em modo Flash Player; networking desativado.
- `play/web-lab/app.js` — importação local, leitura APK/descriptor, listagem de SWFs e bloqueio de execução do wrapper AIR.
- `play/web-lab/security.js` — validação de caminhos, exclusão de dados de perfil e reconhecimento de APK/ZIP/AIR.
- `play/web-lab/worker.js` — Worker estático público, sem endpoint de upload.
- `play/web-lab/tests/security.test.js` — testes de caminhos, dados sensíveis, APK/descriptor, Worker e ausência de upload.
- `.github/workflows/bno-web-lab.yml` — syntax check e testes Node.

## Segurança e privacidade

- O Worker só responde a GET/HEAD para caminhos fixos; POST/PUT retorna 405.
- O Worker não recebe bytes de APK, ZIP ou SWF.
- O APK/ZIP é lido com JSZip dentro da aba do navegador.
- O filtro rejeita caminhos absolutos, traversal, Cookies, Login Data, Web Data, History, Local Storage, Session Storage, IndexedDB, caches de perfil e bancos locais.
- O Worker usa CSP, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex` e não permite framing.
- O hostname `workers.dev` é público: qualquer pessoa que conheça a URL pode abrir a ferramenta, mas não consegue acessar arquivos locais de outro usuário. Não publicar recursos do jogo nem o APK no Worker.
- Cloudflare Access/Zero Trust e R2 permanecem desabilitados. Não exigir cartão nem ativar produto pago.

## Testes

- Teste RED: workflow `49552534510` falhou como esperado antes de implementar as funções APK.
- Testes após a implementação: workflow `49552801498` passou.
- Testes do Worker e importação local: workflow `49553169466` passou.
- Syntax checks de `app.js`, `security.js` e `worker.js`, além da suíte Node: workflow `49553192423` concluído com sucesso.
- Os testes não substituem a inspeção de um APK real nem a reprodução de um SWF do jogo.

## Limitações de compatibilidade

- Ruffle emula Flash Player, não o runtime AIR nativo do APK. O suporte a classes AIR é limitado.
- O jogo usa transporte TCP nativo no APK; navegador não oferece socket TCP arbitrário. Não há ponte TCP/WebSocket nem login implementados.
- O Ruffle recebe SWF bytes, mas o resolvedor de dependências relativas ainda não está implementado.
- `allowNetworking: none` mantém a prova segura e impede o cliente online; não declarar login, vila, mapa, batalha ou primeira missão funcionais.
- O APK de referência pode ter bugs próprios: lentidão, falha de primeira missão, recursos ausentes e transições de mapa ainda precisam de validação em dispositivo real.

## Cloudflare

Conta: `Corporacaow1capital@gmail.com's Account`  
Subdomínio: `corporacaow1capital`  
Worker pretendido: `bno-web-lab`  
URL esperada após implantação e ativação do workers.dev: `https://bno-web-lab.corporacaow1capital.workers.dev/`

**Estado de publicação:** Worker `bno-web-lab` implantado com sucesso e subdomínio `workers.dev` habilitado/relido pela API em 15/12/2026. Deployment ID `1fcc434d239345268c868393204279b3`; tag `fa02a327817b4d9cbbc649cc67123cea`; Worker ETag `80c4cb4d463477a8b2dfa7bab095e60c21efc0cbd4d0d78f3eade3393866fe41`. URL pública: [https://bno-web-lab.corporacaow1capital.workers.dev/](https://bno-web-lab.corporacaow1capital.workers.dev/). O deploy e a ativação do subdomínio foram confirmados pela API Cloudflare; a leitura externa da página pelo navegador de teste não ficou disponível nesta sessão, então ainda falta smoke test visual real. R2 e Access não foram habilitados.

## Commits desta etapa

- APK support/security: `97550808e879685c0d2c46c1dce51a7f927c1c1f`
- app APK parser: `ff3e580fc6019965cc9e863bedef0dcb62b98645`
- UI APK reference: `bb58e1df1a1d780ae9b4944cde37b11fb6b6aa90`
- CSS APK panel: `6dd1ec0c35b67af1db8bd2435fe944724764885a`
- Ruffle Flash Player pin: `f8070045b691475863e069ce5c3c049f55fc7ba3`
- Worker public shell: `d284aa7315892cf1f1a273a256006dfde490f68e`
- Worker tests: `8f3ce090e211beb9478876021f0164529996841c`
- CI syntax checks: `d312b89bd84ae6dee08819853276409b36409159`

Último commit da branch nesta rodada: `6a7be010f7f6665cef83d7af2b82786183dc07fb` (plano atualizado com tarefas concluídas e pendências reais).\n\n## Próximo passo

Implantar o Worker em `workers.dev` sem Access/R2, verificar os caminhos GET/HEAD e testar o site no navegador. Em seguida, o usuário seleciona o APK local no Web Lab; se quiser que o agente analise os bytes exatos, anexa o APK nesta conversa (sem dados de perfil ou sessão). Depois, importar o SWF de entrada e os módulos de uma captura de recursos autorizada para testar Ruffle e registrar incompatibilidades.
