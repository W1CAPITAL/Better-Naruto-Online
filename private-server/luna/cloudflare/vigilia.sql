CREATE TABLE IF NOT EXISTS luna_vigilia (
  profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
  rev INTEGER NOT NULL DEFAULT 0,
  state TEXT NOT NULL CHECK(json_valid(state))
);

CREATE TRIGGER IF NOT EXISTS luna_vigilia_prize AFTER UPDATE OF state ON luna_vigilia
WHEN json_extract(NEW.state,'$.status')='finished'
BEGIN
  INSERT OR IGNORE INTO luna_hall(profile_id,prize,day,coupons)
    VALUES(NEW.profile_id,'vigilia',0,75);
END;
