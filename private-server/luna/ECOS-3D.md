# Luna · Ecos da Brasa

O Vale da Vigília é o primeiro mapa da aventura de ação em terceira pessoa. Entre com sua conta do S1 ou cadastre uma conta e escolha uma das cinco disciplinas. Cada uma tem um modelo, atributos e uma técnica. [Abrir o mapa](https://luna-s1.corporacaow1capital.workers.dev/ecos/)

## Windows

Use [Luna-Ecos-da-Brasa.exe](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/luna-ecos-windows-v1.1.1/Luna-Ecos-da-Brasa.exe) no Windows 10 ou 11 de 64 bits. Escolha a sala online do S1 ou o Vale da Vigília offline. O executável inclui .NET e os recursos do Vale. O instalador do WebView2 usa internet uma vez se o Windows ainda não tiver esse componente. Não é necessário instalar Python para jogar. Cada aventura solo salva o progresso separadamente no perfil local do WebView2. O S1 guarda seu progresso online no servidor.

### Vila da Folha offline

O botão **Jogar offline · Vila da Folha** aparece quando o mapa está instalado. Na primeira entrada, escolha um dos cinco ninjas. Fale com Naruto usando **E** e enfrente Sasuke. Observe o cone antes da Bola de Fogo. Saia pela lateral, esquive ou apare perto do impacto. O diário em **M** acompanha a patrulha, os três selos, o sino e a devolução do pergaminho. Use o santuário para trocar o ninja mantendo seu progresso.

O capítulo é uma adaptação original. A geometria da vila vem da cena local. A aventura percorre a rua da Academia ao nível da via, sem navegação nos telhados. O atlas regional serve para consulta. Ele não representa áreas adicionais jogáveis.

Em outro computador com o ZIP de origem, converta a cena uma vez pelo PowerShell na pasta `private-server/luna`. Esta preparação opcional requer Python 3 com NumPy e Node com sharp. Para incluir os retratos e o atlas, ajuste os caminhos dos dois parâmetros opcionais. Para acrescentá-los depois, execute novamente com `--extras-only`.

```powershell
python -m pip install numpy
npm install --no-save sharp@0.34.5
python desktop/import-village.py "$env:USERPROFILE/Downloads/Hidden Leaf Village - Complete.zip" "$env:LOCALAPPDATA/Luna/Ecos da Brasa/Aldeia" --portraits "D:/BNO/cdn_full" --atlas "D:/BNO/atlas.png"
```

### Compilação

Para compilar, execute `pwsh -File desktop/build.ps1` com o SDK do .NET 8. A saída inclui um executável e o SHA-256 em `desktop/dist`. O parâmetro `--check` confere a abertura da página e do WebGL numa sessão temporária. A publicação do Windows é independente da distribuição do cliente anterior.

## Como jogar

| Entrada | Ação |
| --- | --- |
| WASD ou setas | Andar |
| Arrastar com o botão direito | Girar a câmera |
| Botão esquerdo ou F | Atacar |
| Espaço | Esquivar |
| V | Saltar |
| T | Usar a técnica da disciplina |
| Q | Aparar |
| E | Falar, descansar ou tocar o sino |
| R ou botão do meio | Travar e soltar o alvo |
| M | Abrir o atlas e o diário de missões |

Fale com Íria na entrada e siga ao pátio. Na Prova do Cedro, observe Téo preparar o golpe, apare perto do impacto e ataque enquanto a guarda dele está aberta. Depois da prova, afaste três invasores mascarados e toque o sino nas ruínas. O Zelador do Arco invoca ecos que se movem e atacam. Volte até Íria após a vitória para receber a Insígnia da Vigília. Ela aumenta sua vida máxima em 12 pontos uma única vez.

A Trilha dos Marcos fica disponível depois da prova. Aproxime-se das lanternas do Pátio, dos Juncos e do Desfiladeiro. Pressione **E** em cada uma para registrar o local. Completar o levantamento rende 8 pontos de vigor máximo. O S1 guarda cada marco e os bônus continuam ativos ao trocar de disciplina.

## Disciplinas

Ative o santuário a oeste de Íria com **E**. O botão **Disciplinas** fica disponível enquanto você estiver por perto. A troca mantém a campanha. Cada uso de **T** consome 32 de vigor.

| Disciplina | Técnica | Efeito | Recarga |
| --- | --- | --- | --- |
| Guarda de Pedra | Pele de Granito | Reduz o dano recebido em 64% durante 1,6 s | 5,2 s |
| Passo de Brisa | Passo Rasante | Avança e corta os inimigos à frente | 4,2 s |
| Maré Serena | Onda da Nascente | Atinge os inimigos ao redor e interrompe seus golpes | 5,3 s |
| Fio de Brasa | Arco de Cinza | Causa 47 de dano base à frente | 4,7 s |
| Pulso do Trovão | Agulha do Céu | Atinge até 7,4 m e abre a guarda por 1,45 s | 6,1 s |

O Vale tem uma vila, uma trilha de pedra, árvores de outono e um curso d'água. O atlas ilustra a região jogável e mostra onde você está. O modo leve conserva os modelos humanoides animados. Consulte os [créditos e os prompts da arte](ECOS-ARTE.md).

## Hospedagem

- Os arquivos do cliente estão em `cloudflare/play3d/ecos`. O Worker serve a página, os módulos e o renderizador de uma origem única.
- Aplique `cloudflare/ecos.sql` depois de `schema.sql`. Antes de publicar a versão de cinco disciplinas, aplique uma vez `cloudflare/ecos-campaign.sql`. Confira as colunas `discipline`, `survey` e `completed` com `PRAGMA table_info(ecos_heroes)`. A origem anterior continua válida nas contas sem disciplina nova. O Durable Object `EcosRoom` usa a migração `luna-ecos-v1`.
- O S1 decide posições, dano e invocações. Cada jogador tem um treino próprio no pátio compartilhado. O banco persiste a conclusão da prova, o objetivo e o santuário de cada personagem. O navegador interpola os movimentos recebidos. Instanciamento de geometria, limite de resolução e um modo leve reduzem o custo gráfico.
- A primeira área suporta até 16 personagens por sala. A conta é compartilhada com o launcher, e a sessão 3D e o progresso de cada jogo são independentes.
- Execute `node --test cloudflare/test-worker.mjs` para conferir autenticação, isolamento das sessões, movimento, técnicas, progressão, aparo e invocação. A integração do movimento do jogador usa passos de 1/60 s conforme chegam comandos ao servidor. A simulação limita a recuperação após uma pausa a 250 ms. O cliente interpola posições e lê os identificadores de efeitos uma única vez.

## Campanha

O primeiro capítulo segue a ordem chegada à vila, prova, patrulha e chefe. As etapas dão contexto ao combate antes de abrir a exploração. O arco seguinte pode reunir a equipe para escoltar uma cartógrafa por um desfiladeiro, proteger o trajeto contra emboscadas e alcançar um posto junto à água. Esse é um capítulo planejado, com roteiro, elenco e geografia próprios. As [referências de direção de arte](ANALISE-REFERENCIAS.md) registram o que orientou a vila e o treino.

O mapa, as criaturas, a história e a interface são originais. O Vale da Vigília é uma área jogável inicial. Ele ainda não contém a campanha extensa, o criador de aparência e todas as atividades sociais de um MMORPG completo.
