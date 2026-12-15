# Central BR e comparador dos protagonistas

O launcher encontra os HTML ao lado do EXE, inclusive quando empacotado. Em **Central BR**, use **Abrir Central BR** para consultar os seis painéis e **Ver jutsus** para comparar os movimentos. Esses recursos funcionam no navegador. As preferências ficam no armazenamento local e podem depender da pasta e do navegador.

## Reproduzir os arquivos privados

A partir de `play/windows`, com as dependências do projeto instaladas, use uma pasta de saída existente. Substitua os nomes das pastas de entrada pelos locais correspondentes.

```sh
python central_br/build_br.py PT ../../docs/remake saida/Central-BR.html
python -m central_br.build_comparison PT pacote063 pacote064 saida
python central_br/verify_br.py saida/Central-BR.html
```

- A primeira etapa consome os arquivos decodificados `NinjaInfoCFG.json`, `SkillCFG.json` e `NinjaSkill.json` do conjunto PT, o aviso datado em `br.json` e as referências históricas do projeto. O calendário é estático. Atualizar a fonte, datas, quantidades esperadas e testes juntos.
- A segunda usa `SkillAction.xml`, `Effect.xml`, `SkillCFG.json`, os XML de ações nomeados por ID de modelo e os quatro `Luta-ID.swf` correspondentes. As duas raízes de pacote precisam conter `Arte/Natal/Modelos`. A saída inclui `Jutsus.csv` com marcos de impacto contados a partir de zero. O comparador mantém o tempo das poses do ator e não executa scripts do cliente.
- A última etapa usa Playwright para Python e Chromium. A variável opcional `CHROMIUM` aponta para o executável já instalado. A verificação cobre telas de 390 e 1.366 pixels, seis páginas, persistência, simulação de perseguição, custo e reserva.

As referências de servidor são preenchidas pelo jogador. As projeções, gatilhos de perseguição e valores históricos precisam de conferência na versão em uso. O navegador não interage com a conta do jogo. Manter entradas privadas, o catálogo e os HTML gerados fora do Git.

## Conferir uma exportação de mídia BR

O leitor separado compara o índice de um ZIP exportado pelo launcher com os caminhos PT observados na captura de referência. Usa `SkillAction.xml` e `Effect.xml` da mesma compilação e `Elenco.csv` do pacote, além dos três JSON já utilizados na Central. Para gerar e testar o HTML, execute em `play/windows`.

```sh
python central_br/build_audit.py PT pacote063/Elenco.csv BNO-Recursos-PC.zip saida/BNO-Conferir-Recursos-BR.html
python central_br/verify_audit.py saida/BNO-Conferir-Recursos-BR.html BNO-Recursos-PC.zip
```

O leitor não envia dados, descompacta conteúdo ou altera o cache. Aceita ZIP comum em volume único e usa só a tabela central de até 24 MiB. Compara até 12 ZIPs, separa os candidatos de outras regiões dos arquivos BR de batalha e distingue a ausência do arquivo, o vínculo ausente e uma versão diferente por caminho, tamanho e CRC. O CSV contém somente as linhas do filtro. Arquivos com o mesmo nome podem pertencer a builds diferentes. Confirmar a origem por SHA-256 antes de integrar. As duas vestes têm vínculos de protagonista verificados. Técnicas sem dono confirmado ficam em grupo separado. Uma posição vazia não significa que o personagem não tenha aquela habilidade.

## Preparar um traje local para o cliente BR

Em `play/windows`, execute `python prepare_outfit.py alvo-br.swf doador.swf teste.zip` em uma pasta de trabalho. Use arquivos fornecidos pelo jogador. A origem visual pode ser de outra região. O conversor exige uma correspondência sem conflito para cada imagem usada pelo modelo BR. Valida os intervalos nas ações compartilhadas e mantém os eventos e a ordem dos elementos BR. Se o código de ação for diferente, todas as imagens usadas nele precisam ter sido identificadas nas demais ações. O arquivo de saída guarda as imagens, a lista de ações BR e a assinatura dos eventos e símbolos. O conversor não executa o doador nem escreve no cache.

Antes de integrar a arte ao pacote em `Arte/Natal/Modelos/Luta-ID.zip`, compare a técnica, os pontos de apoio e as poses com a ação PT. A compatibilidade estrutural sozinha não prova que o golpe é o correto. Efeitos específicos só cabem em imagens exclusivas da técnica. Quando habilidades diferentes usam a mesma imagem, mantenha o corpo neutro e o efeito separado.

## Ver as duas técnicas recuperadas do OSSIA

Execute em `play/windows` com os XML de ações e efeitos BR da mesma versão, os quatro modelos de batalha da comparação, a pasta Arte da 0.6.4 e os dois arquivos de efeito do acervo fornecido.

```sh
python -m central_br.build_stage PT pacote064/Arte origens saida/BNO-Dragoes-BR-064.html
python central_br/verify_stage.py saida/BNO-Dragoes-BR-064.html
```

A prévia usa as imagens de `zbz_shuilongdan.swf` e `ZHUJUE_huinanhuolongyandan.swf` e os eventos PT. É uma ferramenta separada para comparar poses e disparos. Os arquivos do OSSIA têm tamanhos diferentes dos listados no catálogo PT. A posição é ilustrativa e ficam de fora vetores, filtros, som e o efeito separado de impacto. Nenhum script dos arquivos é executado. O HTML não altera o cliente. Não contar como golpes validados em batalha.

## Complementar a comparação com os protagonistas do BR

O comparador do pacote 0.6.6 acrescenta as três vilas, a ficha do Punho e a veste de luta 13105204 do Lâmina. Para reproduzir a saída, reúna os SWFs BR fornecidos com nomes `Vila-ID.swf`, `Luta-ID.swf` e `Ficha-ID.swf`. Execute a partir de `play/windows` com a comparação 0.6.4 e a Central BR.

```sh
python central_br/add_protagonists.py BNO-Jutsus-0.6.4.html Central-BR.html SkillAction.xml modelos BNO-Jutsus-0.6.5.html
```

O nome de saída é o que o launcher abre para manter compatibilidade. O programa reutiliza as poses e marcas de impacto e confere a sequência antes de desenhar. A prévia HTML permanece no pacote distribuído.

## Comparar builds PT históricos e abrir os quadros do acervo

A revisão Windows 0.6.7 usa a saída de `build_audit.py` como índice de personagens e técnicas. Os novos geradores consomem o catálogo do projeto e as capturas locais. Execute em `play/windows`, com `saida/Revisao/Acervo-PT` criada.

```sh
python central_br/build_version_audit.py indice-anterior.html assets/catalog.tsv.gz ../../docs/remake/ossia-indice-067.json saida/BNO-Conferir-Recursos-BR.html BNO-Recursos-PC.zip BNO-Recursos-PC-Historico.zip
python -m central_br.build_archive_preview BNO-Recursos-PC-Historico.zip saida/Revisao/Acervo-PT/BNO-Previa-Acervo-PT.html
python central_br/verify_version_review.py saida/BNO-Conferir-Recursos-BR.html saida/Revisao/Acervo-PT/BNO-Previa-Acervo-PT.html
```

O ZIP histórico contém `heiyan.swf` e `11004842.swf` nas árvores PT. O leitor aceita arquivos `.f4v` e caminhos sob `upstream/cdnnaruto-pt.oasgames.com/Versões/` e preserva os registros de outros builds. O teste usa Playwright e Chromium. Os HTML gerados ficam na distribuição privada. [Evidências da revisão PT](../../../docs/remake/versoes-pt-067.md)
