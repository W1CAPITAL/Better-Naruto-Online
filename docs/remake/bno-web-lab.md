# BNO Web Lab — Lote 01

## Resultado

Foi criada a primeira interface de laboratório para avaliar a compatibilidade dos SWFs BR com Ruffle/WebAssembly. O protótipo suporta seleção local de SWF e ZIP, listagem de SWFs no ZIP, filtro por caminho e carregamento de bytes no Ruffle. O conteúdo selecionado permanece na aba; o código não possui endpoint de upload.

## Arquivos

- `play/web-lab/index.html` — interface em português.
- `play/web-lab/styles.css` — visual responsivo.
- `play/web-lab/config.js` — Ruffle com execução de scripts externos desativada e networking desativado.
- `play/web-lab/app.js` — seleção local, índice ZIP, filtro de entradas sensíveis e player.
- `play/web-lab/worker.js` — Worker que serve os quatro arquivos como recursos estáticos com CSP e cabeçalhos de segurança.
- `docs/superpowers/specs/2026-12-15-bno-web-lab-design.md` — decisão de arquitetura.
- `docs/superpowers/plans/2026-12-15-bno-web-lab.md` — plano de implementação.

## Segurança da importação

O importador exclui caminhos absolutos, drive letters, segmentos `.`/`..`, arquivos de Cookies/Login Data/Web Data/History/Local Storage/Session Storage/IndexedDB e bancos SQLite/DB/log/journal. O ZIP é limitado a 512 MiB e 12.000 entradas; SWFs individuais são limitados a 64 MiB. O Worker não aceita POST/PUT e não oferece endpoint de upload.

## Testes

O workflow GitHub Actions `BNO Web Lab tests` executou com sucesso no commit do workflow `d32c924a3759557e0da428f8e998b7f50551d266` (run `49551094144`). A suíte Node cobre SWF em caminho BR, traversal/absolutos, Cookies, Local Storage, IndexedDB, Login Data, History, Cache, bancos locais e recursos normais.

## Estado Cloudflare

A conta conectada é `Corporacaow1capital@gmail.com's Account`, subdomínio Workers `corporacaow1capital`. O subdomínio workers.dev já existe. A API retornou que R2 ainda não está habilitado (`10042`) e que Cloudflare Access ainda não foi habilitado (`access.api.error.not_enabled`). Nenhum bucket, app Access ou Worker foi criado. **Não publiquei a página porque, sem Access habilitado, o protótipo ficaria público.**

## Limitações conhecidas

- O CDN do Ruffle é carregado por unpkg; a versão não foi empacotada localmente neste lote.
- O ZIP é lido localmente, mas o Ruffle recebe o SWF como bytes. Dependências relativas referenciadas pelo SWF ainda não são resolvidas por um filesystem virtual; a interface avisa sobre essa limitação.
- `allowNetworking: none` bloqueia tentativas de rede do conteúdo SWF durante o teste inicial. O jogo online, login e servidor oficial não estão implementados.
- A importação do ZIP não é envio ao servidor; nenhum recurso enviado pelo usuário foi publicado.
- O container de processamento desta sessão retornou `ClientError` ao tentar abrir `/mnt/data`; não foi possível validar os ZIPs locais anexados nem executar browser tests nesta rodada.

## Commits

- Branch: `feature/bno-web-lab`
- Base: `main` em `36e73153cc04573ba07d133970c93ad7ca729891`
- Design: `5f425e36321c09304cb28b6e328e256ea055f116`
- Plano: `4df9e292affc6db59c64ff7f85f18f747447e4a0`
- Interface: `35c9a26c31e3dc6c5af7c4e72ea7e88261e7432c`
- Estilos: `8afa65fb38b4bc765f02dd2731b31cc3957c75f3`
- Configuração Ruffle: `417870e62b6e52a12c97ca4052d404e60d59e149`
- Importador: `ff8e6b253131fc5ee1949837e189c99f3b044d44`
- Worker: `70c57788508e21d610694c5e27e8e5f15c784fd3`

## Próximo gate

1. Habilitar Cloudflare Access no dashboard da conta e confirmar política de identidade.
2. Repetir a implantação só depois de proteger o hostname por Access com allow exato ao e-mail da conta conectada.
3. Validar a resposta 302/403 sem autenticação e acesso autenticado.
4. Executar teste real de Ruffle com SWFs locais fornecidos e registrar compatibilidade AVM2, APIs não suportadas e erros.
5. Implementar resolvedor virtual de dependências locais; só depois considerar R2. Não publicar cache de perfil ou binários de sessão.
