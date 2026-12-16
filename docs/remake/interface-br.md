# Ícones da interface BR

## R8.7 • Imagem em tela cheia

O BNO aplica uma camada Direct3D à imagem do cliente integrado. O desenho do HUD usa amostras da própria arte. Um par de símbolos confirma a posição da carteira. Em combate o coração ocupa a extremidade da barra. Os ícones não interceptam cliques. A camada não lê os valores de força, HP ou saldo. Ficam preservados os arquivos Flash da interface.

| Grupo | Desenhos associados |
| --- | --- |
| 23 atalhos superiores | Eventos limitados, mensal, manual, treino diário, ranking, templo, teste shinobi, treino máximo, pódio, dimensão paralela, sobrevivência, ilusão, campeão, abundância, arena, caverna, tesouro, benefícios, arena 3v3, pergaminho, carteira, amuleto e pacote |
| 9 atalhos inferiores | Personagem, ninjas, elevar, guilda, jardim, armazém, loja, recrutar e fase |
| 4 indicadores | Força, saúde, cupons e lingotes |

O reconhecimento depende da escala nativa e da visibilidade. A barra precisa de um segundo atalho alinhado. Controles encobertos ou de eventos novos podem manter a arte original. A contagem descreve o conjunto identificado nas capturas do projeto. [Guia da revisão](atlas-r87.md)

## Imagens independentes das versões anteriores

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
