# Lote 0.4.0 — PC Scraper de inventario

<text>Estado: checkpoint local recuperado; ainda nao publicado/mesclado na `main` e sem EXE Windows 0.4.0.</text>

## O que foi implementado no codigo do checkpoint

- **CDP multi-target:** auto-attach e captura por sessao para paginas, iframes e workers CEF suportados.
- **Inventario de UI:** botoes, links, campos sem valores, selects, formularios, tabs, roles, labels, iframes, scripts e arvore de acessibilidade.
- **Listeners:** consulta limitada de listeners por controle, com nome do handler e localizacao do script/linha.
- **Acoes passivas:** cliques confiaveis, submits, mudancas em selects/checkboxes e mutacoes resumidas de DOM; sem ler valores digitados, cancelar acoes ou alterar o fluxo do jogo.
- **JavaScript:** nomes de funcoes e registracoes de eventos encontrados estaticamente.
- **SWF/ABC:** tags, SymbolClass/ExportAssets, nomes de metodos ABC, classes, traits e strings de interesse.
- **Cabecalho Naruto:** decodificacao do cabecalho obfuscado de 19 bytes quando o comprimento ZWS pode ser reconstruido e validado.
- **Cache CEF/Flash:** extracao de SWF Naruto completos; blobs sem tamanho verificavel permanecem como candidatos.
- **Catalogo:** parser LZMA/AMF3 de `resource.cfg`, tags por recurso, tamanhos e categorias.
- **Mirror local:** download selecionado com limites, retomada e verificacao de integridade.
- **Analise offline:** ZIPs e espelhos locais, SHA-256 e indices JSON.GZ.
- **Diagnostico:** marcadores user-mode conhecidos e observacao TCP passiva; nao e bypass de protecao.

## Limites de coleta

O inventario de UI esta limitado a 300 controles por snapshot e a consulta de listeners a ate 200 controles por snapshot. Para mapear o jogo, navegue por cada tela e use **Capturar UI agora**: mapa, personagem, mochila, lojas, eventos, correio, sistemas e recompensas.

O DOM nao expoe controles desenhados dentro de Stage3D/Flash. O CDP tambem nao garante interceptar sockets privados do Flash PPAPI ou protocolos fora do Chromium. Por isso, correlacione CDP, cache, SWF/ABC, resource.cfg e observacao TCP sem afirmar cobertura total a partir de uma unica fonte.

## Catalogo mobile usado como referencia

- 57.806 entradas em `resource.cfg`;
- 8.344.500.149 bytes declarados (8,34 GB decimais / 7,77 GiB);
- 667 recursos efetivamente presentes no ZIP mobile (~50,35 MB);
- 170 SWF e 75 XML analisados;
- cada recurso possui sua propria tag/build.

O catalogo e um indice, nao o download integral. Veja [Armazenamento e catalogo](GITHUB_STORAGE.md) e [Economia e progressao](ECONOMIA_E_PROGRESSAO.md).

## Captura PC e validacao pendente

A captura PC disponivel e da tela de login: 27 requisicoes HTTP, 23 assets estaticos, 1 corpo JSON de API, 5 arquivos de metadados, 81 observacoes TCP, nenhum frame WebSocket e nenhum SWF/XML. Foram vistos simbolos de login/Gamebox, mas nao uma sessao de gameplay.

A validacao real do 0.4.0 no Windows/CEF ainda depende de:
1. compilar no GitHub Actions;
2. abrir o cliente Windows com Scraper experimental;
3. selecionar servidor e entrar no mapa;
4. capturar UI, scripts, eventos, loader, cache e recursos em cada tela;
5. comparar os resultados do PC com o indice mobile.

As sete observacoes anteriores na porta remota 6001 nao identificam, sozinhas, o protocolo ou o servidor de gameplay.

## Testes do checkpoint local

Executados em Python 3.13.5, no codigo extraido do checkpoint:

| Suite | Resultado |
|---|---:|
| Launcher | 21 aprovados |
| Inspector | 84 aprovados |
| Companion | 12 aprovados |
| **Total** | **117 aprovados** |

Esses sao testes unitarios locais. Nao equivalem a build Windows nem a validacao dentro do jogo.

## Estado de publicacao

- `main`: linha publicada 0.3.5.
- EXE e instalador em `release/`: 0.3.5.
- Codigo-fonte 0.4.0: checkpoint local recuperado.
- EXE/instalador 0.4.0: ainda nao gerados.
- Captura PC de gameplay: pendente.

Nao use links de release 0.4.0 ate que o workflow compile e publique os artefatos.
