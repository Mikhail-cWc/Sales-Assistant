package database

import (
	"context"
	"database/sql"
	"encoding/json"
	"fmt"
	"time"

	"github.com/google/uuid"
)

const (
	EventTypeTextChunk  = "text_chunk"
	EventTypeToolStart  = "tool_start"
	EventTypeToolEnd    = "tool_end"
	EventTypeThinking   = "thinking"
	EventTypeError      = "error"
	EventTypeCompletion          = "completion"
	EventTypeFollowUpSuggestions = "follow_up_suggestions"
)

type Event struct {
	ID        string          `json:"id"`
	MessageID string          `json:"message_id"`
	EventType string          `json:"event_type"`
	EventData json.RawMessage `json:"event_data"`
	CreatedAt time.Time       `json:"created_at"`
}

// CreateEvent saves an event to the database
func (db *DB) CreateEvent(ctx context.Context, messageID string, eventType string, eventData interface{}) (*Event, error) {
	eventDataJSON, err := json.Marshal(eventData)
	if err != nil {
		return nil, fmt.Errorf("marshal event data: %w", err)
	}

	query := `
		INSERT INTO events (id, message_id, event_type, event_data, created_at)
		VALUES ($1, $2, $3, $4, $5)
		RETURNING id, created_at
	`

	event := &Event{
		ID:        uuid.NewString(),
		MessageID: messageID,
		EventType: eventType,
		EventData: eventDataJSON,
		CreatedAt: time.Now().UTC(),
	}

	err = db.QueryRowContext(ctx, query,
		event.ID, event.MessageID, event.EventType, event.EventData, event.CreatedAt,
	).Scan(&event.ID, &event.CreatedAt)
	if err != nil {
		return nil, fmt.Errorf("insert event: %w", err)
	}

	return event, nil
}

// GetEventsByMessage retrieves all events for a specific message
func (db *DB) GetEventsByMessage(ctx context.Context, messageID string) ([]*Event, error) {
	query := `
		SELECT id, message_id, event_type, event_data, created_at
		FROM events
		WHERE message_id = $1
		ORDER BY created_at ASC
	`

	rows, err := db.QueryContext(ctx, query, messageID)
	if err != nil {
		return nil, fmt.Errorf("query events: %w", err)
	}
	defer rows.Close()

	var events []*Event
	for rows.Next() {
		var event Event
		err := rows.Scan(
			&event.ID,
			&event.MessageID,
			&event.EventType,
			&event.EventData,
			&event.CreatedAt,
		)
		if err != nil {
			return nil, fmt.Errorf("scan event: %w", err)
		}
		events = append(events, &event)
	}

	if err := rows.Err(); err != nil {
		return nil, fmt.Errorf("iterate events: %w", err)
	}

	return events, nil
}

// GetLatestEventByMessage retrieves the most recent event for a specific message
func (db *DB) GetLatestEventByMessage(ctx context.Context, messageID string) (*Event, error) {
	query := `
		SELECT id, message_id, event_type, event_data, created_at
		FROM events
		WHERE message_id = $1
		ORDER BY created_at DESC
		LIMIT 1
	`

	var event Event
	err := db.QueryRowContext(ctx, query, messageID).Scan(
		&event.ID,
		&event.MessageID,
		&event.EventType,
		&event.EventData,
		&event.CreatedAt,
	)

	switch {
	case err == sql.ErrNoRows:
		return nil, ErrNotFound
	case err != nil:
		return nil, fmt.Errorf("query latest event: %w", err)
	default:
		return &event, nil
	}
}
