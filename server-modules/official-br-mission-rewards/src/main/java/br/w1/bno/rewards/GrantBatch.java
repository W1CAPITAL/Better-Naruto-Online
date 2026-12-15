package br.w1.bno.rewards;

import java.util.List;

public record GrantBatch(
    String idempotencyKey,
    String accountId,
    String characterId,
    String missionId,
    DeliveryMode deliveryMode,
    List<RewardLine> rewards,
    String reason
) {
    public GrantBatch {
        rewards = List.copyOf(rewards);
        if (idempotencyKey == null || idempotencyKey.isBlank() ||
            accountId == null || accountId.isBlank() ||
            characterId == null || characterId.isBlank() ||
            deliveryMode == null || rewards.isEmpty()) {
            throw new IllegalArgumentException("Invalid grant batch");
        }
    }
}
