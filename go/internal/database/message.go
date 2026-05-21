package database

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"time"

	"github.com/google/uuid"
)

const (
	UserMessageType      = "user"
	AssistantMessageType = "assistant"
)

type Message struct {
	ID          string    `json:"id"`
	DialogID    string    `json:"dialog_id"`
	UserID      string    `json:"user_id"`
	Content     string    `json:"content"`
	MessageType string    `json:"message_type"`
	CreatedAt   time.Time `json:"created_at"`
	Reaction    string    `json:"reaction"` // "like", "dislike", or ""
}

func (db *DB) CreateMessage(ctx context.Context, dialogID string, userID string, content, messageType string) (msg *Message, err error) {
	if messageType != UserMessageType && messageType != AssistantMessageType {
		return nil, fmt.Errorf("invalid message type: %s", messageType)
	}

	insertMessageQuery := `
		INSERT INTO messages (id, dialog_id, user_id, content, message_type, created_at)
		VALUES ($1, $2, $3, $4, $5, $6)
		RETURNING id, created_at
	`

	updateDialogQuery := `
		UPDATE dialogs SET updated_at = $1 WHERE id = $2
	`

	if err := db.Tx(ctx, nil, func(tx *sql.Tx) error {
		var exists bool
		err = tx.QueryRowContext(ctx,
			"SELECT EXISTS(SELECT 1 FROM dialogs WHERE id = $1)",
			dialogID,
		).Scan(&exists)
		if err != nil {
			return fmt.Errorf("check dialog existence: %w", err)
		}
		if !exists {
			return fmt.Errorf("dialog %s not found: %w", dialogID, ErrNotFound)
		}

		now := time.Now().UTC()
		msg = &Message{
			ID:          uuid.NewString(),
			DialogID:    dialogID,
			UserID:      userID,
			Content:     content,
			MessageType: messageType,
			CreatedAt:   now,
		}

		err = tx.QueryRowContext(ctx, insertMessageQuery,
			msg.ID, msg.DialogID, msg.UserID, msg.Content, msg.MessageType, msg.CreatedAt,
		).Scan(&msg.ID, &msg.CreatedAt)
		if err != nil {
			return fmt.Errorf("insert message: %w", err)
		}

		_, err = tx.ExecContext(ctx, updateDialogQuery, now, dialogID)
		if err != nil {
			return fmt.Errorf("update dialog timestamp: %w", err)
		}
		return nil
	}); err != nil {
		return nil, err
	}

	return msg, nil
}

// UpdateMessage updates the content of an existing message
func (db *DB) UpdateMessage(ctx context.Context, messageID string, content string) error {
	query := `
		UPDATE messages SET content = $1 WHERE id = $2
	`

	_, err := db.ExecContext(ctx, query, content, messageID)
	if err != nil {
		return fmt.Errorf("update message: %w", err)
	}

	return nil
}

func (db *DB) GetMessage(ctx context.Context, id string) (*Message, error) {
	query := `
		SELECT id, dialog_id, user_id, content, message_type, created_at
		FROM messages
		WHERE id = $1
	`

	var msg Message
	err := db.QueryRowContext(ctx, query, id).Scan(
		&msg.ID, &msg.DialogID, &msg.UserID, &msg.Content, &msg.MessageType, &msg.CreatedAt,
	)

	switch {
	case errors.Is(err, sql.ErrNoRows):
		return nil, ErrNotFound
	case err != nil:
		return nil, fmt.Errorf("get message: %w", err)
	}

	return &msg, nil
}

func (db *DB) GetFirstMessage(ctx context.Context, dialogID string) (*Message, error) {
	query := `
		SELECT m.id, m.dialog_id, m.content, m.message_type, m.created_at
		FROM messages as m
		INNER JOIN dialogs d on d.id = m.dialog_id AND d.id = $1
		ORDER BY m.created_at ASC
		LIMIT 1
	`

	var msg Message
	err := db.QueryRowContext(ctx, query, dialogID).Scan(
		&msg.ID, &msg.DialogID, &msg.Content, &msg.MessageType, &msg.CreatedAt,
	)

	switch {
	case errors.Is(err, sql.ErrNoRows):
		return nil, ErrNotFound
	case err != nil:
		return nil, fmt.Errorf("get first message: %w", err)
	}

	return &msg, nil
}

func (db *DB) ListMessages(ctx context.Context, dialogID, userID string, pageSize int, pageToken string) ([]*Message, string, error) {
	decodedPageToken, err := decodePageToken(pageToken)
	if err != nil {
		return nil, "", err
	}

	baseQuery := `
		SELECT m.id, m.content, m.message_type, m.created_at, COALESCE(r.reaction, '') AS reaction
		FROM messages AS m
		INNER JOIN dialogs d ON d.id = m.dialog_id AND d.id = $1
		LEFT JOIN message_reactions r ON r.message_id = m.id AND r.user_id = $4
		WHERE m.created_at <= $2
		ORDER BY m.created_at DESC
		LIMIT $3
	`

	firstPageQuery := `
		SELECT m.id, m.content, m.message_type, m.created_at, COALESCE(r.reaction, '') AS reaction
		FROM messages AS m
		INNER JOIN dialogs d ON d.id = m.dialog_id AND d.id = $1
		LEFT JOIN message_reactions r ON r.message_id = m.id AND r.user_id = $3
		ORDER BY m.created_at DESC
		LIMIT $2
	`

	var rows *sql.Rows

	if pageToken == "" {
		rows, err = db.QueryContext(ctx, firstPageQuery, dialogID, pageSize+1, userID)
	} else {
		rows, err = db.QueryContext(ctx, baseQuery, dialogID, decodedPageToken.CreatedAt, pageSize+1, userID)
	}

	if err != nil {
		return nil, "", err
	}
	defer rows.Close()

	messages := make([]*Message, 0, pageSize+1)
	var lastCreatedAt time.Time

	for rows.Next() {
		var m Message
		if err := rows.Scan(&m.ID, &m.Content, &m.MessageType, &m.CreatedAt, &m.Reaction); err != nil {
			return nil, "", fmt.Errorf("scan message: %w", err)
		}
		messages = append(messages, &m)
		lastCreatedAt = m.CreatedAt
	}

	var nextPageToken string
	if len(messages) == pageSize+1 {
		messages = messages[:pageSize]
		nextPageToken, err = encodePageToken(PageToken{CreatedAt: lastCreatedAt})
		if err != nil {
			return nil, "", err
		}
	}

	return messages, nextPageToken, nil
}
