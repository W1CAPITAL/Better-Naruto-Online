# Hermes Ninja no Windows 0.6.6

Abra **Central BR → Hermes Ninja**. O diálogo executa as verificações no worker do launcher e mantém o mesmo histórico local em SQLite.

- **Diagnóstico** usa os componentes verificados, o inventário carregado e a edição BR registrada na Central. O histórico conserva até 100 observações alteradas consecutivas.
- **Buscar eventos BR** consulta o índice de anúncios da comunidade oficial em português. A edição mais recente reconhecida no índice é buscada no domínio principal e o leitor apresenta as janelas que consegue interpretar, com link e data. O SQLite preserva a última leitura se o fórum ou o texto mudarem. Datas anunciadas podem variar por conta e servidor. [Fórum BR](https://forum-narutopt.narutowebgame.com/) · [Referência do formato de dezembro](https://naruto.narutowebgame.com/pt/articlelist/notice/anuncio_de_manutencao_de_rotina_20261210)
- **Analisar farm e equipe** recebe o JSON gerado em **Central BR → Meu servidor → Exportar dados**. A estimativa considera entradas, gastos, prazo e reserva separada de cupons e lingotes. A formação compara aberturas usando somente as perseguições escolhidas, o estado produzido e a ordem das posições. O formato do arquivo existente é compatível. Estimativas dependem dos valores escolhidos e dos talentos disponíveis. Mantenha `Central-BR.html` junto ao executável.
- **Medir desempenho** amostra CPU e memória residente do cliente e do auxiliar de vídeo. Quando a apresentação está ativa, mostra medianas recentes de capturas novas, geradas e apresentadas, resolução, descartes e tempo ocupado pelo processamento. Um teste A/B entre Batalha e Leve na mesma cena ajuda a interpretar saída abaixo da meta. Carga total da GPU, VRAM e FPS interno do cliente exigem ferramentas de medição próprias.

A busca é acionada pelo clique, restrita ao fórum BR e ao endereço de notas oficiais. As respostas têm tamanho máximo de 2 MiB e tempo de conexão de 8 segundos por página. O leitor guarda o texto mínimo do calendário. A medição e o perfil do planejador ficam em memória. O diagnóstico persistido contém contagens e estados.

## Testar com o código da main

Em `play/windows` instale `requirements.txt`, gere o catálogo com `python scripts/build_index.py` e execute `python -m unittest discover -s tests -v`. Para gerar a arte original do launcher antes do teste de janelas, execute `python scripts/generate_assets.py`. O teste `python tests/smoke.py` abre o diálogo Hermes e confere o diagnóstico. A preparação automatizada do Windows inclui o calendário embarcado para o diagnóstico e testa a abertura do binário.
