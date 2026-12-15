package br.w1.bno.rewards;

public record RewardLine(Kind kind, String key, Long itemId, long quantity) {
    public enum Kind { ITEM, CURRENCY, ENTITLEMENT }

    public RewardLine {
        if (kind == null || key == null || key.isBlank() || quantity <= 0) {
            throw new IllegalArgumentException("Invalid reward line");
        }
        if (itemId != null && itemId <= 0) {
            throw new IllegalArgumentException("Invalid item id");
        }
    }

    public static RewardLine item(long itemId, long quantity) {
        return new RewardLine(Kind.ITEM, "ITEM_" + itemId, itemId, quantity);
    }

    public static RewardLine currency(String currencyKey, long quantity) {
        return new RewardLine(Kind.CURRENCY, currencyKey, null, quantity);
    }

    public static RewardLine catalogItem(String catalogKey, long quantity) {
        return new RewardLine(Kind.ITEM, catalogKey, null, quantity);
    }

    public static RewardLine entitlement(String entitlementKey, long quantity) {
        return new RewardLine(Kind.ENTITLEMENT, entitlementKey, null, quantity);
    }
}
