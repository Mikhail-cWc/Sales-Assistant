CREATE TABLE IF NOT EXISTS events (
    id CHARACTER VARYING PRIMARY KEY,
    message_id CHARACTER VARYING NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    event_type CHARACTER VARYING NOT NULL, -- text_chunk, tool_start, tool_end, thinking, error, completion
    event_data JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_message ON events(message_id);
CREATE INDEX IF NOT EXISTS idx_events_created ON events(message_id, created_at);
