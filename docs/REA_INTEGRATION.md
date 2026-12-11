# Integração do REA — Better Naruto Online

## Escopo desta integração

Esta integração usa o **REA (Reverse Engineer Anything)** como analisador complementar do cliente Windows. O REA não substitui o PC Scraper do Better Naruto Online: ele acrescenta inspeção passiva do CEF/Chromium, análise estática dos scripts JavaScript e inspeção de binários/artefatos.

O roteiro fica restrito à **Etapa 1**: descoberta e demonstração de ferramentas no cliente. Etapas 2 e 3 só podem começar após o usuário escrever explicitamente `ETAPA 2` ou `ETAPA 3`.

## Instalação do plugin no Codex

O REA não aparece como integração nativa disponível neste ChatGPT. O repositório oficial fornece um plugin local para Codex CLI, Claude Code e Cursor. Para o Codex CLI no Windows:

1. Verifique Node.js: REA requer Node 22.23.4+, 24.22.1+ ou 26.12.1+.
2. Adicione o marketplace e instale o plugin:

```powershell
codex plugin marketplace add morluto/rea
codex plugin add rea@rea
```

3. Reinicie o Codex CLI para carregar o servidor MCP e a skill.
4. Não instale simultaneamente o plugin e uma segunda inscrição MCP criada por `rea setup` para o mesmo cliente.

Se o PowerShell bloquear um shim `.ps1`, use o executável `.cmd` correspondente, por exemplo `codex.cmd` ou `npx.cmd`. Para comandos de uso único, o REA documenta `npx -y rea-agents@latest`.

O plugin não instala automaticamente Ghidra, IDA, Hopper ou JADX. A inspeção passiva do browser e a análise JavaScript não exigem um descompilador nativo. Para análise profunda de PE/DLL, configure um provedor nativo compatível, como Ghidra.

## Captura do cliente Windows

O cliente Better Naruto Online inicia o Naruto Online original e, quando **Scraper experimental** está habilitado, escolhe uma porta livre entre 9222 e 9232 para o endpoint CDP. Use a porta exibida no status do launcher; 9222 é apenas o padrão deste guia e pode já estar ocupada. Mantenha o endpoint restrito a loopback:

`http://127.0.0.1:<porta-exibida-pelo-launcher>`

Inicie o jogo pelo Better Naruto Online com **Scraper experimental** habilitado. Entre no servidor e carregue o mapa antes de concluir que a captura está completa. Se a porta escolhida for diferente, substitua 9222 nos comandos ou passe `-Endpoint "http://127.0.0.1:PORTA"` ao script local.

### 1. Descobrir os alvos CEF

```powershell
npx.cmd -y rea-agents@latest list-browser-targets http://127.0.0.1:9222 --json
```

Copie o `target_id` correspondente à página do jogo. Os IDs mudam entre instâncias.

### 2. Inspecionar a página sem alterá-la

```powershell
npx.cmd -y rea-agents@latest inspect-web-page http://127.0.0.1:9222 TARGET_ID --observation-ms 1000 --include-accessibility-text --include-script-sources --json
```

A inspeção é passiva: não navega, não clica, não executa JavaScript na página e não fecha o jogo. Pode retornar DOM, árvore de acessibilidade, scripts, recursos, metadados de rede/console durante a janela de observação, workers e tamanhos de frames WebSocket.

### 3. Analisar o bundle JavaScript

```powershell
npx.cmd -y rea-agents@latest analyze-web-bundle http://127.0.0.1:9222 TARGET_ID --json
```

O REA procura relações entre chunks, candidatos a rotas e endpoints, fingerprints de bibliotecas e declarações WebMCP estáticas. Candidatos estáticos não provam que uma rota foi executada nem que o inventário está completo.

### 4. Observar a navegação feita pelo usuário

```powershell
npx.cmd -y rea-agents@latest observe-web-session http://127.0.0.1:9222 TARGET_ID --observation-ms 60000 --json
```

