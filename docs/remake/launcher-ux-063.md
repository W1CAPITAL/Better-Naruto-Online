# BNO — redesign do launcher e overlay de jogo
14/12/2026. Proposta de UX/UI, não alteração de executável. Base inspecionada: build/play-win-063 (e2efffdd673f2862b734ab674a6fdb8862e78b65), feature/play-win-063-effects. Preservar as melhorias posteriores, não recriar handlers. A release pública constatada é Windows 0.5.5 / Android 1.3.23.

## Direção visual: Festival da Folha
Paleta: fundo #0C1521, superfície #132337, borda #30435B, texto #F0F4F5, dourado #D8B574, vermelho #B44E44 e jade #79C6B0 para estados positivos. Usar Segoe UI (sistema) e títulos de personalidade japonesa apenas em artes/heading, com fontes locais/licenciadas. Cenários/ilustrações existentes no acervo privado, sem gerar novamente por estética. Arte larga no Painel, demais telas limpas e legíveis; sem blur em tempo real, gradientes pesados, animações contínuas ou texturas por cima de texto. Um único destaque principal por tela, hierarquia consistente, espaçamento 8/12/16/24, foco de teclado, texto com contraste AA, preferir ícone + texto e estado não dependente de cor.
Layout desktop: título e região/estado no topo; navegação lateral recolhível; conteúdo elástico com largura mínima compatível com 1024×768, 125–150% DPI, rolagem localizada; rodapé discreto com versão e suporte. Botão Jogar predominante. No jogo integrar viewport sem margens inúteis, tela cheia limpa; overlay BNO separado do conteúdo do jogo, nunca desenhar sobre interface original salvo composição autorizada e validada. Android: mesma linguagem visual, navegação adaptada e controles recolhíveis; não transportar opções D3D11 ao Android.

## Abas (existente → reorganização)
- Início (dashboard): hero com cenário já preparado e CTA Jogar/Continuar conforme estado real; instalação, versão, perfil de vídeo e estado do tema; atalhos para Instalação, Recursos, Servidores e FPS. Sem inventar jogadores, atividade ou progresso.
- Jogo online (game): modo integrado/separado, iniciar/continuar, buscar janela, tentar nova abertura sem encerrar processo original, lista oficial de servidores, F11, FPS/imagem, copiar logs, salvar TXT, status da sessão e linha do tempo quando sem janela. Cliente oficial conserva login, seleção de servidor e gameplay. Sem capturar senha, token ou cookie. Estado loading/erro com ação concreta; sem falso login. A sessão ocupa todo o conteúdo; navegação e diagnóstico recolhíveis.
- Estúdio visual (studio): subabas Cenários, Mapas, Ninjas/vestes, Retratos, Animações/Jutsus, Música; reutilizar seletor de perfil de cache, atualizar/localizar cache, original/substituto, tema geral/individual, categorias Luta/Vila/Veste/Ficha/Retrato, comparação e fila. Mapeamento real por ID e versão/hash; timeline MME, efeitos e edição por quadro; relatório, limpar escolhas, aplicar ao cache com jogo fechado, restaurar tudo com confirmação e jogar online. Não substituir arte funcional por imagem de layout estática. Mostrar contagem real e recursos incompatíveis com motivo. Tema Natal automático compatível por padrão; restaurar desliga aplicação automática conforme implementação.
- Campanha offline (offline): A última lanterna; iniciar/continuar, mapa 3 regiões/12 missões, torre, loja, perfis, som, opções, navegação, combate, pause/sair e velocidades próprias 1×/2×/3×; manter progresso SQLite. Sem misturar atributos do modo local com conta oficial.
- Biblioteca de recursos (resources): catálogo/cache PC/pasta/ZIP/JSON; busca por caminho, versão e categoria quando validada; filtros Todos/Identificados/Falhas/Recuperados/Sem registro; tabela virtualizada/paginada com bytes declarados e observados, prévia e detalhes; exportar ZIP/imagens/JSON sem credenciais. 57.806 caminhos catalogados não equivalem a arquivos baixados. Reaproveitar inventory_view.
- Central ninja (events/central BR): 0.6.3 abre Central-BR.html no navegador, sem acesso à conta, e agenda local manual. Integrar com experiência consistente, preservar versão externa funcional até substituição testada. Subabas agenda, eventos, farm, formação, progressão, dicas, rotina; histórico de fontes, nível/servidor/requisitos verificados, calculadoras e plano de metas. Nenhum saldo/horário inventado. Rotinas online apenas por recursos nativos e autorizados, assistência manual quando necessário; offline integral. Não expor compra, sorteio ou gasto irreversível sem autorização.
- Desempenho (nova aba, reúne Presentation.settings): perfis Direto, Leve, Só FPS, Batalha, Arena Luar, Natal, Remaster UHD; meta 30/45/60/90/120/sem limite; resolução de renderização, nitidez RCAS, upscale FSR1 até 4K, interpolação, contraste, HUD e comparação. Painel de métricas medidas, captura/saída/gerados, resolução, tempo de quadro e modo de fallback; CPU/GPU/RAM/VRAM somente via medição implementada. Perfis adaptativos propostos, não função existente. Não atrelar FPS alto automaticamente a 4K; separar ajustes, custo previsto e estado efetivo. Preservar as semânticas atuais na migração; se alterar comportamento de change_fps, testar regressões e comunicar.
- Instalação e diagnóstico (installation): descoberta/seleção da pasta, verificar 16 componentes essenciais, versões BNO/cliente/CEF, ausências, abrir pasta, logs/TXT, iniciar. Atualização/rollback de BNO como fluxo futuro assinado e com hash, sem atualizar arquivos proprietários às cegas. Recuperação Android/Windows conforme build. Separar diagnóstico de download.
- Configurações (settings): preferências persistentes via SettingsStore; integrado/separado, auto fullscreen, Natal automático, tema/idioma quando implementado, FPS/HUD/interpolação/cor/nitidez/upscale, retomada 2×/3×, atalhos existentes, ajuda/repo/servidores. Exportar/importar preferências somente se esquema validado (proposto). Não armazenar login. Acessibilidade, redução de movimento e navegação por teclado como melhorias.
- Atualizações (seção em instalação, proposta): versão instalada vs release verificada, changelog, download e verificação SHA-256, progresso/erro/repetir, rollback preservando arquivos e arte local. Sem anunciar atualização disponível sem consulta. Manter APK e EXE separados.

