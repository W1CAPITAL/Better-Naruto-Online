package br.w1.bno.rewards;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;

public final class RewardModule {
    public enum Status { GRANTED, DRY_RUN, SKIPPED, DUPLICATE, REJECTED }

    public record ModuleResult(Status status, List<GrantBatch> batches, String message) {
        public ModuleResult { batches = List.copyOf(batches); }
    }

    private final RewardPolicy policy;
    private final RewardRepository repository;

    public RewardModule(RewardPolicy policy, RewardRepository repository) {
        this.policy = Objects.requireNonNull(policy);
        this.repository = Objects.requireNonNull(repository);
    }

    /**
     * Invoke only from the official server's post-validation mission-completion hook.
     * Client-reported success, UI state, or local cache data is never sufficient.
     */
    public ModuleResult onMissionCompleted(MissionCompletion event) {
        if (!policy.enabled()) return skipped("Event disabled");
        if (event == null || !event.serverValidated() || !event.success()) {
            return skipped("Completion is not an authoritative successful result");
        }
        if (!policy.eventId().equals(event.eventId())) return skipped("Event id mismatch");
        if (event.completedAt() == null || event.completedAt().isBefore(policy.start()) ||
            event.completedAt().isAfter(policy.end())) return skipped("Outside event window");
        if (event.missionType() == null || !policy.eligibleTypes().contains(event.missionType())) {
            return skipped("Mission type not enabled");
        }
        if (blank(event.accountId()) || blank(event.characterId()) || blank(event.missionId()) ||
            event.characterLevel() < 1) return skipped("Missing authoritative player or mission identity");

        List<GrantBatch> batches = new ArrayList<>();
        List<RewardLine> missionRewards = policy.baseRewardsFor(event.characterLevel());
        if (!missionRewards.isEmpty()) {
            String suffix = policy.oncePerMissionPerEvent()
                ? event.missionId()
                : (blank(event.completionId()) ? event.missionId() : event.completionId());
            batches.add(new GrantBatch(
                policy.eventId() + ":mission:" + event.accountId() + ":" + suffix,
                event.accountId(), event.characterId(), event.missionId(),
                policy.deliveryMode(), missionRewards, "BNO special event mission reward"
            ));
        }

        if (event.firstPhaseClear() && !blank(event.phaseId()) && policy.couponsPerPhase() > 0) {
            batches.add(new GrantBatch(
                policy.eventId() + ":phase:" + event.accountId() + ":" + event.phaseId(),
                event.accountId(), event.characterId(), event.missionId(),
                policy.deliveryMode(),
                List.of(RewardLine.currency("COUPONS", policy.couponsPerPhase())),
                "BNO special event first phase clear"
            ));
        }

        if (event.chestClaimed() && !blank(event.chestId()) && policy.couponsPerChest() > 0) {
            batches.add(new GrantBatch(
                policy.eventId() + ":chest:" + event.accountId() + ":" + event.chestId(),
                event.accountId(), event.characterId(), event.missionId(),
                policy.deliveryMode(),
                List.of(RewardLine.currency("COUPONS", policy.couponsPerChest())),
                "BNO special event mission chest"
            ));
        }

        if (batches.isEmpty()) return skipped("No eligible reward batch");
        if (policy.dryRun()) return new ModuleResult(Status.DRY_RUN, batches, "Preview only; nothing persisted");

        GrantOutcome outcome = repository.grantAtomically(List.copyOf(batches));
        if (outcome == null) return new ModuleResult(Status.REJECTED, batches, "Repository returned no outcome");
        return switch (outcome.status()) {
            case COMMITTED -> new ModuleResult(Status.GRANTED, batches, outcome.message());
            case DUPLICATE -> new ModuleResult(Status.DUPLICATE, batches, outcome.message());
            case REJECTED -> new ModuleResult(Status.REJECTED, batches, outcome.message());
        };
    }

    private static ModuleResult skipped(String reason) {
        return new ModuleResult(Status.SKIPPED, List.of(), reason);
    }

    private static boolean blank(String value) {
        return value == null || value.isBlank();
    }
}
