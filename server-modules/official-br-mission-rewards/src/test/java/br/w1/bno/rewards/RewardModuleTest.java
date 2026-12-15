package br.w1.bno.rewards;

import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.HashSet;
import java.nio.file.Files;
import java.nio.file.Path;

public final class RewardModuleTest {
    private static final Instant START = Instant.parse("2026-12-25T03:00:00Z");
    private static final Instant END = Instant.parse("2026-12-26T02:59:59Z");
    private static final Instant DURING = Instant.parse("2026-12-25T12:00:00Z");

    private static final class FakeRepository implements RewardRepository {
        final List<GrantBatch> committed = new ArrayList<>();
        final Set<String> keys = new HashSet<>();
        boolean reject;
        @Override public GrantOutcome grantAtomically(List<GrantBatch> batches) {
            if (reject) return GrantOutcome.rejected("catalog key not mapped");
            List<GrantBatch> fresh = batches.stream().filter(batch -> !keys.contains(batch.idempotencyKey())).toList();
            if (fresh.isEmpty()) return GrantOutcome.duplicate();
            for (GrantBatch batch : fresh) keys.add(batch.idempotencyKey());
            committed.addAll(fresh);
            return GrantOutcome.committed(fresh.size());
        }
    }

    private static RewardPolicy policy(boolean enabled, boolean dryRun, DeliveryMode mode) {
        return RewardPolicy.builder()
            .eventId("BNO-NATAL-2026")
            .window(START, END)
            .enabled(enabled)
            .dryRun(dryRun)
            .deliveryMode(mode)
            .eligibleTypes(Set.of(MissionType.MAIN, MissionType.SIDE, MissionType.ELITE,
                MissionType.DAILY, MissionType.ACTIVITY, MissionType.OTHER))
            .oncePerMissionPerEvent(true)
            .couponsPerPhase(100_000)
            .couponsPerChest(1_000)
            .addBaseItem(11400005, 1)
            .addBaseItem(10190318, 1)
            .addBaseItem(10190196, 1)
            .addBaseItem(13500002, 1)
            .addLevelPillTier(1, 59, 18190001)
            .addLevelPillTier(60, 79, 18190002)
            .addLevelPillTier(80, 99, 18190003)
            .addOptional(RewardLine.currency("SOL", 1))
            .addOptional(RewardLine.currency("LUA", 1))
            .addOptional(RewardLine.catalogItem("SEAL_ITEM", 1))
            .addOptional(RewardLine.entitlement("FREE_RECRUIT_SPIN", 1))
            .addOptional(RewardLine.catalogItem("ARTIFACT_MATERIAL", 1))
            .addOptional(RewardLine.catalogItem("EIGHT_GATES_MATERIAL", 1))
            .addOptional(RewardLine.catalogItem("NINJA_HELP_POTION", 1))
            .addOptional(RewardLine.catalogItem("NINJA_FRAGMENT", 1))
            .build();
    }

    private static MissionCompletion event(MissionType type, int level) {
        return new MissionCompletion("BNO-NATAL-2026", "account-1", "character-1",
            "mission-" + type.name().toLowerCase(), type, "phase-1", "chest-1",
            DURING, level, true, true, true, true, "completion-1");
    }

    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static RewardLine find(List<RewardLine> rewards, String key) {
        return rewards.stream().filter(r -> r.key().equals(key)).findFirst()
            .orElseThrow(() -> new AssertionError("missing reward " + key));
    }

    private static void allMissionTypesReceiveTheBasePack() {
        for (MissionType type : MissionType.values()) {
            FakeRepository repo = new FakeRepository();
            RewardModule module = new RewardModule(policy(true, false, DeliveryMode.MAIL), repo);
            RewardModule.ModuleResult result = module.onMissionCompleted(event(type, 35));
            check(result.status() == RewardModule.Status.GRANTED, "type not granted: " + type);
            check(repo.committed.size() == 3, "expected mission, phase and chest batches for " + type);
            GrantBatch base = repo.committed.get(0);
            check(base.rewards().stream().anyMatch(r -> Long.valueOf(11400005).equals(r.itemId())),
                "character EXP item missing for " + type);
            check(base.rewards().stream().anyMatch(r -> Long.valueOf(18190001).equals(r.itemId())),
                "level 10-59 pill missing for " + type);
            check(base.deliveryMode() == DeliveryMode.MAIL, "mail mode not propagated");
        }
    }

    private static void phaseAndChestCouponsAreSeparateAndIdempotent() {
        FakeRepository repo = new FakeRepository();
        RewardModule module = new RewardModule(policy(true, false, DeliveryMode.INVENTORY), repo);
        module.onMissionCompleted(event(MissionType.MAIN, 60));
        GrantBatch phase = repo.committed.get(1);
        GrantBatch chest = repo.committed.get(2);
        check(find(phase.rewards(), "COUPONS").quantity() == 100_000, "phase coupon amount incorrect");
        check(find(chest.rewards(), "COUPONS").quantity() == 1_000, "chest coupon amount incorrect");
        check(phase.idempotencyKey().contains("phase-1"), "phase key must include phase");
        check(chest.idempotencyKey().contains("chest-1"), "chest key must include chest");
    }

