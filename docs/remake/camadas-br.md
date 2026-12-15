# Correção de camadas no BNO Windows BR

A antiga Arena Luar identificava o cenário pela cor de pixels da janela já composta. Uma sombra, um menu ou um efeito translúcido podia interromper essa identificação e revelar trechos da imagem anterior. O perfil **Cinema** passa a ajustar a cor do quadro atual. A arte da batalha é aplicada aos JPEGs do cache, onde o cliente conserva a ordem de desenho dos personagens, jutsus e menus.

Os mapas são preparados por ID e build com MapInfo, a grade do CFG, todos os blocos e a imagem de visão geral. Cada mapa usa um conjunto completo de ilustrações ou um único panorama. Em caso de falta ou incompatibilidade, o BNO restaura as alterações parciais anteriores que ainda reconhece no backup. Um mapa que completa o cache pode receber o tema na próxima abertura. A gravação usa a transação local e mantém os dados de caminhada e as máscaras do cliente.

A apresentação usa uma superfície opaca para evitar transparência entre a saída e a janela ao vivo. Nos cortes e mudanças amplas, mostra o quadro atual. A interpolação continua para movimentos reconhecíveis e usa pixels atuais onde as duas amostras projetadas divergem em cor. A prévia manual **Comparar** ainda apresenta as duas metades intencionalmente.

A correção entra com o executável atualizado. O Natal automático mantém a preferência atual. Arquivos cuja arte ainda não está disponível e jutsus com fundos próprios continuam dependentes dos recursos do cliente BR. Falta conferir a sequência completa de mapas, animações e janelas numa partida no servidor.

O teste local conferiu a grade dos cinco mapas (625 blocos declarados) em uma cópia do cache. Os cinco conjuntos estavam incompletos e permaneceram com a arte original. O teste controlado também cobriu um conjunto completo, a restauração de uma edição parcial anterior e um bloco incompatível.

[Resultados no cache](verification-camadas-br.json) · [Guia da versão Windows](entrega-windows-067.md)
