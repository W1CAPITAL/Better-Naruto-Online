package br.w1.bno.rewards;

import java.time.Instant;

public record MissionCompletion(
    String eventId,
    String accountId,
    String characterId,
    String missionId,
    MissionType missionType,
    String phaseId,
    String chestId,
    Instant completedAt,
    int characterLevel,
    boolean serverValidated,
    boolean success,
    boolean firstPhaseClear,
    boolean chestClaimed,
    String completionId
) {}
