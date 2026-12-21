# Referências e evolução do S1 Luna

## Projetos sugeridos para o cliente Windows

- [Rotten Souls](https://github.com/igorjohn/rotten-souls) é um jogo de ação em terceira pessoa no navegador. O código tem licença MIT. A trava de alvo e a alternância entre perfis gráficos são referências diretas para o Luna. No Vale, **R** fixa a câmera e o servidor orienta o personagem para um alvo elegível.
- [BreadbinEngine](https://github.com/CornflakeWoof/BreadbinEngine) e [NovemberDev](https://github.com/NovemberDev/novemberdev_soulslike_darksouls_godot) usam Godot e publicam código MIT. São referências de controle e composição de golpes. [Bright Souls](https://github.com/leotgo/bright-souls) e [Gigadros](https://github.com/Gigadros/SoulsLike) são protótipos em Unity. O Luna conserva a simulação online em JavaScript para compartilhar a mesma campanha entre navegador e executável.
- Os repositórios de [Storm 2](https://github.com/Masterllgod/naruto-storm-2-port-nativo), [Generations](https://github.com/masterllgod/naruto-storm-generations-port-nativo) e [Revolution](https://github.com/Masterllgod/naruto-storm-revolution-port-nativo) tratam de ports. [Proton](https://github.com/ValveSoftware/Proton) trata de compatibilidade de jogos Windows no Linux. O cliente Windows do Luna usa o renderizador WebView2.
- [NARUTO-HandSignDetection](https://github.com/Kazuhito00/NARUTO-HandSignDetection) demonstra visão computacional para gestos. [xaringan](https://github.com/yihui/xaringan) é um pacote de apresentações em R. Nenhum modelo de reconhecimento é exigido para os controles do Vale.

## Referências novas da vila e da animação

Os dois MP4 recebidos depois da primeira análise reutilizam os nomes dos arquivos anteriores. Os vídeos mais recentes duram 2 min 04 s e 10 min 17 s. Ambos são 640 × 360 a 30 fps. A decodificação cobriu a duração dos dois vídeos. A inspeção visual combinou amostras distribuídas na linha do tempo e trechos a oito imagens por segundo.

| Referência | Detalhe observado | Aplicação no Vale da Vigília |
|---|---|---|
| `videoplayback (1).mp4`, trechos a partir de 00:03, 00:39, 01:03 e 01:16 | A luz quente recorta as silhuetas. A câmera mostra a troca de apoio dos pés e a preparação do braço antes do choque. Os planos próximos alternam com o pátio aberto. | Piso de pedra, árvores de copa dourada e espaço para ler a postura. A câmera aponta o pátio no começo da prova. O adversário prepara o golpe antes da janela de aparo. |
| `videoplayback.mp4`, trechos a partir de 00:40, 02:32, 05:14 e 09:22 | A preparação concentra o olhar nas mãos. O efeito de impacto marca a direção do movimento. O trecho de produção mostra como pórticos e árvores separam os planos da cena. | A prova começa por uma conversa e chega a um duelo de ação. O trajeto usa portão, pavilhão e muralha baixa para orientar o olhar. O contra-ataque tem uma janela própria no servidor. |
| `Hidden Leaf Village - Complete.zip` | 671 entradas, com modelos Blender, Collada e FBX e texturas PNG e DDS. A listagem do arquivo não contém licença ou créditos. | A composição serve de referência para o percurso entre vila, entradas e pátios. A geometria e as texturas do ZIP ficaram fora da versão distribuída. |

Entrada, treino, primeira missão e ameaça regional são referências de ritmo narrativo. A Prova do Cedro, Téo, a patrulha e o Zelador da Vigília compõem o primeiro capítulo do Luna. As cenas, falas e o mapa são próprios do Vale.

## Material da primeira análise

| Arquivo | Verificação | Aplicação ao Luna |
|---|---|---|
| `videoplayback (1).mp4` | Elden Ring, 2 h 06 min 23 s, 640 × 360 a 30 fps. Decodificação integral e revisão visual da linha do tempo, com sequências de ação a cada 100–200 ms. | Chefes com antecipação e recuperação entre golpes. Pontos de descanso que preservam o caminho já conquistado. Aparência editável com prévia e comparação de equipamento. |
| `videoplayback.mp4` | Naruto Online mobile, 43 min 45 s, 640 × 360 a 30 fps. Decodificação integral e revisão visual da linha do tempo, com sequências de combate, exploração e resgate. | A missão mantém o cenário e os adversários do trecho narrativo. A abertura, o impacto, os efeitos e o retorno à formação têm momentos legíveis. O resultado mostra critérios e itens antes de devolver o controle ao mapa. |
| APK Naruto Online mobile | Manifesto `com.tencent.hyrzol`, versão 3.85.92, SDK mínimo 26, 7.969 entradas. Integridade do arquivo verificada. | Referência técnica para separar executável, recursos pesados e conteúdo em cache. |
| XAPK Era of Sepia | Manifesto `com.erasepia.nd`, versão 1.0.17, SDK mínimo 22. Conteúdo distribuído em APK principal, arquitetura e pacote de recursos. Integridade do XAPK e dos três APKs internos verificada. | Referência de empacotamento e distribuição. |
| Captura do chat do Luna | Um perfil de nível 6 aparecia com força ainda não publicada. A consulta ao D1 encontrou dois saves e apenas um com o campo preenchido. | A força foi calculada a partir da formação do perfil legado. Ambos os saves agora têm força publicada. |

A revisão visual é amostral. A decodificação percorreu a duração inteira. A análise dos pacotes é estática e cobre a estrutura, os manifestos e a integridade. As mecânicas e recursos novos do Luna serão originais.

## Sequências de referência

- No vídeo de Elden Ring, o começo até 37:00 cobre classe inicial e aparência. Entre 50:00 e 60:00 a rota ensina ações antes da saída para o mundo. Entre 65:00 e 85:00 a aproximação do chefe deixa tempo para observar a investida e reagir. Entre 90:00 e 95:00 os encontros em corredores mostram o peso da distância e da recuperação. Em 102:01–102:06 há uma pausa para diálogo e progressão. Em 109:55–110:00, o ponto de descanso é ativado junto de uma rota de exploração. Em 117:49–117:54, o equipamento escolhido atualiza a comparação antes da confirmação.
- No vídeo mobile, 00:52–01:00 mostra o intervalo entre o aviso e o efeito. Em 03:39–03:47, as equipes permanecem no cenário da escola. Em 18:55–19:00, um efeito anterior permanece visível durante a mudança de rodada. Em 24:55–25:00 surgem os critérios, os itens e o retorno ao mapa. Em 31:55–32:00, o resgate em lote apresenta todos os resultados. Em 37:00–37:05, o término do combate leva à cena seguinte. Em 40:55–41:00, a formação permanece legível com mais unidades.

## Prioridades

1. **Encontros e presença.** O alvo clicado, o cenário, a equipe, o estado da missão, o resultado e o crédito precisam concordar. O jogador deve ver as outras contas no diretório e no ranking. A 1.5.1 alinhou as patrulhas verificadas. A 1.5.2 reparou a força dos perfis antigos.
2. **Motor de combate no S1.** A Vigília tem três duelos originais, estados de combate persistidos, postos de descanso e prêmio de conclusão único. A segunda etapa é migrar formações, iniciativas, esotéricas, passivas, estados e resultados do motor antigo para a execução no servidor. O cliente deve animar as ações confirmadas e permitir recuperar uma sessão interrompida.
3. **Campanha e mundo.** Usar o motor comum em mapas originais conectados por atalhos, com capítulos ordenados, elite e chefes opcionais. Missões começam no ponto narrativo correto. Inimigos usam formações regionais e os resultados exibem XP, moedas, fragmentos e itens efetivamente concedidos.
4. **Elenco e atividades.** Integrar personagens originais, personalização persistente, animações e técnicas que o motor executa de fato. Ampliar progressão de equipamentos, loja, invocações, calendário e automação reaproveitando o mesmo inventário e os mesmos recibos do S1.
5. **Distribuição.** Manter instalador Windows e atualizador verificáveis. Medir o tráfego dos recursos e a duração de cada etapa de login e carregamento. O serviço online e os pacotes de atualização funcionam com o computador do proprietário desligado.