## Overlay dentro do jogo — desenho de interação

Reutilizar Presentation._bar, DisplayHud, poll e métodos atuais; evitar duplicação de engines. O overlay permanece fora da captura e some ao perder foco. HUD não interativo é click-through; painel aberto recebe apenas cliques nas áreas de controle. Mostrar no centro da borda superior uma alça pequena BNO + perfil + FPS de saída (real medido ou —); acessar também por teclado e toque no Android. Painel com largura limitada ao viewport e rolagem/colunas em resolução pequena; sem sobrepor áreas de combate quando fechado. Abrir por mouse no topo, clique na alça ou atalho configurável futuro. Recolher ao sair do painel, manter aberto quando pausado; opção fixar é proposta. Esc fecha só painel; F11 preserva função atual. Nunca bloquear clique no jogo fora do painel. Ao fechar só BNO, restaurar janela original e manter sessão conforme lógica existente.

Linha rápida: Direto (desliga auxiliar), Leve (um passe nativo; sem FG/FSR), 30/45/60/90/120/sem limite (meta de saída), Tela cheia F11. Sempre exibir o alvo e a medida efetiva separados; saída 60 não prova simulação 60.
Grupos expansíveis:
1. Imagem: Arena Luar, Natal, Batalha + FPS, Remaster até 4K (F6), nitidez RCAS, cor/contraste, comparação esquerda/direita, F10 filtros. Não mostrar pacote de cenário como disponível quando ausente. 4K significa superfície interna até 3840×2160, não textura nativa.
2. Fluidez: taxa alvo, interpolação, saída fonte/gerada/medida, pausa FG, modo adaptativo (proposto). Preservar fallback documentado: <20 FPS e ocupação da rotina >62% em duas medições desliga filtros; não rotular ocupação da rotina como GPU total. Novo seletor de FG independente exige teste, pois hoje 60/90/120/sem limite no atalho liga FG.
3. Leitura: F7 pausar/retomar imagem (jogo e áudio continuam); F8 escolher retomada de vídeo 2×/3×, F9 descartar atraso/ao vivo. Mostrar estado e atraso de vídeo. Bloquear clique na imagem atrasada conforme proteção existente. Nunca confundir com 2× nativo do combate ou velocidade offline.
4. Janela/diagnóstico: F11 entrar/sair tela cheia; mostrar/ocultar FPS, copiar logs, salvar TXT (atalhos propostos no overlay que chamam handlers existentes), abrir configurações, fechar só BNO (confirmação clara). Alternativa a filtros: Direto, sempre acessível. Sair do jogo é diferente de sair de tela cheia e fechar BNO.
5. Rotina (futuro, discreto): status/atalho da central, lembrete, parar; Auto e 2× do jogo quando controles nativos disponíveis e autorizados, sem bot competitivo ou alteração de lógica. Nunca usar F8 como 2× da batalha. Não mostrar rotinas como implementadas.

