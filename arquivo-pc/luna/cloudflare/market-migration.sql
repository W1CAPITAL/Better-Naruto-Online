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
