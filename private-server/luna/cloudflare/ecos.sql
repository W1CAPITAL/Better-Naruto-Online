CREATE TABLE IF NOT EXISTS ecos_heroes (
  profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
  path TEXT NOT NULL CHECK(path IN ('warden','scout','mystic')),
  quest INTEGER NOT NULL DEFAULT 0 CHECK(quest BETWEEN 0 AND 4),
  marks INTEGER NOT NULL DEFAULT 0,
  checkpoint INTEGER NOT NULL DEFAULT 0 CHECK(checkpoint IN (0,1)),
  updated INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE TABLE IF NOT EXISTS ecos_sessions (
  token TEXT PRIMARY KEY,
  profile_id INTEGER NOT NULL UNIQUE REFERENCES profiles(id) ON DELETE CASCADE,
  expires INTEGER NOT NULL
);
