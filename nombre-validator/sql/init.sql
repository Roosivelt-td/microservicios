CREATE TABLE IF NOT EXISTS blocked_words (
    id BIGSERIAL PRIMARY KEY,
    word VARCHAR(100) NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_blocked_words_word
ON blocked_words(word);


INSERT INTO blocked_words (word) VALUES
    ('test'),
    ('testing'),
    ('asdf'),
    ('asdfg'),
    ('qwerty'),
    ('admin'),
    ('administrator'),
    ('hola'),
    ('mundo'),
    ('tables'),
    ('table'),
    ('prueba'),
    ('testing'),
    ('usuario'),
    ('user'),
    ('root'),
    ('null'),
    ('undefined'),
    ('anonymous'),
    ('anonimo')
ON CONFLICT (word) DO NOTHING;