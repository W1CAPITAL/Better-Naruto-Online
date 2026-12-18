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
CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sender INTEGER NOT NULL,
  channel INTEGER NOT NULL,
  scene INTEGER NOT NULL,
  body TEXT NOT NULL,
  sent INTEGER NOT NULL,
  FOREIGN KEY (sender) REFERENCES profiles(id)
);
CREATE INDEX IF NOT EXISTS message_age ON messages(sent);
CREATE INDEX IF NOT EXISTS message_author ON messages(sender,sent);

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
