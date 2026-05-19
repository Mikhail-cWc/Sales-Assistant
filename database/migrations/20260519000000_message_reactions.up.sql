CREATE TABLE IF NOT EXISTS message_reactions (
    id           CHARACTER VARYING PRIMARY KEY,
    message_id   CHARACTER VARYING NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    user_id      CHARACTER VARYING NOT NULL,
    reaction     CHARACTER VARYING NOT NULL CHECK (reaction IN ('like', 'dislike')),
    created_at   TIMESTAMP WITH TIME ZONE NOT NULL,
    UNIQUE (message_id, user_id)
);

CREATE INDEX IF NOT EXISTS idx_message_reactions_message_id ON message_reactions(message_id);
CREATE INDEX IF NOT EXISTS idx_message_reactions_user_id ON message_reactions(user_id);
