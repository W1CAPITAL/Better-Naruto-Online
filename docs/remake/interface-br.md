# Ícones da interface BR

A revisão Windows 0.6.7 aplica o tema visual aos ícones PNG que o cliente BR carrega separadamente. O cache é atualizado com o cliente fechado durante a preparação de **Jogar online**, se **Aplicar Natal automaticamente** estiver ligado. Para carregar um conjunto novo de ícones, visite as funções do jogo e depois saia e abra-o novamente pelo BNO. **Visual e música → Restaurar** recupera os arquivos que o BNO aplicou.

O tratamento adiciona contorno frio nas bordas opacas dos ícones maiores, ajusta luz e sombra e conserva as cores de destaque dos símbolos. As dimensões, a máscara de transparência e o número de bytes ficam iguais. Para ícones indexados que não comportam a moldura no espaço existente, muda a paleta mantendo os índices e a transparência. O BNO verifica o arquivo antes de escrever, guarda o original e restaura apenas a revisão que ele aplicou.

| Área | Cobertura nas três exportações conferidas |
| --- | ---: |
| Inventário e itens | 162 ícones |
| Habilidades | 50 ícones |
| Atributos de ninja | 18 ícones |
| Total | 230 entradas distintas por caminho e hash |

O manipulador também reconhece os caminhos documentados de ícones de manual, masmorras, artefatos, arena, mapa e NPCs. A cobertura corresponde aos PNGs encontrados, e não mede todos os ícones do jogo.

Os botões de navegação, as janelas principais e os estados de interação pertencem aos módulos SWF de interface. Os arquivos capturados de `flash/hud/mainUI.swf`, `flash/hud/HudPlugin.swf` e `flash/battle/ui.battle.swf` têm um cabeçalho diferente dos SWFs editáveis pelo BNO. Esses módulos permanecem pendentes de uma fonte editável e de teste no cliente. Os ícones PNG que aparecem nos botões de habilidade usam o tratamento acima. A aplicação e a restauração foram testadas em cópias do cache. Ainda falta confirmar a apresentação em partida no BR.

[Resultados de verificação](verification-interface-br.json)
