CREATE TABLE IF NOT EXISTS presence (
  id INTEGER PRIMARY KEY,
  identity TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  category INTEGER NOT NULL CHECK(category BETWEEN 1 AND 5),
  level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 200),
  scene INTEGER NOT NULL CHECK(scene BETWEEN 1 AND 2147483647),
  x INTEGER NOT NULL CHECK(x BETWEEN 0 AND 65535),
  y INTEGER NOT NULL CHECK(y BETWEEN 0 AND 65535),
  seen INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS scene_players ON presence(scene,seen DESC);
CREATE INDEX IF NOT EXISTS last_seen ON presence(seen);
CREATE TABLE IF NOT EXISTS daily (
  id INTEGER PRIMARY KEY CHECK(id=1),
  day INTEGER NOT NULL,
  used INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS profiles (
  id INTEGER PRIMARY KEY,
  login TEXT NOT NULL UNIQUE,
  nickname TEXT NOT NULL UNIQUE COLLATE NOCASE,
  category INTEGER NOT NULL CHECK(category BETWEEN 1 AND 5),
  salt TEXT NOT NULL,
  verifier TEXT NOT NULL,
  session TEXT UNIQUE,
  expires INTEGER NOT NULL,
  save TEXT,
  rev INTEGER NOT NULL DEFAULT 0,
  updated INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS wallets (
  profile_id INTEGER PRIMARY KEY REFERENCES profiles(id),
  yuanbao INTEGER NOT NULL DEFAULT 0 CHECK(yuanbao>=0),
  dianquan INTEGER NOT NULL DEFAULT 0 CHECK(dianquan>=0)
);
CREATE TABLE IF NOT EXISTS wardrobe (
  profile_id INTEGER PRIMARY KEY REFERENCES profiles(id)
);
CREATE TABLE IF NOT EXISTS medals (
  profile_id INTEGER NOT NULL REFERENCES profiles(id),
  tier INTEGER NOT NULL CHECK(tier BETWEEN 1 AND 3),
  activations INTEGER NOT NULL CHECK(activations>0),
  expires INTEGER NOT NULL,
  PRIMARY KEY(profile_id,tier)
);
CREATE VIEW IF NOT EXISTS balances AS
SELECT p.id AS id,
 COALESCE(w.yuanbao,0)-1500*COALESCE(j.activations,0) AS yuanbao,
 COALESCE(w.dianquan,0)-500*MAX(0,COALESCE(g.activations,0)-1)-1500*MAX(0,COALESCE(c.activations,0)-1) AS dianquan,
 CASE WHEN d.profile_id IS NULL THEN 0 ELSE 1 END AS wardrobe,
 COALESCE(g.activations,0) AS g, COALESCE(c.activations,0) AS c, COALESCE(j.activations,0) AS j,
 COALESCE(g.expires,0) AS genin, COALESCE(c.expires,0) AS chunin, COALESCE(j.expires,0) AS jonin
FROM profiles p
LEFT JOIN wallets w ON w.profile_id=p.id
LEFT JOIN wardrobe d ON d.profile_id=p.id
LEFT JOIN medals g ON g.profile_id=p.id AND g.tier=1
LEFT JOIN medals c ON c.profile_id=p.id AND c.tier=2
LEFT JOIN medals j ON j.profile_id=p.id AND j.tier=3;
CREATE TABLE IF NOT EXISTS jonin_credit (
 profile_id INTEGER PRIMARY KEY REFERENCES profiles(id)
);
CREATE VIEW IF NOT EXISTS s1_balance AS
 SELECT b.id,b.yuanbao,b.dianquan+CASE WHEN b.j>0 AND k.profile_id IS NOT NULL THEN 3600 ELSE 0 END AS dianquan,
 b.wardrobe,b.g,b.c,b.j,b.genin,b.chunin,b.jonin
 FROM balances b LEFT JOIN jonin_credit k ON k.profile_id=b.id;
CREATE TABLE IF NOT EXISTS s1_ledger (
 profile_id INTEGER PRIMARY KEY REFERENCES profiles(id),
 seq INTEGER NOT NULL, gold_delta INTEGER NOT NULL, coupon_delta INTEGER NOT NULL,
 item INTEGER NOT NULL, qty INTEGER NOT NULL, day INTEGER NOT NULL, claimed INTEGER NOT NULL
);
CREATE VIEW IF NOT EXISTS luna_wallet AS
 SELECT b.id,b.yuanbao+coalesce(t.gold_delta,0) AS yuanbao,
 b.dianquan+coalesce(t.coupon_delta,0) AS dianquan,b.wardrobe,b.g,b.c,b.j,b.genin,b.chunin,b.jonin,
 coalesce(t.seq,0) AS seq,coalesce(t.item,0) AS item,coalesce(t.qty,0) AS qty,
 coalesce(t.day,0) AS day,coalesce(t.claimed,0) AS claimed
 FROM s1_balance b LEFT JOIN s1_ledger t ON t.profile_id=b.id;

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
