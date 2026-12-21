# Luna · Ecos da Brasa

O Vale da Vigília é o primeiro mapa da nova versão de ação. Entre com sua conta do S1 ou cadastre uma conta e escolha Guardião, Batedora ou Místico. Cada origem tem seu próprio equilíbrio de vida, vigor e dano. [Abrir o mapa](https://luna-s1.corporacaow1capital.workers.dev/ecos/)

## Windows

Use [Luna-Ecos-da-Brasa.exe](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/luna-ecos-windows-v1.0.0/Luna-Ecos-da-Brasa.exe) no Windows 10 ou 11 de 64 bits. O executável abre o renderizador numa janela própria e carrega a versão publicada no S1. Ele inclui o .NET e o instalador oficial do WebView2, executado apenas quando o runtime está ausente. O WebView2 mantém a sessão do jogo num perfil local dedicado. O progresso fica no S1.

Para compilar, execute `pwsh -File desktop/build.ps1` com o SDK do .NET 8. A saída inclui um executável e o SHA-256 em `desktop/dist`. O parâmetro `--check` confere a abertura da página e do WebGL numa sessão temporária. A publicação do Windows é independente da distribuição do cliente anterior.

## Como jogar

| Entrada | Ação |
| --- | --- |
| WASD ou setas | Andar |
| Arrastar com o botão direito | Girar a câmera |
| Botão esquerdo ou F | Atacar |
| Espaço | Esquivar |
| Q | Aparar |
| E | Falar, descansar ou tocar o sino |
| R ou botão do meio | Travar e soltar o alvo |
| M | Abrir o atlas e ver a posição atual |

Fale com Íria na entrada e siga ao pátio. A Prova do Cedro ensina a reconhecer a preparação do golpe de Téo, aparar perto do impacto e atacar enquanto a guarda está aberta. A patrulha se abre ao vencer a prova. Afaste três cães de cinza e siga até o arco. O santuário permite retomar a partir daquele ponto. O Zelador do Arco invoca ecos que se movem e atacam. Quando o chefe se prepara, é possível esquivar ou aparar no momento do impacto para abrir a guarda. Depois da vitória, volte até Íria.

O Vale tem uma vila, uma trilha de pedra, árvores de outono e um curso d'água. O atlas ilustra a região jogável e mostra onde você está. O modo leve conserva os modelos humanoides animados. Consulte os [créditos e os prompts da arte](ECOS-ARTE.md).

## Hospedagem

- Os arquivos do cliente estão em `cloudflare/play3d/ecos`. O Worker serve a página, os módulos e o renderizador de uma origem única.
- Aplique `cloudflare/ecos.sql` depois de `schema.sql`. Preserve os dados existentes. O Durable Object `EcosRoom` usa a migração `luna-ecos-v1`.
- O S1 decide posições, dano e invocações. Cada jogador tem um treino próprio no pátio compartilhado. O banco persiste a conclusão da prova, o objetivo e o santuário de cada personagem. O navegador interpola os movimentos recebidos. Instanciamento de geometria, limite de resolução e um modo leve reduzem o custo gráfico.
- A primeira área suporta até 16 personagens por sala. A conta é compartilhada com o launcher, e a sessão 3D e o progresso de cada jogo são independentes.
- Execute `node --test cloudflare/test-worker.mjs` para conferir autenticação, isolamento das sessões, movimento, progressão, aparo e invocação. A verificação local com duas conexões confere a mesma posição transmitida aos dois jogadores.

## Campanha

O primeiro capítulo segue a ordem chegada à vila, prova, patrulha e chefe. As etapas dão contexto ao combate antes de abrir a exploração. O arco seguinte pode reunir a equipe para escoltar uma cartógrafa por um desfiladeiro, proteger o trajeto contra emboscadas e alcançar um posto junto à água. Esse é um capítulo planejado, com roteiro, elenco e geografia próprios. As [referências de direção de arte](ANALISE-REFERENCIAS.md) registram o que orientou a vila e o treino.

O mapa, as criaturas, a história e a interface são originais. O Vale da Vigília é uma área jogável inicial. Ele ainda não contém a campanha extensa, o criador de aparência e todas as atividades sociais de um MMORPG completo.
