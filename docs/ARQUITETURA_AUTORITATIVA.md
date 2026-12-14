# Arquitetura autoritativa — o que o cliente faz e o que o servidor decide

Este documento separa **o que o cliente exibe/calcula** de **o que o servidor decide e grava**. Ele dá base às Etapas 2 (proteção) e 3 (servidor privado) e evita confundir metadado estático com estado confirmado.

Escopo: somente leitura e análise. Nada aqui altera conta, saldo, combate ou servidor.

## Como ler cada linha

- **Autoridade** indica quem decide o resultado final.
- **Cliente** = executável/CEF/SWF rodando na máquina do jogador.
- **Servidor** = processo remoto que valida e persiste o estado.
- **Local** = efeito só visual, some no próximo sincronismo.

## Combate (One Hit Kill, Instant Win, God Mode)

| Elemento | Autoridade | Observação |
|---|---|---|
| Dano, cura, ordem de turno | **Servidor** | O resultado da batalha é calculado e aceito pelo servidor. |
| Resultado da missão / vitória | **Servidor** | Só persiste se o servidor confirmar a conclusão. |
| "God Mode" / invulnerabilidade | **Local** | Alterar a barra de vida no cliente não muda o dano real; volta ao sincronizar. |
| Animação de dano/vitória | Cliente | A UI reproduz o que o servidor enviou. |

Consequência: One Hit Kill e Instant Win no servidor oficial **não persistem** só com mudança no cliente. God Mode afeta apenas a execução local.

## Saldo e moedas (ryos, lingotes, cupons, Lua, Sol)

| Elemento | Autoridade | Evidência no repositório |
|---|---|---|
| Saldo de cada moeda | **Servidor** | [Economia e progressão](ECONOMIA_E_PROGRESSAO.md) lista estruturas de preço/consumo no cliente, não o saldo gravável. |
| Preço, desconto, limite de compra | Servidor (o cliente recebe) | `ProtoActivityCommShopGoods.ingotPrice`, `discount`, `globalBuyCount`. |
| Exibição do saldo | Cliente (espelho) | O cliente mostra o valor que o servidor informou. |
| Lua / Sol | **Não confirmado** | `AddMoonWayCFG.cfg` e `AddSunWayCFG.cfg` aparecem como configuração; a semântica exata não está provada. |

Consequência: editar saldo no cliente **não grava**. Compra e recarga dependem do servidor.

## Nível e experiência

| Elemento | Autoridade | Evidência |
|---|---|---|
| Nível, XP, evolução | **Servidor** | `NinjaLevelUpgradeDialogCFG.cfg`, `showLevelUp`, `expBar` são UI/config; o estado é do servidor. |
| Barra de XP na tela | Cliente (espelho) | Reflete o valor enviado pelo servidor. |

Consequência: mudar nível no cliente (inclusive por ferramenta de memória) é **local e visual**; o nível real é do servidor.

## Recompensas, desafios e correio

| Elemento | Autoridade | Evidência |
|---|---|---|
| Conclusão de desafio / "All Challenges" | **Servidor** | O progresso é registrado na conta pelo servidor. |
| Consulta/recebimento de prêmio | Servidor valida | `ACTIVITY_*_REWARD_RECEIVE`, `CMD_ACTIVITY_*_AWARD`. |
| Caixa de correio | Servidor | `ProtoBaseMail.requestTime` (só referência de tipo nesta amostra). |

Consequência: marcar desafio como completo no cliente não muda a conta.

## Posição, teleporte e velocidade

| Elemento | Autoridade | Observação |
|---|---|---|
| Posição no mapa | **Misto** | O cliente move o personagem; o servidor pode validar posição/tempo. É o ponto mais sensível a verificação. |
| Teleporte e speed | **Risco alto no oficial** | Dependem de quanto o servidor valida deslocamento; costumam ser rastreados. |
| Treino local (este projeto) | **Local, isolado** | `play/windows/bno/training.py` usa `local-admin/world.py` e grava só em `%APPDATA%\BetterNarutoOnline\treino.sqlite3`. Nenhum comando vai ao servidor. |

## Tabela-resumo

| Recurso | No servidor oficial persiste? | Onde tratar de forma legítima |
|---|---|---|
| One Hit Kill / Instant Win | Não (servidor decide) | Servidor privado (Etapa 3) / treino local |
| God Mode | Não (só local) | Treino local |
| Saldo de moedas | Não | Servidor privado (Etapa 3) |
| Nível / XP | Não | Treino local / servidor privado |
| Desafios / recompensas | Não | Servidor privado (Etapa 3) |
| Teleporte / velocidade | Depende da validação; risco | Treino local / servidor privado |

## O que confirmar na próxima captura (pós-mapa)

O [relatório de captura PC](../research/pc-capture/README.md) é só da tela de login. Ainda faltam:

1. Sessão após escolher servidor e entrar no mapa.
2. Inventário de UI de personagem, mochila, lojas, eventos, correio e recompensas.
3. Correlação entre botões/handlers e classes SWF/ABC.
4. Confirmação de quais resultados o servidor devolve (combate, saldo, nível, prêmio).

Marcar cada achado como **observado**, **inferido** ou **desconhecido**. Não converter metadado estático em funcionalidade confirmada.
