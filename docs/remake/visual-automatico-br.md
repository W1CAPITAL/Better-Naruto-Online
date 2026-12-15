# Visual automático no BNO Play 0.6.7 para Windows

A atualização **Automático BR** ativa o tema visual na primeira execução. A preferência salva nas versões antigas é reativada uma vez. A opção em **Mais → Configurações** continua disponível para pausar a aplicação depois da atualização.

O launcher procura os perfis compatíveis quando abre, prepara o cache antes de iniciar o jogo e repete a operação depois que o cliente encerra. A aplicação roda em segundo plano. Se **Jogar online** for selecionado durante o preparo, o cliente abre assim que ele terminar. Os recursos inéditos que o jogo baixa durante uma sessão são tratados na próxima preparação.

O painel **Tema visual automático** informa a etapa em andamento. Em **Último preparo**, mostra quantos recursos foram gravados, quantos já estavam ativos e quantos modelos e ícones foram conferidos. Uma gravação entra na contagem depois da releitura do cache. As contagens também distinguem mapas incompletos, arquivos incompatíveis e perfis indisponíveis. O cliente usa a arte original quando não há substituição compatível. Com **Aplicar escolhas**, o estúdio continua permitindo salvar escolhas personalizadas.

A atualização ZIP substitui `BetterNarutoOnline.exe` na pasta portátil `BNO`, ao lado de `Arte` e `Naruto Online`. O executável exibe **Automático BR** no título.

Os testes cobrem a fila de abertura, progressão do trabalho, aplicação repetida sem gravar novamente e restauração. A verificação de cache confirma o conteúdo dos arquivos. A reprodução em uma partida oficial depende de validação no cliente BR.

## Revisão R2

A leitura de `MapInfo.map` e `_scene_bg.cfg` reaproveita o índice já aberto pelo gravador. O Windows rejeitava uma segunda abertura do mesmo índice durante a preparação dos mapas. O perfil inteiro era descartado, incluindo personagens, ícones e fundos de batalha. O painel agora mostra o motivo de uma falha de cache sem expor o caminho do perfil.

Em **Visual e música → Limpar cache**, o BNO remove os arquivos de blocos CEF dos perfis do Naruto Online que forem descobertos automaticamente. A opção pede confirmação e exige que o cliente esteja fechado. Cookies, preferências, a pasta `App` e a pasta `Arte` permanecem intactos. O jogo baixa os recursos novamente, que entram no tema na preparação seguinte. A limpeza é opcional.

## Revisão R3

**Jogar online** aguarda a conclusão do preparo e interrompe a abertura se algum perfil falhar. O launcher reaproveita o preparo feito ao abrir, desde que os arquivos do cache e o banco de restauração continuem iguais. O primeiro preparo com uma receita nova ainda precisa processar as imagens locais. A barra já não exibe o resultado anterior durante o trabalho.

**Jogar sem mods** restaura as cópias do cache antes de abrir. A opção vale para aquela sessão e preserva os downloads, a pasta de artes e os dados de login. Cada restauração é conferida. Se o cache não puder ser verificado ou restaurado, o launcher informa o problema antes de abrir.

O automático deixa efeitos de batalha e miniaturas de vestes no original. A troca de modelo precisa corresponder às poses e manter as proporções e a posição dos quadros. Uma troca automática anterior que falhar nessas verificações é retirada a partir da cópia original. Escolhas manuais continuam separadas. Mapas ainda exigem os arquivos de coordenadas e um jogo completo de blocos da mesma versão. Os ícones PNG que o cliente carrega isoladamente e os controles próprios dos módulos SWF têm coberturas distintas.

O painel de mídia identifica a arte mostrada como prévia. A confirmação de gravação vem do cache. A aparência, os marcadores e a escala dos personagens ainda precisam ser conferidos em jogo.

## Revisão R4

A R4 distingue as imagens da pose de repouso e as de `C_skillIdle`, usadas durante a preparação do jutsu. Ela procura os quadros visíveis do corpo na animação BR e aplica a mesma textura de tecido às poses preparatórias compatíveis. Quando a roupa muda no repouso e algum desses quadros ficaria com a aparência anterior, o BNO conserva o modelo inteiro no original. O cache desfaz a alteração automática anterior daquele modelo.

O mod continua usando a animação, as posições e a visibilidade do jogo. Sombras externas, traços estreitos sobrepostos e efeitos do jutsu ficam como no original. A verificação da roupa cobre o próprio modelo na fase de preparo. Ainda é necessário conferir, em partida, os casos em que a técnica usa outro modelo ou oculta o personagem.

## Revisão R5 • Windows BR • 15/12/2026

