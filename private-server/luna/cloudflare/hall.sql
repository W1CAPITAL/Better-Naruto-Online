CREATE TABLE IF NOT EXISTS luna_hall (
 profile_id INTEGER NOT NULL REFERENCES profiles(id),
 prize TEXT NOT NULL,
 day INTEGER NOT NULL,
 coupons INTEGER NOT NULL CHECK(coupons BETWEEN 1 AND 500),
 PRIMARY KEY(profile_id,prize,day)
);
CREATE UNIQUE INDEX IF NOT EXISTS luna_hall_launcher ON luna_hall(profile_id) WHERE prize='launcher';
CREATE INDEX IF NOT EXISTS luna_hall_history ON luna_hall(profile_id,day);
CREATE TRIGGER IF NOT EXISTS luna_hall_credit AFTER INSERT ON luna_hall BEGIN
 INSERT INTO wallets(profile_id,dianquan) VALUES(NEW.profile_id,NEW.coupons)
 ON CONFLICT(profile_id) DO UPDATE SET dianquan=wallets.dianquan+excluded.dianquan;
END;
