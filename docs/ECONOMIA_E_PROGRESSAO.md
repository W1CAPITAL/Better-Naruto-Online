# Economia, lojas e progressao — evidencias estaticas

## Escopo e confiabilidade

Este documento resume identificadores encontrados na analise estatica de 170 SWF e 75 XML da captura mobile / Storm. Os nomes abaixo demonstram que o cliente contem tipos, comandos, classes ou configuracoes com essas referencias. **Nao provam** que uma operacao esteja habilitada no servidor, que os campos sejam gravaveis, que um saldo possa ser alterado ou que uma recompensa possa ser obtida sem as condicoes normais.

A captura tinha 667 recursos; o catalogo lista 57.806. A ausencia de um identificador nesta amostra nao prova que o sistema nao exista.

## Cupons

Referencias encontradas:
- `AWARD_COUPON`;
- `PROTO_BUY_STRENGTH_TYPE_COUPON`;
- `ProtoArenaRsp.getCouponCount` e `maxCouponCount`;
- `dailyMoneyCoupon` e `numOfDailyCoupon`.

Interpretacao: existem referencias a cupons em tipos de compra/forca, contadores e dados diarios. A analise nao identifica o armazenamento autoritativo do saldo nem permite concluir que o cliente possa altera-lo.

## Lingotes / gold ingots

Referencias encontradas:
- `PROTO_BUY_STRENGTH_TYPE_GOLD_INGOT`;
- `InnerUseGoldIngotRequest.goldIngotNum`;
- `ProtoActivityCommShopGoods.ingotPrice`, `originalIngotPrice` e `withCoupon`;
- `dailyTotalGoldingot`;
- `RequestIngotsConsumeLotteryInfoCommand`;
- `RequestIngotsConsumeLotteryTryLuckCommand`.

Interpretacao: o cliente possui estruturas para precos em lingotes, uso interno, descontos/cupons e atividade de consumo de lingotes. Os nomes nao comprovam que um pedido isolado seja aceito pelo servidor nem revelam o saldo real da conta.

## Lojas e compras

Referencias encontradas:
- `BuyShopItemCommand` e `OneMoneyBuyShopItem`;
- `BuyShop711ItemReq.count` e `goodsId`;
- `ProtoActivityCommShopReq.shopId`, `goodsId`, `goodsCount` e `discount`;
- `ProtoActivityCommShopGoods.availableCount`, `buyCount`, `globalAvailableCount`, `globalBuyCount`, `ingotPrice`, `originalIngotPrice` e `withCoupon`;
- `QuickBuyingPanel`, `QuickBuyingItemBox` e `PaymentConfirmBoxCommand`.

Interpretacao: ha estruturas de catalogo de loja, quantidade, limite global/individual, preco e confirmacao. Nao e evidencia de compra gratuita ou de autorizacao para alterar pedidos.

## Moedas da Lua e do Sol

O plugin/configuracao `VarietyShop` referencia:
- `config/varietyShop/AddMoonWayCFG.cfg`;
- `config/varietyShop/AddSunWayCFG.cfg`.

Interpretacao: os nomes indicam configuracoes de caminhos/adições Moon e Sun, mas a amostra nao basta para afirmar a semantica exata, se sao moedas, contadores, pontos ou outro mecanismo. E necessario espelhar e comparar os CFGs relacionados e observar as telas correspondentes no cliente PC.

## Recargas, consumo e recompensas

Referencias encontradas:
- `ACTIVITY_CHARGE_REWARD_QUERY` e `ACTIVITY_CHARGE_REWARD_RECEIVE`;
- `ACTIVITY_RECHARGE_GIFT_V3`;
- `ACTIVITY_CONSUME_GIFT_V3`;
- `ACTIVITY_CONSUME_REWARD_QUERY` e `ACTIVITY_CONSUME_REWARD_RECEIVE`;
- `ACTIVITY_PERDAYCONSUME_QUERY` e `ACTIVITY_PERDAYCONSUME_GET_AWARD`;
- comandos `CMD_ACTIVITY_RECHARGE_GIFT_QUERY`, `CMD_ACTIVITY_RECHARGE_GIFT_AWARD`, `CMD_ACTIVITY_CONSUME_GIFT_BUY_GIFT_QUERY` e `CMD_ACTIVITY_CONSUME_GIFT_BUY_GIFT_AWARD`.

Interpretacao: ha referencias a consultas e recebimento de premios vinculados a recarga/consumo. Nao demonstram que a recarga possa ser simulada no servidor nem que o cliente sozinho determine elegibilidade.

## Vestes / fashion

O plugin `Tabard` referencia:
- `TabardPlugin`;
- `config/tabard/FashionConfigCFG.cfg`;
- `config/tabard/TabardAssetsCFG.cfg`.

Interpretacao: a amostra confirma configuracoes e plugin de vestes. Nao confirma que todas as vestes estejam desbloqueadas ou que o servidor aceite alteracoes locais.

## Correio e Ryo

- `ProtoBaseMail.requestTime` aparece em strings de tipos/protocolos gerados. Isso nao basta para confirmar a implementacao completa da caixa de correio, suas operacoes ou os requisitos de recebimento.
- A analise desta amostra nao encontrou identificador inequivoco que permita documentar onde Ryo e armazenado ou como o saldo e representado. Ryo permanece **nao confirmado**.

## Progressao, nivel e experiencia

O indice inclui referencias como `NinjaLevelUpgradeDialogCFG.cfg`, `NinjaSkillCFG.cfg`, `showLevelUp`, `showLevelUpQueue`, `ui.ninjaSystem.levelUpgrade` e `expBar`. Elas indicam componentes de interface/configuracao de evolucao e habilidades, nao o estado autoritativo de nivel/XP mantido pelo servidor.

## Proximas verificacoes no cliente PC

1. Capturar o mapa apos login e registrar a UI de lojas, eventos, correio, vestes e progressao.
2. Importar/espelhar os CFGs de `varietyShop`, `tabard`, `bag`, `reward`, `ninja` e `operatingActivity`.
3. Correlacionar cada botao e handler com classes/metodos SWF/ABC e eventos passivos.
4. Marcar cada achado como observado, inferido ou ainda desconhecido.
5. Nao confundir metadados estaticos com saldo real, autorizacao de compra ou resultado confirmado pelo servidor.

A investigacao documentada aqui e somente de leitura e nao altera moedas, cupons, compras, recargas, recompensas ou estado da conta.