Extraia a atualização inteira na pasta BNO, com o cliente e o launcher fechados. Mantenha a pasta Arte da versão 0.6.7. A R5 acrescenta uma sala isométrica para a Academia em `Arte/Natal/Panoramas/30101.png` e uma ilustração em `Arte/Natal/Historia/1071.png`. Os arquivos de imagem acompanham o pacote privado. O painel **Visual e música → Relatório** mostra a última preparação por perfil e tipo de arquivo, com data e hora.

O total de ícones inclui apenas PNGs independentes. Os controles incorporados a módulos Flash continuam originais. O provador usa arquivos de pose separados das miniaturas. A R5 lê os modelos de prova disponíveis, as animações de missão, os diálogos, os retratos grandes, as miniaturas das fases e os painéis de recrutamento. A aplicação usa conjuntos de poses disponíveis ou adapta o material no desenho local. A adaptação de tecido mantém a silhueta. Ela não cria um figurino inteiro para cada variante.

A troca de tecido em batalha fica no interior da roupa. Quatro modelos BR que perderiam escala ou quadros de preparo usam uma adaptação de paleta. Os dois lobos, a aranha e o sapo identificados na captura ficam fora do tratamento de vestes. Os efeitos automáticos exigem uma fonte com hash compatível. Contornos de seleção, indicadores e efeitos externos ainda exigem conferência em partida.

O mapa só entra com o conjunto completo de blocos e coordenadas. O arquivo de história 1071 é uma imagem fixa e exige o hash da versão capturada. A R5 mantém os dados oficiais de missões, prêmios e saldos. A verificação é feita por leitura dos bytes gravados. A confirmação da exibição depende do cliente.

### Pacote, código e verificação

