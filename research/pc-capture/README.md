# PC Capture — análise estática preliminar

## Escopo e cobertura

- Captura: \`capture_20261211_141826\` (11/12/2026, 14:18:26).
- 27 requisições HTTP.
- 23 assets estáticos: 13 JavaScript, 2 CSS e 8 imagens (1.896.701 bytes).
- 1 corpo JSON de API (1.336 bytes) e 5 arquivos de metadados; 29 entradas no ZIP (1.993.700 bytes descompactados).
- 0 SWF e 0 XML.
- Nenhum frame WebSocket observado; 81 observações TCP no relatório.
- Análise estática sem erros reportados.

Esta é uma captura da tela de login. Não contém carregamento do mapa nem evidência de gameplay. A ausência de SWF/XML nesta amostra não prova que o cliente PC não os carregue depois da seleção de servidor.

## Superfícies e símbolos encontrados

Os bundles contêm 110 símbolos \`GSY.*\` distintos, com 506 ocorrências. Entre os nomes encontrados estão:

- \`GSY.config.get\` — 64 ocorrências
- \`GSY.util.getUrlParam\` — 37 ocorrências
- \`GSY.config.set\` — 31 ocorrências
- \`GSY.util.echo\` — 26 ocorrências
- \`GSY.gamebox.message\` — 18 ocorrências
- \`GSY.gamebox.cAjaxCallback\` — 18 ocorrências
- \`GSY.gamebox.closeLoginDialog\` — 17 ocorrências
- \`GSY.gamebox.loginFlag\` — 14 ocorrências
- \`GSY.util.random\` — 13 ocorrências
- \`GSY.util.ajax\` — 11 ocorrências
- \`GSY.gamebox.userRuningData\` — 11 ocorrências
- \`GSY.namespace\` — 10 ocorrências
- \`GSY.gamebox.jsonTojsonStr\` — 9 ocorrências
- \`GSY.gamebox.loginMainType\` — 9 ocorrências
- \`GSY.gamebox.eval\` — 8 ocorrências
- \`GSY.gamebox.loginType\` — 8 ocorrências
- \`GSY.gamebox.uploadLoginLog\` — 8 ocorrências
- \`GSY.gamebox.cAjax\` — 8 ocorrências
- \`GSY.gamebox.uploadLog\` — 7 ocorrências
- \`GSY.cookie.get\` — 6 ocorrências
- \`GSY.gamebox.FBloginCallback\` — 6 ocorrências
- \`GSY.gamebox.jsonToPostStr\` — 6 ocorrências
- \`GSY.config.resizeCode\` — 6 ocorrências
- \`GSY.cookie.set\` — 5 ocorrências
- \`GSY.gamebox.loginCallback\` — 5 ocorrências
- \`GSY.gamebox.setUserData\` — 5 ocorrências
- \`GSY.util.urlToJson\` — 5 ocorrências
- \`GSY.config._setting\` — 5 ocorrências
- \`GSY.gamebox.tpl\` — 4 ocorrências
- \`GSY.str.cut\` — 4 ocorrências
- \`GSY.gamebox.login\` — 4 ocorrências
- \`GSY.gamebox.delayTimeOut\` — 4 ocorrências
- \`GSY.config.scrollCode\` — 4 ocorrências
- \`GSY.gamebox.loginCallbackError\` — 3 ocorrências
- \`GSY.gamebox.getLocalGameData\` — 3 ocorrências
- \`GSY.gamebox.initUserData\` — 3 ocorrências
- \`GSY.str.len\` — 3 ocorrências
- \`GSY.util.loadCssCount\` — 3 ocorrências
- \`GSY.dialog.show\` — 3 ocorrências
- \`GSY.gamebox\` — 3 ocorrências
- \`GSY.gamebox.cAjaxNo\` — 3 ocorrências
- \`GSY.gamebox.initAdsDate\` — 2 ocorrências
- \`GSY.gamebox.initNewDate\` — 2 ocorrências
- \`GSY.gamebox.getUserUid\` — 2 ocorrências
- \`GSY.gamebox.getUserToken\` — 2 ocorrências

### Endpoints observados nos scripts

- \`/api/?m=serverlist\` — 11 ocorrências estáticas
- \`/api/?m=user.getLoginUser\` — 2 ocorrências estáticas

Os scripts também contêm referências a \`GSY.gamebox.getUserUid\`, \`getUserToken\`, \`selectLoginUser\`, \`deleteLoginUser\`, \`login\`, \`initUserData\`, \`getLocalGameData\`, \`userRun\`, \`userRunCodeStatus\` e \`userRunCodeMessage\`. São nomes de símbolos do Gamebox/login; a captura não demonstra que todos foram chamados nem revela o significado completo de seus parâmetros.

## Interpretação correta

- \`mail\`, \`dress\`, \`gift\`, \`level\`, \`sun\` e termos semelhantes aparecem como strings em bundles. Podem pertencer a traduções, bibliotecas de terceiros ou código de login. Não são confirmação de sistemas de correio, vestes, cupons, moedas ou eventos no jogo.
- \`/api/?m=serverlist\` e \`/api/?m=user.getLoginUser\` são os dois padrões de endpoint de API encontrados estaticamente. A amostra não fornece um inventário de endpoints de gameplay.
- A captura não observou frames WebSocket. As 81 observações TCP não bastam para identificar o protocolo de gameplay.
- O inventário de UI em tempo de execução não foi coletado nesta captura; para isso, usar REA \`inspect_web_page\` com accessibility/script sources e a rotina local \`ui_inventory.py\` quando o CEF estiver ativo.

## Próxima captura necessária

1. Iniciar o cliente PC pelo Better Naruto Online com Scraper experimental habilitado.
2. Listar targets CEF no endpoint \`127.0.0.1:9222\`.
3. Entrar no servidor e aguardar o mapa terminar de carregar.
4. Inspecionar a página com REA e coletar DOM/acessibilidade/scripts sem ler cookies ou valores de armazenamento.
5. Navegar manualmente por telas de personagens, lojas, eventos, correio e sistemas; observar a sessão e correlacionar com loader/cache/SWF.
6. Exportar Evidence local, revisar segredos e publicar apenas metadados sanitizados.

## Integridade

Os hashes SHA-256 por recurso estão em \`summary.json\`. A lista completa de métodos e metadados também está no JSON.