Quando a observação estiver armada, navegue manualmente pelas telas do jogo durante a janela. O resultado registra navegações, reloads, redirects, falhas, eventos de ciclo de vida e encerramento do alvo.

O comando `capture-browser-scenario` também pode clicar e digitar, mas o modo `connect` navega primeiro para `start_url` e pode limpar o estado atual. Não o use numa sessão principal em andamento. Para cenários automatizados, use uma sessão de teste isolada e ações de navegação inofensivas.

## Análise offline das capturas existentes

O ZIP de captura do PC contém scripts JavaScript, CSS, imagens, eventos e metadados sanitizados. Depois de extrair a pasta `assets`, a análise estática pode ser executada com:

```powershell
npx.cmd -y rea-agents@latest analyze-javascript-application "CAMINHO_ABSOLUTO\assets" --detail complete --json > pc-js-evidence.json
```

O APK mobile pode ser analisado com `inspect-android-package`; o executável Windows e DLLs podem ser inventariados com `inspect-artifact`. Para pseudocódigo nativo é necessário um provedor compatível e o binário real. O executável original Naruto Online não está incluído na captura PC anexada a este projeto.

## Limite importante: Flash / ActionScript

O catálogo de formatos do REA não anuncia um descompilador SWF/ABC dedicado. A inspeção CDP do CEF pode ver a página que hospeda o jogo, scripts JavaScript, DOM, acessibilidade e metadados de rede, mas não deve ser tratada como prova de que todo o conteúdo Flash foi capturado.

Para SWF, ABC, classes ActionScript, símbolos e dependências Flash, mantenha o pipeline próprio do Better Naruto Online:
- `inspector/swf_inspector.py`;
- scanner de cache CEF/Flash;
- JPEXS / FFDec para descompilação e verificação;
- catálogo `resource.cfg` LZMA/AMF3 para enumerar recursos versionados.

O PC Scraper e o REA devem produzir Evidence separadas, com origem e limitações claras, para depois serem correlacionadas.

## Estado da captura PC conhecida

A captura de 11/12/2026 foi feita na tela de login:
- 27 requisições HTTP;
- 23 arquivos estáticos;
- 1 corpo JSON de resposta;
- nenhum WebSocket observado;
- 81 observações de conexão TCP;
- nenhuma pasta de cache CEF/Flash localizada.

Ela não é uma captura de gameplay. A próxima sessão precisa ocorrer depois do login, seleção do servidor e carregamento do mapa.

## Privacidade e integridade

- Não exporte cookies, Authorization, tokens, senhas, valores de formulários, arquivos de sessão ou dados pessoais da conta.
- O REA pode incluir texto de acessibilidade e fontes de scripts quando solicitado; revise a Evidence antes de publicar.
- Query values e conteúdo de scripts podem conter segredos. Armazene a Evidence localmente e sanitize antes de enviar ao GitHub.
- Preserve Evidence original, SHA-256, versão do cliente, endpoint, target ID, horário e limitações.
- Não conclua que uma função inexiste apenas porque ela não apareceu numa captura parcial.

## Prompt de investigação para o Codex

Com o jogo já aberto e o REA plugin carregado, peça:

> Use a skill REA e a skill naruto-online-rea-investigation. Investigue somente a Etapa 1 do Better Naruto Online. Liste os alvos em 127.0.0.1:9222, identifique a página CEF do Naruto Online, faça inspeção passiva, analise o bundle JavaScript e prepare uma janela de observação para eu navegar manualmente pelo jogo. Preserve Evidence local com hashes e limitações. Não use capture-browser-scenario na sessão principal, não acesse valores de cookies/armazenamento, não execute chamadas de compra ou alteração de conta, e não inicie Etapa 2 ou 3. Correlacione o que o REA encontrar com os eventos do PC Scraper e com o inventário SWF/CFG/XML já existente. Separe fatos observados, inferências e itens ainda desconhecidos.
