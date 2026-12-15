package br.w1.bno.rewards;

public record GrantOutcome(Status status, int committedBatches, String message) {
    public enum Status { COMMITTED, DUPLICATE, REJECTED }

    public static GrantOutcome committed(int count) {
        return new GrantOutcome(Status.COMMITTED, count, "Committed atomically");
    }
    public static GrantOutcome duplicate() {
        return new GrantOutcome(Status.DUPLICATE, 0, "All idempotency keys already exist");
    }
    public static GrantOutcome rejected(String message) {
        return new GrantOutcome(Status.REJECTED, 0, message);
    }
}
