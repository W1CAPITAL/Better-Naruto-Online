# Armazenamento, catalogo e espelhamento de recursos

## Numeros verificados

O arquivo `resource.cfg` associado a captura mobile / Storm 1.3.20, build derivada `PT_NarutoAlpha9.44Build300`, lista:

- 57.806 entradas validas;
- 8.344.500.149 bytes declarados: 8,34 GB decimais ou aproximadamente 7,77 GiB;
- 5 pacotes e 87 itens descritos no XML de pacotes;
- cada entrada possui sua propria tag/build. Nao use a tag de `entry.swf` para todos os recursos.

Isso e um catalogo de disponibilidade/tamanho, nao um download completo. O ZIP mobile continha 667 recursos efetivos, aproximadamente 50,35 MB. Os 8,34 GB nao foram baixados integralmente.

## O que esta no GitHub e o que esta no checkpoint

Na `main` verificada em 11/12/2026, a pasta `Resources/` contem 26 arquivos, totalizando 11.147.984 bytes. Entre eles estao `resource.cfg`, `entry.swf`, pacotes e configuracoes selecionadas. Isso nao representa os 667 arquivos mobile nem o catalogo completo.

O checkpoint local 0.4.0 recuperado contem os seguintes arquivos de pesquisa em `source-0.4.0/research/mobile-air/`:

- `resource-catalog.json.gz`: indice completo das 57.806 entradas;
- `catalog-viewer.html`: visualizador offline de um arquivo, com pesquisa e exportacao CSV;
- `resource-cfg-summary.json`: resumo de categorias, extensoes, tamanhos e builds;
- `mobile-air-manifest.json.gz`: caminhos, origens, tamanhos e SHA-256 dos 667 recursos capturados;
- `mobile-capture-analysis.json.gz`: analise metadata-only dos 170 SWF e 75 XML;
- `feature-index.json.gz`: indice de nomes de funcoes, classes, traits, plugins e referencias de sistemas;
- `FEATURE_INVENTORY.md`: resumo legivel da analise.

**Importante:** o catalogo comprimido, o visualizador offline e os indices completos estao no checkpoint 0.4.0 local; ainda nao estao todos versionados na `main`. A `main` contem o resumo publico em `research/mobile-air/resource-cfg-summary.json` e esta documentacao.

## Como consultar o catalogo offline

1. Extraia `Better-Naruto-Online-0.4.0-CHECKPOINT.zip`.
2. Abra `source-0.4.0/research/mobile-air/catalog-viewer.html` no Chrome ou Edge.
3. Pesquise por caminho, extensao, categoria ou tag/build.
4. Use a exportacao CSV para criar uma lista de recursos a espelhar.
5. Consulte a tag individual de cada entrada antes de montar o mirror.

O visualizador pesquisa metadados. Ele nao baixa automaticamente os 8,34 GB.

## Como espelhar recursos

Com o codigo 0.4.0 extraido, inicie o launcher/Inspector e importe o `resource.cfg` se ele nao for detectado na sessao. Selecione apenas as categorias/arquivos necessarios, escolha uma pasta local e use o mirror. Depois, analise a pasta com:

```powershell
py -3 tools/analyze_resource_mirror.py "C:\caminho\resource-mirror" "C:\caminho\mirror-analysis.json.gz"
```

Para analisar uma captura de sessao exportada:

```powershell
py -3 tools/analyze_capture_archive.py "C:\caminho\capture.zip" "C:\caminho\capture-analysis.json.gz"
```

O mirror deve preservar caminho, tag, tamanho esperado, tamanho real e SHA-256. Recursos incompletos ou com tamanho/hash divergente devem ficar marcados como falha; nao os trate como completos.

## Git, Git LFS e limites do plano gratuito

- Codigo, documentacao e JSON pequeno devem ficar no Git comum.
- Arquivos grandes nao devem ser adicionados como blobs Git comuns.
- Git LFS possui cotas separadas de armazenamento e transferencia; um mirror de 8,34 GB decimais consome cerca de 7,77 GiB antes de considerar versoes e banda de download.
- Um repositorio publico pode consumir a quota de transferencia rapidamente se muitas pessoas baixarem todos os recursos.
- Para um mirror autorizado, use Git LFS ou object storage adequado, em lotes, com verificacao de quota e SHA-256. Nao tente subir dezenas de milhares de arquivos pelo upload web um por um.
- Mantenha o mirror local como fonte primaria ate existir destino de distribuicao e autorizacao expressa para os binarios.

Referencias oficiais: [About large files on GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) e [About Git Large File Storage](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage).

## Direitos e distribuicao

O repositorio pode preservar codigo proprio, ferramentas, manifestos, hashes, indices e analises que o usuario controla. Isso nao concede automaticamente direitos sobre SWF, imagens, audio, personagens, marcas ou outros assets do jogo. A publicacao de binarios deve seguir a autorizacao aplicavel do titular. Ate la, publique metadata-only e mantenha os assets no mirror local autorizado.
