# Windows R8.8 • Teste público do launcher BR

[Termo de uso](../../play/windows/TERMO-DE-USO.txt) · [ZIP completo](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/windows-r8.8/BNO-Windows-R8.8-Completo.zip) · [SHA-256](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/download/windows-r8.8/BNO-Windows-R8.8-Completo.sha256) · [Código da edição](../../play/windows/)

A [verificação da publicação](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49764988143) baixou o ZIP sem login. O arquivo contém 6.423 entradas e tem 587.460.741 bytes. Seu SHA-256 é `4a89eb7e953aa6fa9ede6f218b8d6cae3529ef30d7dea53e827df9091df12a50`.

## Instalação

1. Use Windows 10 ou 11 x64 com o cliente oficial brasileiro instalado. Feche o jogo e o BNO. Extraia **todo** o ZIP para uma pasta nova e gravável. Não misture as pastas de duas edições.
2. Abra **BetterNarutoOnline.exe**. O executável é de teste e ainda não tem assinatura Authenticode. Compare o SHA-256 do ZIP antes de abrir. O termo aparece antes da preparação do tema.
3. Se o BNO não localizar o cliente, use **Mais → Instalação do jogo** e selecione a pasta de **Naruto Online.exe**. O diagnóstico deve indicar os 16 componentes obrigatórios.
4. Clique em **Jogar online**. Entre no servidor normalmente. O tema é automático em perfis novos. Se você o desativou, confira **Mais → Configurações**. Use **Jogar no launcher** e **F11** para ver os emblemas compatíveis.
5. Para conferir falhas, consulte **Visual e música → Relatório**. Salve os registros pelo menu **Mais**. Revise os dados pessoais antes de enviar qualquer arquivo.

Para conferir o download no PowerShell, entre na pasta do ZIP e execute

```powershell
Get-FileHash -Algorithm SHA256 .\BNO-Windows-R8.8-Completo.zip
```

Compare o resultado com o arquivo de verificação publicado ao lado do ZIP. Se houver diferença, descarte essa cópia e baixe novamente.

## O que vem no ZIP

| Componente | O que foi conferido |
|---|---|
| Launcher | Entrada direta para o cliente principal, interface integrada, diagnóstico e ferramentas de restauração. A campanha solo saiu da distribuição. Os dados antigos do usuário são preservados. |
| Arte | 6.414 arquivos das duas partes da R8.5, entre eles 89 opções de arena, 36 trilhas e 189 pranchas. São arquivos disponíveis para seleção ou aplicação por compatibilidade. |
| Atlas incorporado | 354 recortes e dois panoramas da R8.7. Há 64 poses de luta e ações aéreas em dois trajes. O conjunto cobre seis arquivos de modelo revisados. |
| Ferramentas BR | Central, comparador de jutsus e conferidor de recursos com prévia do acervo PT. A Central tem um catálogo local de 625 personagens e 3.847 habilidades. O calendário do catálogo é histórico. |
| Documentação | Instruções, licença do código, avisos de componentes e termo de uso. |

O ZIP dispensa a instalação dos pacotes de arte anteriores. A instalação do jogo, credenciais, gravações pessoais, cópias do cache e Android ficam fora dele. O pacote compacto de integração contínua serve para testar o executável isolado.

**Controles.** F7 pausa a imagem, F8 seleciona 2× a 10× para reproduzir o trecho em memória até alcançar o ponto ao vivo, F9 volta ao presente. O histórico armazena até dez segundos. A partida e o som continuam. O BNO não concede itens nem muda o relógio do cliente.

**Restauração.** Feche o cliente e escolha **Jogar sem mods**. Guarde o arquivo de restauração em `%APPDATA%\BetterNarutoOnline\arte.sqlite3`. Atualizações do cliente podem invalidar modelos antigos. Arquivos em uso ou blocos ausentes podem exigir uma nova leitura após o download do jogo. Confira o relatório depois de sair e entrar de novo.

## O que falta para o MVP

O recorte proposto para o MVP é uma sessão completa no Windows BR com o tema ativo e reversível. A edição está em teste público. Para aceitar o MVP, registre versão do cliente, resolução, mapa, tempo de espera, resultado e logs de cada etapa abaixo, sem credenciais.

| Verificação em máquina real | Critério de aceite |
|---|---|
| Perfil com cache vazio | Abertura, login e escolha de servidor concluem sem travamento. O tema reconhece o primeiro download. |
| Primeira missão | Diálogo, início de combate, inimigos, ações e retorno à vila completam uma sequência jogável. |
| Troca de mapa e combate | A cena permanece legível durante o carregamento. Não há blocos vazios persistentes, personagens duplicados ou áreas de clique deslocadas. |
| Fechar e reabrir | O processo anterior encerra, a sessão pode ser reaberta e o BNO reaplica apenas o que precisa. |
| Desativar e recuperar | O jogo abre com a arte original e depois volta a aceitar o tema. Uma falha de leitura gera diagnóstico e mantém os demais recursos válidos. |

## Antes de chamar de 1.0

- **Cobertura.** Conferir os 50 blocos ainda ausentes na amostra de 288 dos mapas 10015 e 10057. Medir separadamente o restante do cliente BR por versão, incluindo mais modelos, inimigos, ações especiais, eventos, áudio e cenas. O catálogo mobile e os arquivos de arte disponíveis não medem aplicação em partida.
- **Estabilidade.** Repetir o roteiro em Windows 10 e 11 com diferentes GPUs, escalas e resoluções. Medir FPS de origem, saída, quedas e memória durante sessões prolongadas. Validar recuperação após perda de rede, atualização do cliente e interrupção da preparação.
- **Distribuição.** Revisar licenças do material distribuído, assinar o executável, testar atualização e retorno à versão anterior sem perder os originais. Definir suporte e compatibilidade por build BR.
- **Android.** Se a versão 1.0 for conjunta, validar o APK em aparelho real desde a abertura até a primeira missão e a troca de mapa. A R8.8 é exclusiva para Windows.

A validação automatizada usa uma janela de teste e amostras de mídias. O teste de integração com a pasta completa verificou a aplicação, reaplicação e restauração em uma cópia da captura. A aprovação do roteiro online continua pendente.
