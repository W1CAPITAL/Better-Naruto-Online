# Downloads do Better Naruto Online Play

| Plataforma | Download | Requisitos |
|---|---|---|
| Windows | **[Baixar EXE](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.exe)** | Windows 10/11 x64. Cliente oficial apenas para jogar online |
| Android | **[Baixar APK](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/BetterNarutoOnline.apk)** | Android 7 ou superior, ARM64 |

[Versões e notas da última publicação](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest) · [Verificar SHA-256](https://github.com/W1CAPITAL/Better-Naruto-Online/releases/latest/download/SHA256SUMS.txt) · [Histórico](https://github.com/W1CAPITAL/Better-Naruto-Online/releases)

Os links apontam para o último par publicado. Os arquivos desta pasta representam o par preparado nesta revisão. Confira os números no [manifesto](versions.json). Os instaladores com número no nome e o ZIP portátil 0.3.4 são versões antigas.

O [EXE portátil 0.5.5](../play/windows/) inclui o modo **Batalha + FPS** para a janela online integrada. Em tela cheia (F11), leve o mouse ao centro da borda superior, clique em **Batalha + FPS** e depois em **60**. **Comparar** mostra as duas imagens lado a lado. O contador separa a meta da saída medida e dos quadros gerados. F6 liga os efeitos e a geração de quadros com ampliação até 4K. **Direto** volta à imagem do cliente. O BNO preserva os arquivos do jogo e a velocidade da partida.

No Android, a 1.3.23 tem assinatura e pacote próprios e pode ser instalada ao lado da 1.3.22. Faça login novamente. Se a primeira missão parar, abra **Controles → Copiar logs** antes de voltar aos servidores. [Diagnóstico, scraper e código](../play/androidwork/). Abra na horizontal e selecione o servidor habitual no portal brasileiro. A edição é experimental.

## Publicar uma atualização

Com Python 3.11 ou superior, execute na raiz do repositório. Por exemplo, para atualizar só o Windows ou só o Android, use uma das linhas abaixo com a nova versão e o arquivo já compilado. Também é possível usar as duas opções no mesmo comando.

```sh
python tools/prepare_play.py --windows 0.4.3 dist/BetterNarutoOnline.exe
python tools/prepare_play.py --android 1.3.24 dist/BNO-Play.apk
```

1. Use o APK assinado com a chave compatível com a instalação anterior. Guarde a chave fora do repositório.
2. Confira o par com `python tools/prepare_play.py --check`. A plataforma sem atualização conserva o arquivo e a versão anteriores.
3. Inclua o binário atualizado, `release/versions.json` e `release/SHA256SUMS.txt` no mesmo commit. Quando a alteração chegar à `main`, [Publicar BNO Play](https://github.com/W1CAPITAL/Better-Naruto-Online/actions/workflows/release-play.yml) fará a publicação.
4. O fluxo prepara um rascunho com os três arquivos, baixa o conjunto e compara os hashes antes de marcar a Release como a mais recente. Uma falha mantém a última publicação disponível. Para retomar o rascunho, execute o fluxo novamente na `main`.

A automação distribui os binários fornecidos. Alterar apenas o código-fonte não gera um novo APK ou EXE. O build legado 0.3.5 guarda os resultados nos artefatos do Actions.
