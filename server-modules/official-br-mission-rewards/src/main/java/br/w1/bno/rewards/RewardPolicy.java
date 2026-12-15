package br.w1.bno.rewards;

import java.io.IOException;
import java.io.InputStream;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Properties;
import java.util.Set;

public final class RewardPolicy {
    public record LevelPillTier(int minLevel, int maxLevel, long itemId) {
        public LevelPillTier {
            if (minLevel < 1 || maxLevel < minLevel || itemId <= 0) {
                throw new IllegalArgumentException("Invalid level pill tier");
            }
        }
        boolean contains(int level) { return level >= minLevel && level <= maxLevel; }
    }

    private final String eventId;
    private final Instant start;
    private final Instant end;
    private final boolean enabled;
    private final boolean dryRun;
    private final DeliveryMode deliveryMode;
    private final Set<MissionType> eligibleTypes;
    private final boolean oncePerMissionPerEvent;
    private final long couponsPerPhase;
    private final long couponsPerChest;
    private final List<RewardLine> baseItems;
    private final List<LevelPillTier> levelPills;
    private final List<RewardLine> optionalRewards;

    private RewardPolicy(Builder b) {
        if (b.eventId == null || b.eventId.isBlank() || b.start == null || b.end == null ||
            !b.end.isAfter(b.start) || b.deliveryMode == null || b.eligibleTypes.isEmpty() ||
            b.couponsPerPhase < 0 || b.couponsPerChest < 0) {
            throw new IllegalArgumentException("Invalid reward policy");
        }
        eventId = b.eventId;
        start = b.start;
        end = b.end;
        enabled = b.enabled;
        dryRun = b.dryRun;
        deliveryMode = b.deliveryMode;
        eligibleTypes = Set.copyOf(b.eligibleTypes);
        oncePerMissionPerEvent = b.oncePerMissionPerEvent;
        couponsPerPhase = b.couponsPerPhase;
        couponsPerChest = b.couponsPerChest;
        baseItems = List.copyOf(b.baseItems);
        levelPills = List.copyOf(b.levelPills);
        optionalRewards = List.copyOf(b.optionalRewards);
    }

    public static Builder builder() { return new Builder(); }

    public static RewardPolicy load(InputStream input) throws IOException {
        Properties p = new Properties();
        p.load(input);
        Builder b = builder()
            .eventId(p.getProperty("event.id", "BNO-NATAL-2026"))
            .window(OffsetDateTime.parse(p.getProperty("event.start")).toInstant(),
                    OffsetDateTime.parse(p.getProperty("event.end")).toInstant())
            .enabled(Boolean.parseBoolean(p.getProperty("event.enabled", "false")))
            .dryRun(Boolean.parseBoolean(p.getProperty("event.dryRun", "true")))
            .deliveryMode(DeliveryMode.valueOf(p.getProperty("delivery.mode", "MAIL").trim().toUpperCase()))
            .oncePerMissionPerEvent(Boolean.parseBoolean(p.getProperty("mission.oncePerEvent", "true")))
            .couponsPerPhase(Long.parseLong(p.getProperty("rewards.couponsPerPhase", "100000")))
            .couponsPerChest(Long.parseLong(p.getProperty("rewards.couponsPerChest", "1000")));

        String types = p.getProperty("missions.types", "ALL").trim();
        if (!types.equalsIgnoreCase("ALL")) {
            EnumSet<MissionType> selected = EnumSet.noneOf(MissionType.class);
            for (String value : types.split(",")) selected.add(MissionType.valueOf(value.trim().toUpperCase()));
            b.eligibleTypes(selected);
        } else {
            b.eligibleTypes(EnumSet.allOf(MissionType.class));
        }

        String base = p.getProperty("rewards.baseItems", "11400005:1,10190318:1,10190196:1,13500002:1");
        for (String entry : base.split(",")) {
            String[] pair = entry.trim().split(":");
            if (pair.length != 2) throw new IllegalArgumentException("Invalid rewards.baseItems entry: " + entry);
            b.addBaseItem(Long.parseLong(pair[0]), Long.parseLong(pair[1]));
        }

        String tiers = p.getProperty("rewards.levelPills", "1-59:18190001,60-79:18190002,80-99:18190003");
        for (String entry : tiers.split(",")) {
            String[] parts = entry.trim().split(":");
            String[] range = parts[0].split("-");
            if (parts.length != 2 || range.length != 2) throw new IllegalArgumentException("Invalid level pill tier: " + entry);
            b.addLevelPillTier(Integer.parseInt(range[0]), Integer.parseInt(range[1]), Long.parseLong(parts[1]));
        }

        String optional = p.getProperty("rewards.optional", "");
        if (!optional.isBlank()) {
            for (String entry : optional.split(",")) {
                String[] parts = entry.trim().split(":");
                if (parts.length != 3) throw new IllegalArgumentException("Invalid optional reward: " + entry);
                RewardLine.Kind kind = RewardLine.Kind.valueOf(parts[0].trim().toUpperCase());
                String key = parts[1].trim();
                long quantity = Long.parseLong(parts[2]);
                RewardLine line = switch (kind) {
                    case CURRENCY -> RewardLine.currency(key, quantity);
                    case ITEM -> RewardLine.catalogItem(key, quantity);
                    case ENTITLEMENT -> RewardLine.entitlement(key, quantity);
                };
                b.addOptional(line);
            }
        }
        return b.build();
    }

