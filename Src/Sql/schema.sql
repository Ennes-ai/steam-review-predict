-- developers tablosu
-- DROP TABLE IF EXISTS game_tags, game_genres, review_stats, tags, genres, games, publishers, developers CASCADE;
DROP TABLE IF EXISTS game_genres;
DROP TABLE IF EXISTS genres;


CREATE TABLE IF NOT EXISTS developers (
    developer_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    developer_name VARCHAR(255) UNIQUE NOT NULL
);

--* publishers tablosu
CREATE TABLE IF NOT EXISTS publishers (
    publisher_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    publisher_name VARCHAR(255) UNIQUE NOT NULL
);
--* games tablosu
CREATE TABLE IF NOT EXISTS games (
    appid INTEGER PRIMARY KEY ,
    name VARCHAR(255) NOT NULL,
    release_date DATE,
    is_free BOOL,
    initial_price INTEGER,  -- cent cinsinden (1999 = $19.99)
    required_age INTEGER,
    developer_id INTEGER REFERENCES developers(developer_id),
    publisher_id INTEGER REFERENCES publishers(publisher_id)

);
--* review_stats tablosu
CREATE TABLE IF NOT EXISTS review_stats (
    appid INTEGER REFERENCES games(appid) ON DELETE CASCADE,
    positive INTEGER,
    negative INTEGER,
    owners_low INTEGER,
    owners_high INTEGER,
    snapshot_date DATE,
    PRIMARY KEY (appid, snapshot_date)
);

CREATE TABLE IF NOT EXISTS genres(
    genre_id INTEGER PRIMARY KEY,
    genre_name VARCHAR(255) UNIQUEg
);

CREATE TABLE IF NOT EXISTS game_genres (
    appid INTEGER REFERENCES games(appid) ON DELETE CASCADE,
    genre_id INTEGER REFERENCES genres(genre_id) ON DELETE CASCADE,
    PRIMARY KEY (appid, genre_id)
);
CREATE TABLE IF NOT EXISTS tags (
    tag_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tag_name VARCHAR(255) UNIQUE
);

CREATE TABLE IF NOT EXISTS game_tags (
    appid INTEGER REFERENCES games(appid) ON DELETE CASCADE,
    tag_id INTEGER REFERENCES tags(tag_id) ON DELETE CASCADE,
    votes INTEGER,
    PRIMARY KEY (appid, tag_id)
);

