# BNO Official BR Mission Rewards — adapter kit 1.0.0

## Important deployment status

This ZIP is a **server-side integration kit**, not a drop-in plugin for the proprietary Naruto Online BR production server. The authorized BR backend source, database schema, mission-completion hook, inventory service and mail service were not supplied in the project files. The public `glennhenry/Naruto-Online-Server` repository is an incomplete EN emulator, not the official BR server; it is not used as a production adapter.

The core engine is implemented and tested. To make it actually grant items on S728, the official backend must implement `RewardRepository` against its own authoritative mission result and transactional inventory/mail services. Do not deploy this JAR into an unknown server or assume that client CFG edits will grant rewards.

## What the module does

- Applies the base reward package to every configured mission type: MAIN, SIDE, ELITE, DAILY, ACTIVITY and OTHER.
- Applies only after the server reports a successful, authoritative mission completion.
- Gives one package per character/mission/event (idempotency key).
- Gives 100,000 coupons on the first authoritative clear of each phase.
- Gives 1,000 coupons when the server confirms the mission chest was claimed.
- Delivers by MAIL by default; change to INVENTORY if the official server adapter supports direct inventory delivery.
- Selects level pills by character level: 18190001 (1–59), 18190002 (60–79), 18190003 (80–99).
- Includes previously identified base items 11400005, 10190318, 10190196 and 13500002.
- Includes symbolic reward keys for Sol, Lua, seals, free recruit spins, artifact materials, Eight Gates materials, Ninja Help potions and Ninja fragments. The official adapter must map these to the live BR item registry; unknown keys fail closed.
- Uses a one-day event window: 25 Dec 2026, 00:00:00–23:59:59, America/Sao_Paulo (UTC-3).

## Why it is not yet plug-and-play

The actual official BR server API/source/schema is absent. The package cannot safely guess:
- Which class receives a successful mission completion.
- How account and character IDs are represented.
- Which DB transaction writes inventory and mail.
- Which native enum/key stores coupons, Sol, Lua and free spins.
- The current live item IDs for seals, artifacts, Eight Gates, potions and ninja fragments.
- Whether 10800074 is the experience pill and what exact item replaces it at level 60.

A client-side `TaskTransferCFG` edit is not a server-side grant. The server must commit the reward after validating the result.

## Required official-server adapter

Implement `br.w1.bno.rewards.RewardRepository` in the official backend:

1. Receive batches only from the post-validation mission-completion handler, never from a client request.
2. Resolve every symbolic key against the official BR item/currency/entitlement registry for the live build.
3. Start one database transaction.
4. Insert each `idempotencyKey` into a unique grant ledger (unique constraint).
5. Add items/currencies to inventory or create mail with attachments, according to `deliveryMode`.
6. Commit the ledger and all deliveries atomically. If any item key is unknown or any delivery fails, roll back all batches.
7. Return COMMITTED, DUPLICATE or REJECTED. Do not log session tokens, cookies or passwords.

Register `RewardModule.onMissionCompleted(event)` only after the official server has verified mission success, first phase clear and chest claim. Populate `serverValidated=true` from server-side state, never from a client payload.

## Configuration

Edit `config/reward-policy.properties`:
- Set `event.enabled=true` only after staging validation.
- Keep `event.dryRun=true` for the first staging pass; set false only when the adapter is transaction-tested.
- `delivery.mode=MAIL` by default; use INVENTORY only if the server inventory transaction is integrated.
- `missions.types=ALL` applies the base pack to all configured mission categories.
- Phase and chest coupon amounts are exactly 100,000 and 1,000 respectively.

Edit `config/official-catalog-map.template.properties` using IDs/keys from the authoritative BR server catalog. Do not invent IDs. If an optional symbolic key is not resolvable, reject the batch rather than granting a different item.

## Build and tests

Requires JDK 21+; no external libraries.

```bash
bash scripts/test.sh
```

The test suite covers all mission categories, phase/chest amounts, level-pill tiers, authoritative success gating, event window, dry-run, unknown catalog rejection and duplicate completion idempotency.

## Deployment checklist

- [ ] Confirm exact official BR server build and backend runtime.
- [ ] Implement `RewardRepository` against official DB/mail/inventory transaction.
- [ ] Map every symbolic item/currency/entitlement key from the live catalog.
- [ ] Verify 10800074 and level-60 replacement; do not assume it.
- [ ] Test on staging/test account, with mail delivery first.
- [ ] Verify one main quest, one side quest, one elite phase, one daily activity, one chest and a repeated completion.
- [ ] Verify no reward for failed/unvalidated mission.
- [ ] Confirm ledger uniqueness and rollback on partial failure.
- [ ] Only then enable the event for 24 hours.

No official server connection, account mutation, or live reward grant was performed while building this kit.
