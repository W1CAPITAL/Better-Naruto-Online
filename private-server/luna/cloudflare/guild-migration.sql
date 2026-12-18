CREATE TABLE IF NOT EXISTS luna_guilds (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL UNIQUE COLLATE NOCASE,
 chief INTEGER NOT NULL UNIQUE REFERENCES profiles(id),
 level INTEGER NOT NULL DEFAULT 1,
 funds INTEGER NOT NULL DEFAULT 100,
 wheel INTEGER NOT NULL DEFAULT 1,
 school INTEGER NOT NULL DEFAULT 1,
 technology INTEGER NOT NULL DEFAULT 1,
 tasks INTEGER NOT NULL DEFAULT 1,
 notice TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS luna_members (
 player INTEGER PRIMARY KEY REFERENCES profiles(id),
 guild INTEGER NOT NULL REFERENCES luna_guilds(id),
 rank INTEGER NOT NULL DEFAULT 0,
 points INTEGER NOT NULL DEFAULT 0,
 earned INTEGER NOT NULL DEFAULT 0,
 day INTEGER NOT NULL DEFAULT -1,
 donated INTEGER NOT NULL DEFAULT 0,
 spins INTEGER NOT NULL DEFAULT 0,
 guards INTEGER NOT NULL DEFAULT 0,
 raids INTEGER NOT NULL DEFAULT 0,
 skills TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS luna_guild_members ON luna_members(guild);
CREATE TABLE IF NOT EXISTS luna_routes (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 player INTEGER NOT NULL REFERENCES profiles(id),
 guild INTEGER NOT NULL REFERENCES luna_guilds(id),
 due INTEGER NOT NULL,
 raider INTEGER REFERENCES profiles(id),
 claimed INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS luna_one_trip ON luna_routes(player) WHERE claimed=0;
CREATE INDEX IF NOT EXISTS luna_open_trips ON luna_routes(claimed,due);

CREATE TRIGGER IF NOT EXISTS luna_new_guild AFTER INSERT ON luna_guilds BEGIN
 INSERT INTO luna_members(player,guild,rank) VALUES(NEW.chief,NEW.id,4);
END;
CREATE TRIGGER IF NOT EXISTS luna_transfer AFTER UPDATE OF chief ON luna_guilds BEGIN
 UPDATE luna_members SET rank=CASE WHEN player=NEW.chief THEN 4 ELSE 0 END
 WHERE guild=NEW.id AND player IN (OLD.chief,NEW.chief);
END;
CREATE TRIGGER IF NOT EXISTS luna_income AFTER UPDATE OF earned ON luna_members
WHEN NEW.earned>OLD.earned BEGIN
 UPDATE luna_guilds SET funds=funds+NEW.earned-OLD.earned WHERE id=NEW.guild;
END;
CREATE TRIGGER IF NOT EXISTS luna_send AFTER INSERT ON luna_routes BEGIN
 UPDATE luna_members SET guards=guards+1 WHERE player=NEW.player;
END;
CREATE TRIGGER IF NOT EXISTS luna_delivery AFTER UPDATE OF claimed ON luna_routes
WHEN NEW.claimed=1 AND OLD.claimed=0 BEGIN
 UPDATE luna_members SET points=points+CASE WHEN NEW.raider IS NULL THEN 80 ELSE 50 END,
 earned=earned+CASE WHEN NEW.raider IS NULL THEN 80 ELSE 50 END WHERE player=NEW.player AND guild=NEW.guild;
END;
CREATE TRIGGER IF NOT EXISTS luna_raid AFTER UPDATE OF raider ON luna_routes
WHEN NEW.raider IS NOT NULL AND OLD.raider IS NULL BEGIN
 UPDATE luna_members SET raids=raids+1,points=points+30,earned=earned+30 WHERE player=NEW.raider;
END;
