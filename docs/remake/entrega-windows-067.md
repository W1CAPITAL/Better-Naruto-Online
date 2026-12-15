# Better Naruto Online 0.6.7 · Windows BR

O pacote completo é portátil. Extraia o ZIP para uma pasta nova e abra `BNO/BetterNarutoOnline.exe`. O cliente já está em `BNO/Naruto Online`. Se necessário, selecione esse diretório em **Mais → Configurações → Procurar**. O arquivo `ABRIR-PRIMEIRO.html` reúne os atalhos e explica o que está pronto.

O ZIP combina o cliente e a arte da distribuição 0.6.4 com o launcher compilado e os painéis da sequência 0.6.6. Os 96 arquivos do cliente incluído mantêm seus hashes. O teste estrutural encontrou os 16 componentes obrigatórios. O executável x64 do BNO passou pela validação de abertura e fechamento. [Compilação no Windows](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49512178903)

## Exportar uma captura inteira

Abra **Mais → Recursos → Exportar tudo em ZIP**. Se uma captura já estiver aberta, o launcher usa essa origem. Com apenas o catálogo na tela, ele procura o cache do PC e permite escolher a pasta se precisar.

O ZIP inclui `resources/` com os arquivos locais que o scanner conseguiu reconhecer e reler, `inventario.json` com os SHA-256 e `registros.json` com os estados observados. O conteúdo independe da busca, dos filtros e da página exibida. Ao abrir apenas um JSON do Android, a exportação registra os estados, pois o JSON não leva o conteúdo dos recursos. Use **ZIP do filtro** para um recorte menor.

Passaram 109 testes locais e o teste da interface no Windows. O cenário de interface escondeu um arquivo pela busca e confirmou que o ZIP completo incluiu os dois arquivos. Em uma captura BR existente, o pacote completo do scraper exportou 1.354 arquivos reconhecidos, com CRC e contagem conferidos.

## Cobertura e próximos testes

- **Mapas** · 320/625 blocos no lote de revisão dos cinco mapas. Restam 305. No Norte da Folha, restam 30 de 143. As capturas estão em `Revisao/Mapas`.
- **Protagonistas** · o pacote inclui a veste de luta confirmada do Lâmina e as prévias de Kazemaru. Faltam os três SWFs-base de luta da Dançarina, do Lâmina e do Punho e a conferência das esotéricas em partida.
- **Cutscenes** · uma das 42 em 4K para revisão. Nenhuma verificada em partida. A Devastação Planetária do Pain e os dois dragões ficam na pasta `Revisao`. O Gaara ainda depende do arquivo original do Enterro de Areia Gigante.
- **Online** · validar login, primeira missão e tempo de carregamento no cliente BR. A aprovação da janela do Windows cobre o launcher.

[Checkpoint de mapas, protagonistas e cutscenes](checkpoint-mapas-cenas-br.md) · [Base de validação 0.6.6](checkpoint-066.md)

[Manifesto do ZIP completo e hashes](verification-windows-067.json)

A revisão histórica acrescenta a comparação de builds PT e uma prévia de dois SWFs confirmados. Aplique o ZIP complementar sobre a pasta `BNO` e abra **Mais → Conferir arquivos BR**. [Revisão de builds PT e evidências](versoes-pt-067.md)

A revisão da interface aplica o tema a ícones PNG da bolsa, habilidades e atributos encontrados no cache BR. [Cobertura de ícones, botões SWF pendentes e teste de restauração](interface-br.md)

A atualização de camadas move a troca de cenários para os recursos que o próprio cliente carrega. Os mapas entram como conjuntos completos e a apresentação dá prioridade ao quadro atual em cortes e oclusões. [Correção e validação](camadas-br.md)

A revisão **Cache BR** atualiza a busca por perfis, mostra as prévias do pacote e reaplica o tema quando o cliente sai. [Descoberta de cache e tema automático](cache-br.md)

A revisão **Cache e sessão BR** adiciona **Fechar jogo** e exporta os arquivos do cache que estiverem legíveis durante a sessão. [Auditoria da cobertura BR e guia de exportação](acervo-e-exportacao-br.md)

A revisão **Automático BR** prepara o tema ao abrir o launcher, antes do jogo e depois que o cliente fecha. O painel mostra o andamento e as gravações verificadas. [Fluxo e instalação da atualização](visual-automatico-br.md)

A atualização **Automático BR R5** inclui o executável e as artes complementares da Academia e da história. Extraia também a pasta Arte. [Instalação, cobertura do cache e limites da revisão](visual-automatico-br.md#revisão-r5--windows-br--15122026)

O pacote privado, o SHA-256, os resultados de gravação e restauração e as pendências da R5 estão no [registro de verificação da revisão](visual-automatico-br.md#pacote-código-e-verificação).
