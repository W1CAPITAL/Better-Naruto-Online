# Revisão de builds PT no BNO 0.6.7

Extraia `BNO-0.6.7-Revisao-Versoes-BR.zip` na mesma pasta que contém `BetterNarutoOnline.exe`. Confirme a substituição de `BNO-Conferir-Recursos-BR.html`. Em **Mais → Conferir arquivos BR**, é possível comparar capturas por build e abrir a prévia de animações. O pacote atualiza o painel local.

A auditoria encontrou 110 identificadores `PT_NarutoAlpha` distintos em três capturas. A área de combate indexa 181 caminhos em 33 builds observados. O catálogo fornece 2.380 caminhos PT esperados para a busca. A comparação aceita arquivos `.f4v` e caminhos sob `upstream/cdnnaruto-pt.oasgames.com/Versões/`. Um caminho que coincide com o catálogo é conferido pelo build e pelo tamanho. CRC e SHA-256 registram a origem dos arquivos lidos.

| Recurso | Evidência conferida |
| --- | --- |
| Efeito Chama Negra 2997 | `heiyan.swf` em `PT_NarutoAlpha7.77Build300`. A prévia reproduz 14 quadros da ação `dran`. |
| Modelo 11004842 | SWF de luta em `PT_NarutoAlpha6.20Build302`. A prévia percorre 42 ações. O nome do personagem permanece sem vínculo confirmado. |
| Kaguya | O acervo inclui dois retratos do Punho de Pedra (ID 10000501, 176 × 68 e 45 × 45) na árvore `PT_NarutoAlpha6.00Build300`. |
| OSSIA | A leitura estática encontrou referências aos três IDs de luta. O lote examinado continha 38 SWFs completos, sem um SWF-base de luta vinculado a esses três IDs. |

## Pendências no cliente

| Recurso | O que falta |
| --- | --- |
| Dançarina dos Ventos, Lâmina das Trevas e Punho de Pedra | SWFs-base de luta 10000301, 10000401 e 10000501 e arquivos das vestes 13104403, 13104404 e 13104405. Faltam a validação de ataque, perseguição, esotérica e troca integral da pele em partida. |
| Mapas | 305 dos 625 blocos dos cinco mapas da revisão, incluindo 30 do Norte da Folha. |
| Enterro de Areia Gigante | Arquivo original `PT_NarutoAlpha6.00Build300/assets/battle/video/21001304.f4v`, com 522.557 bytes declarados no catálogo. |
| Cutscenes | 41 dos 42 vídeos identificados aguardam remaster. A cena do Pain produzida no lote anterior ainda aguarda validação em jogo. |

O teste no Chromium cobriu a importação de um ZIP de teste, o filtro por build, o CSV, o atalho do conferidor e as 43 sequências da prévia. Os quadros da prévia usam os bitmaps e os tempos do acervo fornecido. A fidelidade da animação completa, a compatibilidade da arte com o cliente e o funcionamento em partida ainda precisam de teste. Nenhum SWF desta revisão foi aplicado ao cliente.

[Manifesto de verificação e hashes](verification-versoes-pt-067.json)