    private static void levelPillChangesAtLevelSixtyAndEighty() {
        FakeRepository lowRepo = new FakeRepository();
        new RewardModule(policy(true, false, DeliveryMode.MAIL), lowRepo)
            .onMissionCompleted(event(MissionType.MAIN, 59));
        check(lowRepo.committed.get(0).rewards().stream().anyMatch(r -> Long.valueOf(18190001).equals(r.itemId())),
            "basic pill expected below level 60");

        FakeRepository midRepo = new FakeRepository();
        new RewardModule(policy(true, false, DeliveryMode.MAIL), midRepo)
            .onMissionCompleted(event(MissionType.MAIN, 60));
        check(midRepo.committed.get(0).rewards().stream().anyMatch(r -> Long.valueOf(18190002).equals(r.itemId())),
            "medium pill expected from level 60");

        FakeRepository highRepo = new FakeRepository();
        new RewardModule(policy(true, false, DeliveryMode.MAIL), highRepo)
            .onMissionCompleted(event(MissionType.MAIN, 80));
        check(highRepo.committed.get(0).rewards().stream().anyMatch(r -> Long.valueOf(18190003).equals(r.itemId())),
            "advanced pill expected from level 80");
    }

    private static void unvalidatedOrFailedMissionsAreRejected() {
        FakeRepository repo = new FakeRepository();
        RewardModule module = new RewardModule(policy(true, false, DeliveryMode.MAIL), repo);
        MissionCompletion untrusted = new MissionCompletion("BNO-NATAL-2026", "account-1", "character-1",
            "mission-1", MissionType.MAIN, "phase-1", "chest-1", DURING, 20,
            false, true, true, true, "completion-1");
        check(module.onMissionCompleted(untrusted).status() == RewardModule.Status.SKIPPED,
            "unvalidated completion must be skipped");
        MissionCompletion failed = new MissionCompletion("BNO-NATAL-2026", "account-1", "character-1",
            "mission-1", MissionType.MAIN, "phase-1", "chest-1", DURING, 20,
            true, false, true, true, "completion-1");
        check(module.onMissionCompleted(failed).status() == RewardModule.Status.SKIPPED,
            "failed mission must be skipped");
        check(repo.committed.isEmpty(), "untrusted/failed mission must not grant");
    }

    private static void eventWindowAndDryRunAreEnforced() {
        FakeRepository repo = new FakeRepository();
        RewardModule disabled = new RewardModule(policy(false, false, DeliveryMode.MAIL), repo);
        check(disabled.onMissionCompleted(event(MissionType.MAIN, 20)).status() == RewardModule.Status.SKIPPED,
            "disabled event must be skipped");

        RewardPolicy dry = policy(true, true, DeliveryMode.MAIL);
        RewardModule dryModule = new RewardModule(dry, repo);
        check(dryModule.onMissionCompleted(event(MissionType.MAIN, 20)).status() == RewardModule.Status.DRY_RUN,
            "dry run should preview only");
        check(repo.committed.isEmpty(), "dry run must not persist");

        MissionCompletion outside = new MissionCompletion("BNO-NATAL-2026", "account-1", "character-1",
            "mission-1", MissionType.MAIN, "phase-1", "chest-1", Instant.parse("2026-12-24T12:00:00Z"),
            20, true, true, true, true, "completion-1");
        check(new RewardModule(policy(true, false, DeliveryMode.MAIL), repo)
            .onMissionCompleted(outside).status() == RewardModule.Status.SKIPPED,
            "outside event window must be skipped");
    }

    private static void checkedInPolicyLoadsSafeDefaultsAndRequestedAmounts() throws Exception {
        Path path = Path.of("server-modules/official-br-mission-rewards/config/reward-policy.properties");
        try (var input = Files.newInputStream(path)) {
            RewardPolicy loaded = RewardPolicy.load(input);
            check(!loaded.enabled(), "event must be disabled by default");
            check(loaded.dryRun(), "dry run must be enabled by default");
            check(loaded.couponsPerPhase() == 100_000, "phase coupons must match request");
            check(loaded.couponsPerChest() == 1_000, "chest coupons must match request");
            check(loaded.eligibleTypes().containsAll(Set.of(MissionType.MAIN, MissionType.SIDE, MissionType.ELITE, MissionType.DAILY, MissionType.ACTIVITY)), "all mission types must be included");
            check(loaded.baseRewardsFor(60).stream().anyMatch(r -> Long.valueOf(18190002).equals(r.itemId())), "level 60 pill tier must be selected");
        }
    }

    private static void repeatedCompletionDoesNotDuplicateGrants() {
        FakeRepository repo = new FakeRepository();
        RewardModule module = new RewardModule(policy(true, false, DeliveryMode.MAIL), repo);
        MissionCompletion completion = event(MissionType.MAIN, 20);
        check(module.onMissionCompleted(completion).status() == RewardModule.Status.GRANTED, "first completion should grant");
        check(module.onMissionCompleted(completion).status() == RewardModule.Status.DUPLICATE, "repeat should be idempotent");
        check(repo.committed.size() == 3, "repeat must not add new grant batches");
    }

    private static void missingOfficialCatalogMappingFailsClosed() {
        FakeRepository repo = new FakeRepository();
        repo.reject = true;
        RewardModule module = new RewardModule(policy(true, false, DeliveryMode.MAIL), repo);
        check(module.onMissionCompleted(event(MissionType.MAIN, 20)).status() == RewardModule.Status.REJECTED,
            "unknown item mapping must fail closed");
    }

    public static void main(String[] args) throws Exception {
        allMissionTypesReceiveTheBasePack();
        phaseAndChestCouponsAreSeparateAndIdempotent();
        levelPillChangesAtLevelSixtyAndEighty();
        unvalidatedOrFailedMissionsAreRejected();
        eventWindowAndDryRunAreEnforced();
        missingOfficialCatalogMappingFailsClosed();
        repeatedCompletionDoesNotDuplicateGrants();
        checkedInPolicyLoadsSafeDefaultsAndRequestedAmounts();
        System.out.println("PASS: 8 reward module test groups");
    }
}