    public List<RewardLine> baseRewardsFor(int level) {
        List<RewardLine> lines = new ArrayList<>(baseItems);
        for (LevelPillTier tier : levelPills) {
            if (tier.contains(level)) {
                lines.add(RewardLine.item(tier.itemId(), 1));
                break;
            }
        }
        lines.addAll(optionalRewards);
        return List.copyOf(lines);
    }

    public String eventId() { return eventId; }
    public Instant start() { return start; }
    public Instant end() { return end; }
    public boolean enabled() { return enabled; }
    public boolean dryRun() { return dryRun; }
    public DeliveryMode deliveryMode() { return deliveryMode; }
    public Set<MissionType> eligibleTypes() { return eligibleTypes; }
    public boolean oncePerMissionPerEvent() { return oncePerMissionPerEvent; }
    public long couponsPerPhase() { return couponsPerPhase; }
    public long couponsPerChest() { return couponsPerChest; }

    public static final class Builder {
        private String eventId = "BNO-NATAL-2026";
        private Instant start;
        private Instant end;
        private boolean enabled;
        private boolean dryRun = true;
        private DeliveryMode deliveryMode = DeliveryMode.MAIL;
        private Set<MissionType> eligibleTypes = EnumSet.allOf(MissionType.class);
        private boolean oncePerMissionPerEvent = true;
        private long couponsPerPhase = 100_000;
        private long couponsPerChest = 1_000;
        private final List<RewardLine> baseItems = new ArrayList<>();
        private final List<LevelPillTier> levelPills = new ArrayList<>();
        private final List<RewardLine> optionalRewards = new ArrayList<>();

        public Builder eventId(String value) { eventId = value; return this; }
        public Builder window(Instant from, Instant to) { start = from; end = to; return this; }
        public Builder enabled(boolean value) { enabled = value; return this; }
        public Builder dryRun(boolean value) { dryRun = value; return this; }
        public Builder deliveryMode(DeliveryMode value) { deliveryMode = value; return this; }
        public Builder eligibleTypes(Set<MissionType> value) { eligibleTypes = Set.copyOf(value); return this; }
        public Builder oncePerMissionPerEvent(boolean value) { oncePerMissionPerEvent = value; return this; }
        public Builder couponsPerPhase(long value) { couponsPerPhase = value; return this; }
        public Builder couponsPerChest(long value) { couponsPerChest = value; return this; }
        public Builder addBaseItem(long itemId, long quantity) { baseItems.add(RewardLine.item(itemId, quantity)); return this; }
        public Builder addLevelPillTier(int min, int max, long itemId) { levelPills.add(new LevelPillTier(min, max, itemId)); return this; }
        public Builder addOptional(RewardLine line) { optionalRewards.add(line); return this; }
        public RewardPolicy build() { return new RewardPolicy(this); }
    }
}
