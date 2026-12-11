# Integracao do launcher

## Um unico aplicativo visivel

O build 0.3.1 gera um unico executavel principal: `BetterNarutoOnline.exe`.

- A interface Better e a janela principal.
- A janela nativa do cliente oficial e reparentada para a pagina **Jogo** por Win32 `SetParent`.
- PC Mod e Inspector sao instanciados como paginas Tk dentro do mesmo processo e da mesma janela.
- O build nao gera executaveis separados para PC Mod ou Inspector.

## Limite importante

O arquivo oficial `Naruto Online.exe` e fechado e foi fornecido apenas como binario. Nao temos o projeto C# / XAML original para recompilar o launcher da OASGames. Por isso, o Better substitui a camada visual externa e hospeda a janela oficial; nao regrava nem altera os bytes do executavel original.

Login, selecao de servidor e sessao continuam no cliente original. O objetivo e uma experiencia integrada, sem janelas auxiliares do Better.

## Validacao pendente

A incorporacao Win32 e a publicacao DevTools precisam ser confirmadas no Windows com a instalacao real. Os testes automatizados verificam a logica de reparentamento, descoberta e integracao estrutural, mas nao substituem o teste de interface no cliente real.
