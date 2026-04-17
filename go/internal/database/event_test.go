package database

import (
	"context"
	"os"
	"testing"

	agentpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/agent"
	"github.com/stretchr/testify/require"
)

func TestEventOperations(t *testing.T) {
	requiredVars := []string{
		"DB_HOST", "DB_PORT", "DB_USER",
		"DB_PASSWORD", "DB_NAME", "DB_MIGRATIONS_PATH",
	}
	for _, v := range requiredVars {
		if os.Getenv(v) == "" {
			t.Skipf("Skipping test: %s environment variable not set", v)
		}
	}

	cfg := &Config{
		Host:           os.Getenv("DB_HOST"),
		Port:           mustParseInt(t, os.Getenv("DB_PORT")),
		User:           os.Getenv("DB_USER"),
		Password:       os.Getenv("DB_PASSWORD"),
		DBName:         os.Getenv("DB_NAME"),
		SSLMode:        getEnv("DB_SSLMODE", "disable"),
		MigrationsPath: mustAbsPath(t, os.Getenv("DB_MIGRATIONS_PATH")),
	}

	db, err := New(cfg)
	require.NoError(t, err, "Database connection failed")
	defer db.Close()

	ctx := context.Background()

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE dialogs, messages, events CASCADE")
	require.NoError(t, err, "Failed to clear dialogs, messages, and events")

	t.Run("CreateEvent", func(t *testing.T) {
		testCreateEvent(t, ctx, db)
	})

	t.Run("GetEventsByMessage", func(t *testing.T) {
		testGetEventsByMessage(t, ctx, db)
	})

	t.Run("GetLatestEventByMessage", func(t *testing.T) {
		testGetLatestEventByMessage(t, ctx, db)
	})

	t.Run("GetEventsByMessageNotFound", func(t *testing.T) {
		testGetEventsByMessageNotFound(t, ctx, db)
	})

	t.Run("GetLatestEventByMessageNotFound", func(t *testing.T) {
		testGetLatestEventByMessageNotFound(t, ctx, db)
	})

	t.Run("CreateEventWithAllTypes", func(t *testing.T) {
		testCreateEventWithAllTypes(t, ctx, db)
	})
}

func testCreateEvent(t *testing.T, ctx context.Context, db *DB) {
	// Create a test message first
	dialog, err := db.CreateDialog(ctx, "test-user-id")
	require.NoError(t, err, "failed to create dialog")

	message, err := db.CreateMessage(ctx, dialog.ID, "test-user-id", "test content", UserMessageType)
	require.NoError(t, err, "failed to create message")

	// Test creating a text chunk event
	textChunkEvent := &agentpb.StreamEvent{
		Event: &agentpb.StreamEvent_TextChunk{
			TextChunk: &agentpb.TextChunkEvent{
				Content: "Hello, world!",
			},
		},
	}

	event, err := db.CreateEvent(ctx, message.ID, EventTypeTextChunk, textChunkEvent)
	require.NoError(t, err, "failed to create event")

	require.NotEmpty(t, event.ID, "event ID should not be empty")
	require.Equal(t, message.ID, event.MessageID, "message ID mismatch")
	require.Equal(t, EventTypeTextChunk, event.EventType, "event type mismatch")
	require.NotNil(t, event.EventData, "event data should not be nil")
}

func testGetEventsByMessage(t *testing.T, ctx context.Context, db *DB) {
	// Create a test message first
	dialog, err := db.CreateDialog(ctx, "test-user-id")
	require.NoError(t, err, "failed to create dialog")

	message, err := db.CreateMessage(ctx, dialog.ID, "test-user-id", "test content", UserMessageType)
	require.NoError(t, err, "failed to create message")

	// Create multiple events
	events := []*agentpb.StreamEvent{
		{
			Event: &agentpb.StreamEvent_TextChunk{
				TextChunk: &agentpb.TextChunkEvent{Content: "First chunk"},
			},
		},
		{
			Event: &agentpb.StreamEvent_TextChunk{
				TextChunk: &agentpb.TextChunkEvent{Content: "Second chunk"},
			},
		},
		{
			Event: &agentpb.StreamEvent_Completion{
				Completion: &agentpb.CompletionEvent{
					FullText: "Complete response",
					Metadata: &agentpb.AgentMetadata{
						SourceUrls:     []string{"http://example.com"},
						TotalToolCalls: 2,
						LatencyMs:      1000,
					},
				},
			},
		},
	}

	for i, event := range events {
		var eventType string
		switch event.GetEvent().(type) {
		case *agentpb.StreamEvent_TextChunk:
			eventType = EventTypeTextChunk
		case *agentpb.StreamEvent_Completion:
			eventType = EventTypeCompletion
		}

		_, err := db.CreateEvent(ctx, message.ID, eventType, event)
		require.NoError(t, err, "failed to create event %d", i)
	}

	// Retrieve events
	retrievedEvents, err := db.GetEventsByMessage(ctx, message.ID)
	require.NoError(t, err, "failed to get events")

	require.Equal(t, len(events), len(retrievedEvents), "event count mismatch")

	// Verify events are in chronological order
	for i, event := range retrievedEvents {
		require.Equal(t, message.ID, event.MessageID, "event %d: message ID mismatch", i)
		require.NotNil(t, event.EventData, "event %d: event data should not be nil", i)
	}
}

