# Acervo BR e exportação com o cliente aberto

O catálogo mobile guardado no projeto lista 57.806 caminhos, com 8.344.500.149 bytes declarados. O cruzamento com seis capturas locais conferiu 2.414 caminhos por tamanho e SHA-256. Faltam arquivos para 55.392 caminhos desse catálogo. A soma de variantes verificadas por caminho é 295.231.408 bytes. Um caminho pode representar uma peça de um mapa, um quadro ou um arquivo de configuração. As contagens não equivalem a mapas completos ou personagens jogáveis.

Os dois ZIPs do scraper e a cópia de Roaming têm os mesmos 1.694 pares de caminho e SHA-256 no conjunto reconhecido. As fontes anteriores somaram 720 caminhos distintos. O JSON de Recursos do PC fornecido só repete o catálogo. Os arquivos de mídia permanecem nas capturas originais. Cinco pacotes do cliente contêm 87 itens internos distintos por caminho e SHA-256, entre eles SkillCFG e Battlestance. Esses itens são registrados à parte, com o build do pacote de origem.

O comando abaixo produz um CSV completo por build, categoria e referência, um CSV das cópias verificadas com SHA-256, a cobertura por build, os itens internos dos pacotes e um resumo JSON. Cada caminho recebe um estado. Use os nomes locais dos arquivos de captura no comando.

```sh
python play/windows/audit_catalog.py --catalogo play/windows/assets/catalog.tsv.gz --zip captura.zip --cef cache-do-cliente.zip --saida cobertura
```

Para a cópia do cache CEF, o programa lê os blocos de mídia do domínio BR conhecido e cruza os caminhos com o catálogo. O relatório registra os nomes das capturas e identifica o conteúdo pelo digest. O alcance da coleta corresponde aos recursos encontrados nessas fontes e ao catálogo de referência, que pode divergir do cliente atual.

**Fechar jogo** está na barra da página Jogo online. A ação envia o pedido normal de fechamento à janela do cliente, inclusive quando está integrada ou minimizada. Se o cliente continuar ativo, a interface oferece fechamento forçado com confirmação para o processo que o BNO acompanha.

**Recursos → Exportar tudo em ZIP** relê os perfis detectados. No Windows, a leitura usa o compartilhamento permitido pelo sistema. Arquivos bloqueados ou removidos durante a leitura são contabilizados e os demais entram no ZIP. A exportação é parcial se algum arquivo ficar indisponível. Os inventários JSON do PC abrem como listas. O tratamento dos logs do Android permanece disponível.

[Totais do acervo](verification-acervo-br.json) · [Validação do ZIP do PC](verification-exportacao-br.json)

A leitura do cache também confere extensões de mídia nos caminhos versionados do domínio BR que estejam fora do catálogo. Esta captura não acrescentou caminhos fora dele. O portal público estava acessível, mas a consulta aos endereços de amostra no CDN não forneceu acesso aos arquivos neste ambiente. Os totais não demonstram que todos os caminhos declarados ainda existem no CDN.
