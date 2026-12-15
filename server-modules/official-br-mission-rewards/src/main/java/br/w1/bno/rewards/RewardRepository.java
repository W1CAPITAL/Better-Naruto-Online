package br.w1.bno.rewards;

import java.util.List;

/**
 * Implement this inside the authorized game server.
 * The implementation MUST resolve catalog keys, write the idempotency ledger,
 * and deliver all batches in one database transaction. Unknown keys must reject
 * the whole transaction. Do not trust client-supplied mission results.
 */
public interface RewardRepository {
    GrantOutcome grantAtomically(List<GrantBatch> batches);
}
