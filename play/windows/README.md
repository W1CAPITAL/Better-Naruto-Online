# BNO Play 0.4.2 para Windows

[Baixar a edição Play](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe) · [Versões e hashes](../../release/versions.json)

## Abrir o jogo

Use Windows 10 ou 11 x64 com o cliente oficial. A versão pública contém o launcher da W1. Coloque o EXE ao lado da pasta `Naruto Online` ou indique a pasta que contém `Naruto Online.exe` em **Localizar instalação**. Se houver uma instalação salva disponível, ela terá preferência.

Clique em **Iniciar jogo**. Faça login e selecione o servidor pelo cliente. A janela separada é o padrão. Para integrar a janela, selecione **Jogar dentro do launcher** antes de iniciar. Se o cliente já estiver aberto, o BNO tenta voltar à janela da mesma instalação.

## Diagnóstico

- **Instalação** verifica a presença e o tamanho não nulo de 16 componentes, incluindo o processo auxiliar do navegador e o plugin Flash. A verificação não autentica os binários.
- **Jogo** exibe a linha do tempo da sessão. Use **Copiar logs** ou **Salvar TXT** mesmo depois que o cliente fechar. A lista conserva os últimos 120 eventos enquanto o BNO está aberto. O código de saída depende do processo observado.
- A linha do tempo acompanha a janela e o processo no Windows. Login, seleção do servidor, renderização do mapa e resultado da batalha pertencem ao cliente oficial.

## Recursos

**Recursos** abre uma referência pesquisável do catálogo mobile PT 9.44 Build 300. Há 57.806 caminhos e 8.344.500.149 bytes declarados. Cada caminho conserva sua versão de origem. O índice contém apenas nomes e tamanhos. A versão para PC pode usar outro inventário.

Use **Pasta** para comparar uma árvore de arquivos que mantenha os diretórios de versão. Use **ZIP ou JSON** para abrir uma captura local ou o relatório de transferências do BNO para Android. A leitura do ZIP consulta os metadados sem extrair ou executar seu conteúdo. Há um limite de 150 mil entradas por pasta ou ZIP. O limite do JSON é de 4 MiB e 20 mil registros.

- **Identificados** mostra os caminhos reconhecidos. O total de bytes usa um único registro por caminho e versão.
- **Falhas** inclui arquivos que falharam em algum momento. **Recuperados** separa os que depois tiveram resposta HTTP 200 com dados.
- **Sem registro** significa que a seleção não trouxe evidência sobre o item. Um arquivo compactado ou um cache com nomes transformados pode não ser reconhecido.
- Uma diferença de tamanho pode indicar uma versão ou representação diferente. A igualdade também não garante integridade. O leitor de recursos não altera a pasta do jogo.
- Dê dois cliques em uma linha para ver o caminho completo. **Exportar JSON** inclui todas as páginas do filtro atual. O relatório usa somente os nomes da referência e contagens locais.

## Compilar

Na raiz desta pasta, use Windows x64, Python 3.11 com Tk e o repositório completo. Execute `build_windows.bat`. O script gera a arte original do launcher e monta o índice a partir do `resource.cfg` no diretório Resources do projeto, após conferir seu SHA-256. Uma alteração da base exige revisar o formato e os totais de referência. O EXE fica em `dist`. A etapa de instalador requer Inno Setup 6 e é opcional.

Para testar com o ambiente Python ativo, execute na mesma pasta:

```powershell
python -m pip install -r requirements.txt
python scripts/generate_assets.py
python scripts/build_index.py
python -m unittest discover -s tests -v
python tests/smoke.py
```

O teste gráfico percorre seis telas com um perfil temporário. Ele não abre o cliente do jogo. A validação em conta real e da primeira missão permanece pendente.
