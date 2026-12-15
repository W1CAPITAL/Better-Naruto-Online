# Central BR e comparador dos protagonistas

O launcher encontra os HTML ao lado do EXE, inclusive quando empacotado. Em **Eventos**, use **Abrir Central BR** para consultar os seis painéis e **Ver jutsus** para comparar os movimentos. Esses recursos funcionam no navegador. As preferências ficam no armazenamento local e podem depender da pasta e do navegador.

## Reproduzir os arquivos privados

A partir de `play/windows`, com as dependências do projeto instaladas, use uma pasta de saída existente. Substitua os nomes das pastas de entrada pelos locais correspondentes.

```sh
python central_br/build_br.py PT ../../docs/remake saida/Central-BR.html
python -m central_br.build_comparison PT pacote062 pacote063 saida
python central_br/verify_br.py saida/Central-BR.html
```

- A primeira etapa consome os arquivos decodificados `NinjaInfoCFG.json`, `SkillCFG.json` e `NinjaSkill.json` do conjunto PT, o aviso datado em `br.json` e as referências históricas do projeto. O calendário é estático. Atualizar a fonte, datas, quantidades esperadas e testes juntos.
- A segunda usa `SkillAction.xml`, `Effect.xml`, `SkillCFG.json`, os XML de ações nomeados por ID de modelo e os quatro `Luta-ID.swf` correspondentes. As duas raízes de pacote precisam conter `Arte/Natal/Modelos`. A saída inclui `Jutsus.csv` com marcos de impacto contados a partir de zero. O comparador mantém o tempo das poses do ator e não executa scripts do cliente.
- A última etapa usa Playwright para Python e Chromium. A variável opcional `CHROMIUM` aponta para o executável já instalado. A verificação cobre telas de 390 e 1.366 pixels, seis páginas, persistência, simulação de perseguição, custo e reserva.

As referências de servidor são preenchidas pelo jogador. As projeções, gatilhos de perseguição e valores históricos precisam de conferência na versão em uso. O navegador não interage com a conta do jogo. Manter entradas privadas, o catálogo e os HTML gerados fora do Git.
