ALTER TABLE ecos_heroes ADD COLUMN discipline TEXT
  CHECK(discipline IN ('warden','scout','mystic','ember','storm'));
ALTER TABLE ecos_heroes ADD COLUMN completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1));
ALTER TABLE ecos_heroes ADD COLUMN survey INTEGER NOT NULL DEFAULT 0 CHECK(survey BETWEEN 0 AND 7);
