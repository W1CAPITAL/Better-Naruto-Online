-- Single current PvE match per account. No chat, login tokens or combat log.
CREATE TABLE IF NOT EXISTS luna_battles (
  profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
  ticket TEXT NOT NULL,
  expires INTEGER NOT NULL,
  encounter TEXT NOT NULL,
  won INTEGER NOT NULL DEFAULT 0 CHECK(won IN (0,1))
);
