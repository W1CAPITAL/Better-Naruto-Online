# Revisão BR de mapas, protagonistas e cutscenes

## Mapas

O lote 07 recupera 85 blocos do Norte da Aldeia da Folha na captura BR de 11/12. Cada bloco encaixa no mesmo build, caminho e retângulo declarados no CFG. Todos os blocos já existentes mantêm os mesmos pixels. Os cinco `MapInfo.map`, CFGs, minimapas e máscaras preservam seus hashes. O ZIP de revisão conserva áreas ausentes transparentes.

| ID | Blocos com imagem | Total | Recuperados no lote |
|---|---:|---:|---:|
| 10054 | 104 | 144 | 0 |
| 10055 | 113 | 143 | 85 |
| 300140 | 40 | 99 | 0 |
| 300302 | 35 | 140 | 0 |
| 300401 | 28 | 99 | 0 |
| Total | 320 | 625 | 85 |

A revisão de mapas é para consulta offline. As 305 imagens ausentes continuam pendentes. O teste de encaixe não cobre colisões e caminhada no cliente.

## Protagonistas e efeitos

O estudo de Kazemaru usa os 19 recortes de efeitos existentes. As seis sequências foram montadas sobre ações reais de `10000101` e `13104401`. O seletor mostra entrada, taijutsu, cura, chicotada, dragão e bisturi. A visualização mantém os eventos do MME BR e separa a duração de exposição dos recortes do evento de impacto do golpe. As 12 combinações foram testadas no Chromium, com reprodução, busca de quadros, controle de efeitos, transições de modelo e layout de 390 pixels. Os recortes de estudo não entram no cache.

A busca nos pacotes locais não recuperou os três SWFs-base de luta da Dançarina, do Lâmina ou do Punho. A cobertura conhecida está no [checkpoint 0.6.6](checkpoint-066.md). O efeito do Dragão no OSSIA também tem o mesmo caminho e tamanho divergente. A prévia de Kazemaru não depende desse SWF.

## Cutscenes

Há 42 caminhos de vídeo em 55 referências do [catálogo BR de batalha](cutscene-catalog-br-064.json). Dessas cutscenes, segue verificada uma fonte da captura BR e um upscaling UHD em revisão offline. Nenhum vídeo 4K foi validado em partida.

- **Devastação Planetária**. Os dois arquivos do lote 02 foram reproduzidos do início ao fim pelo FFmpeg. Permanecem 199 quadros, os mesmos PTS/DTS do vídeo e 256 pacotes de áudio com hashes e tempos idênticos. O tamanho cresceu de 7.344.526 para 18.570.402 bytes. A entrada atual do cache tem tamanho fixo. A troca de FLV1 para H.264 e a diferença declarada de 21 ms no contêiner continuam registradas como restrições para instalar a versão 4K.
- **Candidata do OSSIA**. Recuperada por inspeção estática, sem carregar o executável. O nome embutido corresponde a `DAITUbanwdmx.flv`, vinculado no catálogo BR à técnica 21006027 do Madara. O vídeo de 7.433.071 bytes difere dos 603.860 previstos. Uma amostra decodificada mostra dois Susanoos. A identidade do recurso de batalha continua não verificada.
- **Enterro de Areia Gigante**. Vínculo direto do Gaara no catálogo BR com `21001304.f4v`. Arquivo original ausente. `fengyingCP.flv` corresponde a outra técnica. As cutscenes de Naruto, Sasuke, Itachi e as demais aguardam os arquivos de origem correspondentes.

[Hashes, quadro a quadro e evidências](verification-mapas-cenas-br.json)

## Reproduzir a revisão

A partir de `play/windows`, com Python, Pillow e FFmpeg disponíveis:

```sh
python central_br/recover_maps.py BNO-Mapas-Revisao-06.zip lote07.zip captura-br.zip cache-local-exportado.zip
python -m central_br.prepare_kazemaru Kazemaru.zip BNO-Recursos-PC.zip pasta-xml BNO-Kazemaru-Efeitos-BR.html
python central_br/verify_cutscene.py original.flv PeienTD_dibaotianxing-4K-review.flv --output verificacao.json
```

O programa de mapas aceita ZIPs locais com blocos do build declarado. A prévia de Kazemaru exige `SkillAction.xml`, `Effect.xml` e o XML de cada um dos dois modelos. Os ZIPs, SWFs, vídeos e imagens seguem nos pacotes de revisão. A main recebe as ferramentas, o catálogo, o checkpoint e as evidências. O EXE 0.6.6 continua sendo o executável de teste.
