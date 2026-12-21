# Arte de Ecos da Brasa

## Figuras animadas

A versão 1.1.0 inclui oito modelos próprios em GLB. Usei os corpos MakeHuman e o gerador [Ara 3D Gen](https://github.com/olatunde85/3d-gen) 0.30.0. Cada arquivo contém 16 clipes. O cliente combina golpes com espada, socos, chute, defesa, salto e rolamento de acordo com o equipamento. O módulo `wardrobe.js` ajusta cabelo, faixas e acessórios aos ossos da cabeça e da coluna. Os parâmetros, trajes e sementes estão em `art-tools/shinobi.mjs`.

| Modelo | Função no Vale | Adaptação da aldeia offline |
| --- | --- | --- |
| vigia | Guarda de Pedra | Punho de Pedra |
| batedora | Passo de Brisa | Dançarina dos Ventos |
| nascente | Maré Serena | Garra das Águas |
| brasa | Fio de Brasa | Olho das Chamas |
| trovao | Pulso do Trovão | Lâmina das Trevas |
| ronin | Patrulha e Zelador | Mascarados e ladrão |
| mensageiro | — | Naruto |
| rival | — | Sasuke |

Para gerar novas malhas, entre em `art-tools` com Node 24 e execute os comandos abaixo. O processo reutiliza exportações anteriores da pasta `shinobi`. Para testar parâmetros novos use uma pasta de trabalho limpa. Confira as animações da saída `shinobi/ready` antes de atualizar os GLBs em `cloudflare/play3d/ecos/art`.

```sh
npm install --no-save ara3d@0.30.0 @gltf-transform/core@4.3.0 @gltf-transform/extensions@4.3.0 @gltf-transform/functions@4.3.0 meshoptimizer@0.25.0 sharp@0.34.5
node shinobi.mjs
```

O importador da aldeia usa o ZIP, o atlas e os retratos locais fornecidos pelo jogador. Esses recursos ficam no computador do jogador.

## Imagens geradas

As imagens foram criadas com a ferramenta integrada ImageGen e codificadas em WebP. A imagem enviada serviu de referência de composição cartográfica. Os lugares desenhados são os do Vale da Vigília.

### `cloudflare/play3d/ecos/art/mata-difusa.webp`

> Create a production environmental texture for an original third-person fantasy action game set in a misty Japanese mountain frontier. Square 1:1 tileable albedo map of a forest floor only, orthographic overhead with zero perspective and absolutely no directional shadows, close realistic sun-bleached yellow-green grass tufts, dark olive moss, exposed warm wet earth, scattered tiny gray slate chips and sparse fallen golden needles. Fine natural photographic material grain at 2K detail, natural muted spring greens and late-summer ochre, medium brightness. Maintain even texture density, use variation at millimeter and centimeter scales, and make all four edges seamless. No labels, faces, trees, lettering, graphics, white margin, grid, watermarks or borders. This is a repeating texture applied to real 3D terrain.

### `cloudflare/play3d/ecos/art/vale-atlas.webp`

> Use case: stylized-concept. Render an ORIGINAL regional world map art for a realistic third-person shinobi fantasy RPG. Vertical near-square top-down cartographic background of a narrow traversable mountain valley in an imagined feudal-Japanese frontier. Match this game layout: ruined stone arch and small temple court on the NORTH (near the top fifth), a single winding light stone route through the CENTRAL valley dotted with dark cedar forests, an intimate timber-and-rooftile hamlet and bright amber shrine clearing in the SOUTH (near the bottom fifth), a thin glimmering blue tributary flowing on the western edge, distant rocky ridges on the eastern and western edges. The map should be a richly painted orthographic geographic illustration with distinct amber forest patches, jade glades, dark cypress, cool slate rock and hazy golden paper underpainting. Fine realistic foliage and topography, restrained gold ink contour accents; elegant dark RPG art direction readable as a background behind later place labels. Fill the frame with land, leave the central path readable. Completely original geography and architecture. No labels, typography, letters, compass rose, overhead HUD, legend, character poses, existing franchise names or shapes, blank margins, footer, watermarks or writing.

O cliente posiciona o marcador do atlas com as coordenadas recebidas do S1. Os marcadores e os nomes ficam na interface.

### `cloudflare/play3d/ecos/art/bordo-ramo.webp`

> Use case: photorealistic-natural. Game asset, transparent alpha cutout. One wide, natural Japanese maple tree branch seen close up, a spreading spray of deep amber and green fine maple foliage on visually distinct branchlets, viewed broadside from roughly level. Real measured leaf silhouettes, varied warm and dark tones, fine small leaves along the entire branched silhouette. Branch extends left to right and slightly diagonally. Neutral diffuse late afternoon daylight, flat material scan exposure without cast ground shadow. Entire branch inside frame with generous empty transparent margins so it can be repeated in 3D foliage cards. No trunk, lettering, scenery, frame, dark backdrop, or white fill. Keep spaces between forked sprays transparent. Clear, fairly opaque individual groups of foliage visible at game distance. Output one high quality standalone asset with real alpha, around square.

### `cloudflare/play3d/ecos/art/cipreste-tabua.webp`

> Use case: photorealistic-natural. Single game PBR base-color input texture, square, perfectly overhead orthographic close-up of broad old horizontal exposed cypress wood planks with warm gray-brown wood grain, tiny knots and fine splits. Seamless tileable surface on all four sides. Carefully balanced and neutral albedo, very fine fiber details, muted variation; diffuse even daylight; keep relief and shadows subtle. For large timber village walls and beams, so unpainted and several narrow clear join lines, no equipment, no text, no frame, no perspective, no border, no alpha. All of the image is the wood surface.
