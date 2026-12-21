# Arte do Vale da Vigília

## Modelos

Os arquivos `cloudflare/play3d/ecos/art/vigia.glb` e `cloudflare/play3d/ecos/art/batedora.glb` usam corpos MakeHuman gerados pelo Ara 3D Gen 0.30.0 e o quimono de Mindfront. Os recursos usados são CC0. As figuras foram geradas para o S1. [Ara 3D Gen](https://github.com/olatunde85/3d-gen) · [Licença do vestuário](https://www.makehumancommunity.org/assets/assetpacks/dress01.html)

| Figura | Parâmetros principais | Malha e transferência |
| --- | --- | --- |
| Vigia | Adulto de 31 anos, cabelo curto, quimono azul, semente 54723 | 15.192 triângulos, 1,87 MB |
| Batedora | Adulta de 26 anos, cabelo preso, quimono vinho, semente 28741 | 17.440 triângulos, 2,13 MB |

Ambos foram exportados com `--detail low --weapon sword --animations idle,walk,run,sword_slash,sword_block,roll_forward,hit_front,death_forward`. Preserve a escala, os ossos e os pesos da malha ao atualizar. A otimização reduziu a geometria e limitou as texturas WebP a 1.024 px. O cliente reutiliza os arquivos carregados para clonar as figuras com ossos e animações independentes. O modo leve reduz a resolução e a vegetação fina.

## Imagens geradas

As duas imagens foram criadas com a ferramenta integrada ImageGen e codificadas em WebP. A imagem enviada serviu de referência de composição cartográfica. Os lugares desenhados são os do Vale da Vigília.

### `cloudflare/play3d/ecos/art/mata-difusa.webp`

> Create a production environmental texture for an original third-person fantasy action game set in a misty Japanese mountain frontier. Square 1:1 tileable albedo map of a forest floor only, orthographic overhead with zero perspective and absolutely no directional shadows, close realistic sun-bleached yellow-green grass tufts, dark olive moss, exposed warm wet earth, scattered tiny gray slate chips and sparse fallen golden needles. Fine natural photographic material grain at 2K detail, natural muted spring greens and late-summer ochre, medium brightness. Maintain even texture density, use variation at millimeter and centimeter scales, and make all four edges seamless. No labels, faces, trees, lettering, graphics, white margin, grid, watermarks or borders. This is a repeating texture applied to real 3D terrain.

### `cloudflare/play3d/ecos/art/vale-atlas.webp`

> Use case: stylized-concept. Render an ORIGINAL regional world map art for a realistic third-person shinobi fantasy RPG. Vertical near-square top-down cartographic background of a narrow traversable mountain valley in an imagined feudal-Japanese frontier. Match this game layout: ruined stone arch and small temple court on the NORTH (near the top fifth), a single winding light stone route through the CENTRAL valley dotted with dark cedar forests, an intimate timber-and-rooftile hamlet and bright amber shrine clearing in the SOUTH (near the bottom fifth), a thin glimmering blue tributary flowing on the western edge, distant rocky ridges on the eastern and western edges. The map should be a richly painted orthographic geographic illustration with distinct amber forest patches, jade glades, dark cypress, cool slate rock and hazy golden paper underpainting. Fine realistic foliage and topography, restrained gold ink contour accents; elegant dark RPG art direction readable as a background behind later place labels. Fill the frame with land, leave the central path readable. Completely original geography and architecture. No labels, typography, letters, compass rose, overhead HUD, legend, character poses, existing franchise names or shapes, blank margins, footer, watermarks or writing.

O cliente posiciona o marcador do atlas com as coordenadas recebidas do S1. Os marcadores e os nomes ficam na interface.
