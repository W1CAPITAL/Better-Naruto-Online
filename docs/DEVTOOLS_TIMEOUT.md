# Diagnostico do timeout DevTools

## Sintoma observado

A janela antiga do Inspector mostrava:

`DevTools indisponivel: <urlopen error timed out>`

Isso nao provava que o CEF estivesse sem depuracao. O Inspector consultava uma porta fixa e podia esperar o HTTP expirar sem verificar primeiro se havia um listener TCP, nem procurar a porta dinamica escolhida pelo launcher.

## Alteracao na 0.3.1

- Verifica primeiro se existe listener TCP em loopback.
- Tenta a porta preferida e depois o intervalo local 9222-9232.
- Consulta rotas CEF atuais e legadas: `/json/list`, `/json/version` e `/json`.
- Reduz o timeout por rota e mantem a descoberta fora da thread da interface.
- Diferencia porta fechada de porta TCP aberta sem resposta HTTP.
- Quando encontra uma porta diferente, atualiza o campo da interface para a porta real.

## O que um timeout ainda pode significar

Se uma porta TCP estiver aberta mas nenhum endpoint HTTP responder, o processo pode ter ignorado `--remote-debugging-port` ou o bootstrap CefSharp pode nao ter publicado o servidor DevTools. A captura nao deve ser marcada como ativa nesse caso.

O cliente fornecido usa CefSharp 75.1.14 / Chromium 75. O pacote nao possui o codigo-fonte C# do launcher oficial, portanto nao e possivel garantir por compilacao que a propriedade `CefSettings.RemoteDebuggingPort` esteja configurada dentro do processo original.

## Capturas

Quando DevTools responder, o Inspector usa CDP para registrar metadados HTTP, corpos JSON/form sanitizados, respostas JSON sanitizadas, recursos estaticos permitidos, frames WebSocket de texto/JSON sanitizados e metadados de conexoes TCP. Ele nao descriptografa sockets Flash independentes nem exporta credenciais ou payloads binarios completos.
