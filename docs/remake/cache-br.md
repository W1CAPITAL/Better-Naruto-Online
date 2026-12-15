# Descoberta de cache e tema automático no BNO Windows BR

O Studio antes guardava a primeira pasta candidata e usava o mesmo caminho ao atualizar. Uma pasta vazia podia esconder o cache de outra instalação. O status “Cache não localizado” também aparecia quando havia cache sem mídia reconhecida.

O BNO agora consulta o AppData do Windows, os caminhos locais e portáteis conhecidos e as pastas de perfis compatíveis. A busca ignora pastas de GPU, código e service workers. **Atualizar** localiza os perfis de novo. Se o Studio estiver aberto e o jogo ainda não tiver apresentado modelos, a busca se repete mesmo com o cliente em execução. A busca pode abrir os arquivos de cache de mídia em modo de leitura. A opção **Localizar cache** salva a pasta escolhida para as próximas aberturas, para o tema automático e para o scraper.

**Jogar online** prepara os recursos compatíveis com o cliente fechado. Ao detectar o encerramento da sessão oficial, o launcher também prepara o cache carregado naquela sessão, se o Natal automático estiver ativo. A alteração aparece na próxima abertura do cliente. As prévias do pacote são identificadas na interface mesmo quando o cache ainda não trouxe modelos. As operações de troca ficam disponíveis ao localizar um modelo correspondente no cache.

O formato validado para aplicação continua sendo o cache CEF em blocos. A descoberta inclui a pasta `Cache_Data` quando ela contém esse formato. Modelos e mapas continuam sujeitos à compatibilidade da arte e à disponibilidade de todos os blocos necessários. A validação no PC que mostrou o erro permanece pendente.

[Guia de instalação da 0.6.7](entrega-windows-067.md)

[Contagem e restauração em uma cópia do cache BR](verification-cache-br.json)
