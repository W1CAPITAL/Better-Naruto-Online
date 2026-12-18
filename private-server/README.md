# Area isolada para adaptacao de servidor privado

Esta pasta e um ponto de extensao separado. O launcher principal, o PC Inspector, o Scraper e o PC Mod nao importam nem carregam nada daqui.

## [S1 Luna](luna/README.md)

O servidor local e o modo de presença online ficam em [luna/](luna/). Consulte o [guia de instalação](luna/README.md) para preparar seu próprio runtime e recursos compatíveis. Não é preciso mudar o launcher principal. O código do Luna não inclui arquivos do jogo ou contas.

## Estado atual do adaptador legado

- A estrutura esta criada, mas nenhum mod de conexao de servidor privado foi fornecido neste pacote.
- Nenhum endpoint, protocolo, patch binario ou mecanismo de conexao foi inventado.
- A configuracao de exemplo vem desativada.
- Nao existe fallback automatico para outro servidor.
- Esta pasta nao altera o comportamento da instalacao normal do Naruto Online.

## Onde colocar o mod existente

Coloque os arquivos do mod de conexao que voce ja possui em `adapter/`, preservando a estrutura original do mod. Nao substitua arquivos do launcher normal por arquivos do mod.

Depois, revise `config.example.json`, copie-o para `config.json` e preencha somente os campos que o mod realmente documenta. Nao invente host, porta, formato de pacote ou caminho de entrada. Mantenha `enabled` como `false` ate validar a configuracao e o mod em uma instalacao de teste separada.

## Verificacao antes de integrar

1. Registre hashes SHA-256 dos arquivos originais e do mod.
2. Confirme o ponto de entrada e as dependencias do mod.
3. Confirme que a configuracao aponta exclusivamente para o ambiente pretendido.
4. Verifique que falhas de conexao encerram a tentativa; nao redirecione silenciosamente para outro servidor.
5. Teste em uma copia separada da instalacao do jogo.

O diretorio adapter e apenas o scaffold. Ainda nao conecta a um servidor privado e nao contem o mod que faria essa conexao.