## Mapeamento técnico
| Controle | Fonte/handler existente | Estado |
|---|---|---|
| Jogar | launcher.py on_play | existente |
| Procurar/verificar/abrir pasta | on_browse, on_scan, on_open_game_folder | existente |
| Buscar janela/tentar nova abertura | _try_embed_game_window / _reopen_client | existente |
| Logs | on_copy_diagnostic, on_save_diagnostic | existente |
| Central BR/agenda | _open_br, EventStore, on_add_event, on_remove_event | existente, planejamento manual |
| Perfis/tema | Studio / automatic.py / cosmetics.py / jutsu.py | existente, dependente de assets |
| 30/45/60/90/120/ilimitado | Presentation.change_fps, FPS_COMMANDS | existente |
| Direto/Leve | stop, light | existente |
| Arena Luar/Natal/Batalha | arena, activate(ARENA|WINTER), battle | existente, requisitos de pacote |
| Contraste/comparar | contrast, compare | existente |
| F6/F10 | remaster, toggle_effects | existente |
| HUD | toggle_hud, DisplayHud | existente |
| F7/F8/F9 | pause_video, change_rate, live | existente, só vídeo |
| F11 | toggle / set_full | existente |
| Configurar vídeo | Presentation.settings / flags / DEFAULT_SETTINGS | existente |
| Fechar só BNO | app.close | existente |
| Performance adaptativa, métricas de hardware, pin do painel, central regional completa | novos componentes | proposta |

## Critérios de aceite
- Cada botão chama ação real ou fica desabilitado com motivo/estado pendente; não apresentar métricas simuladas como reais. Não retirar nenhuma das oito abas antigas ou opções de vídeo.
- Testes de persistência e migração SettingsStore; alternar cada FPS/perfil/HUD; F6–F11; recuperar após sobrecarga e perda de foco; saída de tela cheia; fechar apenas BNO; janela separada/integrada e retomada; comparar vídeo; bloquear clique atrasado, manter áudio/relógio do jogo; logs sem credenciais.
- Verificar 1024×768, 1366×768, 1920×1080, 4K e 100/125/150% DPI; não cortar barra; teclado, contraste e layout reduzido. Sem janelas vazias, foco roubado, hitboxes desalinhadas ou travamentos ao trocar de aba. Medir antes/depois em hardware modesto, manter dependências atuais se possível. Testar Android 1.3.23 e adaptar controles de portal, scraper (pausar/retomar/limpar/copiar/salvar), logs, recarregar, servidores, avisos e recuperação de mapa; não portar shaders/funções de desktop sem suporte.
- Executar testes existentes e regressões do redesign (unittest/smoke, BnoDisplay --window-test; testes de Android), validar jogo real, só então publicar. Esta especificação não é prova de integração.

## Retomada
Ler apenas este documento e os módulos afetados. Não redesenhar recursos de jogo já feitos. Preservar 0.6.3 e seus patches novos, separar UI/view-model de handlers atuais, reutilizar assets do acervo, testar por aba. Atualizar compact e checkpoint com fatos.