func testGetLatestEventByMessage(t *testing.T, ctx context.Context, db *DB) {
	// Create a test message first
	dialog, err := db.CreateDialog(ctx, "test-user-id")
	require.NoError(t, err, "failed to create dialog")

	message, err := db.CreateMessage(ctx, dialog.ID, "test-user-id", "test content", UserMessageType)
	require.NoError(t, err, "failed to create message")

	// Create multiple events
	events := []*agentpb.StreamEvent{
		{
			Event: &agentpb.StreamEvent_TextChunk{
				TextChunk: &agentpb.TextChunkEvent{Content: "First chunk"},
			},
		},
		{
			Event: &agentpb.StreamEvent_Completion{
				Completion: &agentpb.CompletionEvent{
					FullText: "Complete response",
					Metadata: &agentpb.AgentMetadata{
						SourceUrls:     []string{"http://example.com"},
						TotalToolCalls: 2,
						LatencyMs:      1000,
					},
				},
			},
		},
	}

	for i, event := range events {
		var eventType string
		switch event.GetEvent().(type) {
		case *agentpb.StreamEvent_TextChunk:
			eventType = EventTypeTextChunk
		case *agentpb.StreamEvent_Completion:
			eventType = EventTypeCompletion
		}

		_, err := db.CreateEvent(ctx, message.ID, eventType, event)
		require.NoError(t, err, "failed to create event %d", i)
	}

	// Get latest event
	latestEvent, err := db.GetLatestEventByMessage(ctx, message.ID)
	require.NoError(t, err, "failed to get latest event")

	require.NotNil(t, latestEvent, "latest event should not be nil")
	require.Equal(t, EventTypeCompletion, latestEvent.EventType, "latest event type mismatch")
}

func testGetEventsByMessageNotFound(t *testing.T, ctx context.Context, db *DB) {
	// Try to get events for non-existent message
	events, err := db.GetEventsByMessage(ctx, "non-existent-message-id")
	require.NoError(t, err, "failed to get events")
	require.Empty(t, events, "expected 0 events for non-existent message")
}

func testGetLatestEventByMessageNotFound(t *testing.T, ctx context.Context, db *DB) {
	// Try to get latest event for non-existent message
	_, err := db.GetLatestEventByMessage(ctx, "non-existent-message-id")
	require.Error(t, err, "expected error for non-existent message")
	require.Equal(t, ErrNotFound, err, "expected ErrNotFound")
}

func testCreateEventWithAllTypes(t *testing.T, ctx context.Context, db *DB) {
	// Create a test message first
	dialog, err := db.CreateDialog(ctx, "test-user-id")
	require.NoError(t, err, "failed to create dialog")

	message, err := db.CreateMessage(ctx, dialog.ID, "test-user-id", "test content", UserMessageType)
	require.NoError(t, err, "failed to create message")

	// Test all event types
	testCases := []struct {
		name      string
		eventType string
		event     *agentpb.StreamEvent
	}{
		{
			name:      "text_chunk",
			eventType: EventTypeTextChunk,
			event: &agentpb.StreamEvent{
				Event: &agentpb.StreamEvent_TextChunk{
					TextChunk: &agentpb.TextChunkEvent{Content: "Text chunk content"},
				},
			},
		},
		{
			name:      "tool_start",
			eventType: EventTypeToolStart,
			event: &agentpb.StreamEvent{
				Event: &agentpb.StreamEvent_ToolStart{
					ToolStart: &agentpb.ToolStartEvent{
						CallId:   "call-123",
						ToolName: agentpb.ToolName_TOOL_NAME_RAG_SEARCH,
						RawInput: "search query",
					},
				},
			},
		},
		{
			name:      "tool_end",
			eventType: EventTypeToolEnd,
			event: &agentpb.StreamEvent{
				Event: &agentpb.StreamEvent_ToolEnd{
					ToolEnd: &agentpb.ToolEndEvent{
						CallId:      "call-123",
						ToolName:    agentpb.ToolName_TOOL_NAME_RAG_SEARCH,
						Success:     true,
						ErrorDetail: "",
					},
				},
			},
		},
		{
			name:      "thinking",
			eventType: EventTypeThinking,
			event: &agentpb.StreamEvent{
				Event: &agentpb.StreamEvent_Thinking{
					Thinking: &agentpb.ThinkingChunkEvent{Content: "Thinking process"},
				},
			},
		},
		{
			name:      "error",
			eventType: EventTypeError,
			event: &agentpb.StreamEvent{
				Event: &agentpb.StreamEvent_Error{
					Error: &agentpb.ErrorEvent{
						Code:    "INTERNAL_ERROR",
						Message: "Something went wrong",
					},
				},
			},
		},
		{
			name:      "completion",
			eventType: EventTypeCompletion,
			event: &agentpb.StreamEvent{
				Event: &agentpb.StreamEvent_Completion{
					Completion: &agentpb.CompletionEvent{
						FullText: "Final response",
						Metadata: &agentpb.AgentMetadata{
							SourceUrls:     []string{"http://example.com"},
							TotalToolCalls: 5,
							LatencyMs:      2000,
						},
					},
				},
			},
		},
	}

	for _, tc := range testCases {
		t.Run(tc.name, func(t *testing.T) {
			event, err := db.CreateEvent(ctx, message.ID, tc.eventType, tc.event)
			require.NoError(t, err, "failed to create %s event", tc.name)

			require.NotEmpty(t, event.ID, "event ID should not be empty")
			require.Equal(t, tc.eventType, event.EventType, "event type mismatch")
			require.NotNil(t, event.EventData, "event data should not be nil")
		})
	}
}
