# R8.7 para Windows • Festival de Inverno

[Termo de uso](../../play/windows/TERMO-DE-USO.txt) · [Sprites e grades](../../play/windows/art/sprites/) · [Avisos e licença](../../play/windows/THIRD_PARTY_NOTICES.md)

> A R8.7 é histórica. A [R8.8](windows-r88.md) conserva o atlas e retira a campanha solo da distribuição.

## Instalação e verificação

1. Leia o termo. Baixe [BNO-Play-0.6.7-R8.7-Hotfix](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49755162754/artifacts/16977454014) na [compilação do Windows](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/runs/49755162754). O GitHub pode pedir login para acessar os artefatos.
2. Feche o jogo e o BNO. Extraia o ZIP do artefato e depois o ZIP interno. Substitua o executável e preserve a pasta **Arte** e o banco **arte.sqlite3**. O cliente online deve estar instalado no Windows.
3. Leia o aviso da primeira abertura. Cancelar fecha o aplicativo antes da preparação. Para reler o aviso, use **Mais → Termo de uso**.
4. O tema vem ligado em instalações novas. Para reativá-lo, use **Mais → Configurações → Preparar o tema visual automaticamente**. A coleção da R8.7 vem no EXE. Artes privadas de edições anteriores continuam disponíveis quando instaladas à parte.
5. Selecione **Jogar no launcher** e abra o jogo em tela cheia com F11. Confira o título **Automático BR R8.7** e o relatório em **Visual e música**. **Jogar sem mods** pede a restauração dos recursos locais antes de iniciar.

O SHA-256 do ZIP interno desta compilação é `a0d1d40b764af446f16f3b6fed56a5927453017ae4a00cbeb8d37dda63047db5`.

## Onde ver as mudanças

| Local | O que muda |
| --- | --- |
| Campanha solo | Troque entre Rubi e Rosa no início ou no mapa. O traje escolhido fica nas preferências do launcher e acompanha o combate. |
| Campanha solo → Opções | A coleção exibe os 354 recortes das 20 folhas. Há também dois panoramas. Cada folha pode conter desenhos para várias ações. |
| Perfil solo | O ritmo de 1× a 10× encurta viagens, ataques, reações, efeitos e sons. Os turnos aguardam a escolha do jogador. A pílula adiciona 100 XP e sobe um nível, mantendo o progresso parcial. Disponível fora de batalha, abaixo do nível 999 e em modo de nível por experiência. Para sair de nível livre, clique no nível e digite 0. |
| Sessão online integrada | F7 pausa ou retoma a imagem, F8 percorre 2× a 10× no histórico de até 10 segundos e F9 volta ao vivo. Som, partida e conexão seguem em tempo real. Esses controles não concedem itens na conta. |
| HUD em tela cheia | Novos emblemas de força, cupons e lingotes na vila e coração na extremidade da barra de vida em combate. As imagens são compostas na saída de vídeo. Os números e as áreas de clique pertencem ao cliente. |

<p>
<img src="../../play/windows/art/sprites/rubi-luta.webp" alt="Sequência de luta de Rubi" width="43%">
<img src="../../play/windows/art/sprites/rosa-luta.webp" alt="Sequência de luta de Rosa" width="43%">
</p>

## Cobertura por modelo BR

| ID | Vila | Luta | Uso |
| --- | ---: | ---: | --- |
| 10000101 | 60 | 202 | Rubi |
| 13104401 | 168 | 202 | Rosa |
| 19000301 | 60 | — | Lobo branco |
| 19000701 | 60 | — | Lobo sombrio |

São 752 posições vinculadas nos seis arquivos conferidos. O BNO reutiliza desenhos entre ações. Cada traje tem 16 poses de luta e 16 aéreas. Duas imagens de cada modelo de batalha permanecem originais. Os lobos também têm folhas de combate para a campanha. Uma miniatura de roupa no álbum não significa que exista um modelo online completo para aquela veste.

O arquivo **br.json** exige o hash da revisão recebida. **atlas.json** define os recortes. Eventos, dimensões e sequências passam por conferência antes da gravação. Quando uma revisão não corresponde, o launcher procura uma alternativa compatível ou mantém a mídia do cliente. Os dois adversários de teste, 11001601 e 11007201, usam a personalização dos desenhos existentes.

## Carregamento e persistência

- **grades.json** reúne 144 posições para a vila 10057 e 144 para o cânion 10015. A exportação usada no teste continha 128 e 110 blocos, respectivamente, além de uma visão geral para cada mapa. Os 240 JPEGs disponíveis conservaram o tamanho em bytes e as dimensões. Os 50 blocos ausentes dependem do download pelo cliente.
- A primeira abertura pode ocorrer com cache vazio. Durante a sessão, o BNO procura arquivos independentes que o cliente já liberou. Confere a origem, o tamanho e a versão, guarda a cópia original e relê a gravação. Os blocos compartilhados ficam para o preparo com o cliente fechado.
- Ao receber o mesmo arquivo outra vez, o BNO procura uma cópia verificada em memória ou em disco. O banco guarda originais separadamente das cópias de reaplicação. O limite de limpeza das cópias é 192 MiB. Uma alteração de arte dos novos modelos ou panoramas invalida o resultado anterior.
- Um bloco incompatível de panorama contínuo fica pendente. Os vizinhos válidos permanecem disponíveis. A geometria da cena continua definida pelo cliente.
- Confira **Visual e música → Relatório** e os logs do launcher. Se uma área já estiver carregada na memória do cliente, saia do jogo, aguarde a conferência e abra novamente. Evite limpar o cache durante a atualização.

## Reproduzir os testes

Em **play/windows**, com as dependências instaladas, execute no PowerShell

```powershell
python scripts/generate_assets.py
python scripts/build_index.py
python -m unittest discover -s tests -v
```

Para testar os modelos da própria captura, defina **BNO_CAPTURE** com o caminho do ZIP exportado antes de executar os testes. A verificação usa diretórios temporários e dispensa credenciais. O fluxo do Windows também compila os shaders, exercita a saída Direct3D com WARP e abre e fecha o EXE. A verificação em sessão real depende do servidor, da escala de vídeo e dos recursos presentes em cada perfil.
