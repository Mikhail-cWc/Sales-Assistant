package database

import (
	"context"
	"fmt"
	"time"

	"github.com/google/uuid"
)

const (
	ReactionLike    = "like"
	ReactionDislike = "dislike"
)

func (db *DB) UpsertMessageReaction(ctx context.Context, messageID, userID, reaction string) error {
	query := `
		INSERT INTO message_reactions (id, message_id, user_id, reaction, created_at)
		VALUES ($1, $2, $3, $4, $5)
		ON CONFLICT (message_id, user_id)
		DO UPDATE SET reaction = EXCLUDED.reaction, created_at = EXCLUDED.created_at
	`
	_, err := db.ExecContext(ctx, query, uuid.NewString(), messageID, userID, reaction, time.Now().UTC())
	if err != nil {
		return fmt.Errorf("upsert message reaction: %w", err)
	}
	return nil
}

func (db *DB) DeleteMessageReaction(ctx context.Context, messageID, userID string) error {
	query := `DELETE FROM message_reactions WHERE message_id = $1 AND user_id = $2`
	_, err := db.ExecContext(ctx, query, messageID, userID)
	if err != nil {
		return fmt.Errorf("delete message reaction: %w", err)
	}
	return nil
}
