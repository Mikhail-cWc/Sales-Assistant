CREATE TABLE dialogs (
    id CHARACTER VARYING PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE TABLE messages (
    id CHARACTER VARYING PRIMARY KEY,
    dialog_id CHARACTER VARYING NOT NULL REFERENCES dialogs(id) ON DELETE CASCADE,
    content CHARACTER VARYING NOT NULL,
    message_type CHARACTER VARYING, -- user, assistant
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE INDEX idx_dialogs_updated ON dialogs(updated_at DESC);
CREATE INDEX idx_messages_dialog ON messages(dialog_id);
CREATE INDEX idx_messages_created ON messages(dialog_id, created_at DESC);