- O arquivo `BNO-0.6.7-Visual-Automatico-BR-R5.zip` está na Biblioteca privada do projeto Better Naruto Online.
- [Código usado para compilar a R5](https://github.com/W1CAPITAL/Better-Naruto-Online/commit/3234ce633a0f1b86efbdbeb0a232e98c93cdec4d)
- [Compilação de Windows aprovada](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49577571700)

SHA-256 do ZIP `59e7dbd6ad84051fa23607cfee53cc2dfc5ff41baa096f9e77ae4fd8ed6a9c60`. Dentro do pacote, `Documentacao/Comparar-R5.html` mostra o antes e o depois dos arquivos lidos do cache. O arquivo `Documentacao/Compilacao-Visual-BR.json` contém os hashes individuais e os resultados detalhados.

### Resultados dos testes locais

| Fonte | Primeira aplicação | Segundo preparo | Restauração |
| --- | ---: | ---: | ---: |
| Cache reconstruído da quarta exportação BR | 557 arquivos gravados | 557 já ativos, zero regravações | 557 originais conferidos por hash |
| Cópia anterior do cache BR, com dois perfis | 833 arquivos gravados | 833 já ativos, zero regravações | 833 originais conferidos por hash |

Na quarta exportação, foram alterados 23 modelos de luta, 81 de vila, 12 personagens de missão, quatro modelos de provador, 43 capas de veste, 198 ícones PNG avulsos, 26 miniaturas de fase, cinco painéis de recrutamento, 12 retratos de diálogo, sete cenários de batalha, três efeitos e uma ilustração de história. Os mapas `30101` e `10036` tinham conjuntos completos. A primeira aplicação na cópia anterior levou 69,34 segundos. Esse tempo depende da quantidade de recursos e do computador.

### Pendências da R5

- Conferir em partida no servidor BR o contorno vermelho, a escala dos personagens e a continuidade da roupa durante jutsus que usam modelos diferentes.
- Completar os blocos dos mapas `10054`, `30007`, `10055`, `10026` e `30023` para preparar cada mapa como um conjunto.
- Mapear os botões e ícones internos da interface Flash. Ampliar a cobertura de sprites, figurinos, animações, cenas e efeitos de jutsu.

## Revisão R6 • Windows BR

As capturas em jogo mostraram o retrato de Boruto com o corpo de Naruto e capas diferentes das roupas do provador. A preparação automática agora mantém a identidade original dos retratos associados a Boruto, Mitsuki e Sarada enquanto a troca integral estiver pendente. As miniaturas das vestes também retornam à arte original quando só a capa mudaria. Alterações automáticas anteriores são restauradas a partir das cópias verificadas. As artes continuam disponíveis na pasta do tema.

O relatório indica por mapa a quantidade de blocos, a presença de um panorama e o motivo de a aplicação não ocorrer. Mapas pré-recortados também usam o hash da arte ao reaproveitar uma aplicação anterior. A revisão dos ZIPs do Scraper e de Recursos PC encontrou as seguintes lacunas, mesmo reunindo as capturas BR existentes.

| Mapa | Blocos originais encontrados | Blocos esperados |
| --- | ---: | ---: |
| 10026 | 62 | 143 |
| 10054 | 124 | 144 |
| 10055 | 79 | 143 |
| 30007 | 46 | 144 |
| 30023 | 39 | 72 |

A pasta Arte contém os recortes natalinos completos para 10054 e 10055. A preparação atual só substitui blocos existentes no cache e precisa conferir o conjunto inteiro. Os arquivos do OSSIA e do Kaguya foram inspecionados por inventário. Não foi encontrado um conjunto de blocos identificado para essas versões BR nesses pacotes.

Os atalhos Leve e Arena respeitam uma meta selecionada de 90 ou 120 FPS. Ao entrar nesses perfis a partir de Sem limite, a meta efetiva é 60 FPS. A taxa é de apresentação no launcher. O FPS sustentado e os quadros nativos do cliente dependem de medição em partida e do equipamento.

Continuam pendentes a troca integral de sprites e retratos, os ícones e logos internos do HUD, as variantes de inimigos, as habilidades e esotéricas sem arte vinculada e a verificação das cenas que ainda aparecem no original. A captura confirma a exibição da sala da Academia e mostra a ilustração de história ainda no original naquela sessão.

## Revisão R7 • Windows BR • 15/12/2026

Feche o cliente e o launcher. Extraia **BNO-0.6.7-Visual-Automatico-BR-R7.zip** na pasta BNO existente, ao lado de `Naruto Online`. Substitua o executável e mescle a pasta `Arte`. Não limpe o cache. Confira **Automático BR R7** no título e abra **Visual e música → Relatório**. O artefato do GitHub Actions contém o launcher. Os arquivos de arte enviados pelo usuário ficam no pacote privado.

### Correções e limites

- O leitor de mapas segue a ordem de campos gravada em cada grade. Confere o ID, as coordenadas e a quantidade de blocos. Imagens externas à grade permanecem intactas. A arte da torre voltou ao mapa 10004. Seis panoramas de inverno foram preparados a partir das referências BR para 10005, 10006, 10007, 10008, 10013 e 30074.
- O modo automático pode preparar os trechos já baixados em mapas revisados com grade completa, visão geral e arte compatível. Um trecho baixado durante o jogo pode permanecer original até fechar o cliente e concluir o próximo preparo. Se uma peça presente falhar na validação, o grupo volta à versão de segurança. Uma URL reutilizada em várias posições impede recortes independentes.
- O pacote contém 522 retratos do acervo OSSIA. A seleção exige o ID e o formato nativo correspondentes. A moldura é opcional quando o espaço é pequeno. O relatório separa modelos previamente iguais ao pacote das novas gravações. A contagem de retratos inclui acabamento e enquadramento, sem indicar mudança do personagem inteiro.
- A interface contempla PNGs de eventos, avisos, títulos, habilidades, atalhos e itens, além dos perfis H120 e painéis de evento. As miniaturas de roupa preservam a peça. A prévia do provador e o modelo equipado usam recursos independentes.
- A quinta captura permitiu verificar mais 17 efeitos com 593 texturas indexadas. O tratamento muda a paleta e conserva índices, transparência e ordem. Nos modelos de luta 11007911 e 11009321 e na edição conhecida do modelo de vila 10000401, o acabamento usa a silhueta da própria animação BR.

### Teste de cache reconstruído

A quinta exportação trouxe 2.581 recursos. O teste montou um índice CEF temporário com as entradas reconhecidas, aplicou o tema, conferiu os bytes, repetiu a operação e restaurou os arquivos. Cada exportação é um teste separado. Há recursos em comum entre elas.

| Verificação | Captura 4 | Captura 5 |
| --- | ---: | ---: |
| Arquivos alterados e restaurados | 682 | 1.204 |
| Novas gravações na repetição | 0 | 0 |
| Retratos tratados | 110 | 315 |
| Retratos tratados com fonte OSSIA | 78 | 245 |
| Ícones PNG | 208 | 230 |
| Mapas completos / por trechos / originais | 2 / 1 / 4 | 3 / 9 / 16 |
| Miniaturas de veste / modelos de provador | 43 / 4 | 0 / 4 |

Na captura 5 os mapas completos foram 10009, 10013 e 30074. Os trechos correspondem a 10004, 10005, 10006, 10007, 10008, 10054, 10055, 300302 e 300401. A captura não continha as miniaturas de veste do diretório fashion. A captura 4 foi usada para testar essa parte.

### Pendências em partida

Conferir alinhamento das áreas caminháveis, contorno vermelho e continuidade das vestes no carregamento, execução e retorno de cada jutsu. A troca integral por Boruto, Mitsuki e Sarada continua pendente. Ainda há inimigos, diálogos, artes de história, ícones, logos internos do Flash e mapas sem substituição. A meta de FPS precisa de medição em partida. O launcher visual não altera os cupons nem a concessão de prêmios pelo servidor.


## Hotfix R7.1 • Windows BR • 15/12/2026

### Correções de regressões confirmadas no código

- **Ícones sem contorno artificial:** removidos o traço dourado na silhueta e o selo circular com aro dourado dos PNGs de eventos/avisos. O tratamento agora só aplica uma gradação de cor aos pixels existentes e preserva o canal alpha. A revisão do cache de ícones foi elevada para `interface-3-no-outline`, e a das miniaturas de vestes para `roupa8-no-outline`.
- **Mapas em cache aninhado:** o leitor de `MapInfo.map` e `_scene_bg.cfg` não rejeita mais grupos CEF cujo índice esteja em caminhos com mais de dois segmentos (por exemplo, perfil/Cache/index). Isso corrige a exclusão silenciosa de metadados em perfis aninhados. A geometria e a validação de grade continuam obrigatórias.
- **Modelos completos em Arte/Modelos:** o preparo automático agora procura ZIPs em `Natal/Modelos` e também em `Modelos`. A busca usa ID e categoria exatos e valida ações/IDs de quadros antes de substituir. Para protagonistas, os modelos completos do pacote têm prioridade sobre as receitas de tecido já revisadas.
- **Sem falsa troca de roupa:** em modo automático seguro, ninjas, modelos de vila e fichas sem modelo integral compatível não recebem mais uma textura isolada de tecido como se fosse uma veste completa. As receitas de tecido dos três protagonistas revisados permanecem separadas. NPCs de missão usam a adaptação de poses isoladas apenas quando existe arte correspondente; provador usa modelo completo.
- **Sem falso “já ativo”:** a revisão do cache diferencia “modelo integral ausente” de “modelo aplicado”. Se houver recibo de uma edição automática antiga e a nova versão não tiver modelo integral, o cache volta ao original verificado. Edições manuais sem recibo continuam preservadas. O relatório passa a contar “sem modelo completo” separadamente.

### Reprocessamento

O identificador automático mudou de `compat6` para `compat7`. Na primeira execução da R7.1, os recursos são reavaliados; o backup original é preservado. Recursos com fonte integral são reprocessados. Alterações automáticas antigas sem fonte integral podem ser restauradas. Não apague `arte.sqlite3` nem o cache do cliente.

### Limites que permanecem explícitos

- O pacote de arte continua sendo a fonte dos modelos. Se um ID não existir em `Natal/Modelos`, `Modelos` ou `Natal/Atores`, a R7.1 não inventa um ninja, inimigo ou animação; registra ausência de modelo completo.
- A preparação só pode modificar recursos que já foram baixados no cache. Mapas e eventos ainda não visitados serão avaliados quando o jogo os carregar e o cliente for fechado.
- A cobertura de mapas continua condicionada a MapInfo, grade e blocos suficientes. Um panorama não substitui colisões nem geometria do mapa.
- As imagens de comparação são arquivos de prévia. Só a captura do jogo após o preparo confirma a renderização real.
- Nenhuma regra de batalha, atributo, XP, inventário, autenticação ou servidor oficial foi alterada.

### Testes de regressão R7.1

A suíte adiciona casos para: ausência de contorno dourado; cache CEF aninhado; seleção de modelo completo em `Arte/Modelos`; recusa de fallback de tecido como veste integral; e estado distinto para modelo sem fonte. A execução Windows do PR é a validação necessária antes de substituir o executável da R7.


### Build R7.1 • 15/12/2026

- Merge em `main`: `2e1f3405c2d0833349cf8cf213692585eae51936`.
- CI de produção: [run 49603592766](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49603592766) • 145 testes aprovados • launcher Windows compilado • hotfix ZIP empacotado e enviado.
- Artifact: `BNO-Play-0.6.7-R7.1-Hotfix`, ID `16908749632`, 25.739.974 bytes.
- O ZIP contém somente `BetterNarutoOnline.exe` e `LEIA-ME-R7.1.txt`. Não contém a pasta de artes privada do R7. Instalar sobre a instalação R7 existente e preservar `Arte`, cache e `arte.sqlite3`.
- O artefato é obtido na aba **Artifacts** do run acima. Não é uma release pública permanente.
