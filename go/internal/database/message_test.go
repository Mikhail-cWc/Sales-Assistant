package database

import (
	"context"
	"fmt"
	"os"
	"sort"
	"testing"
	"time"

	"github.com/stretchr/testify/require"
)

func TestMessageOperations(t *testing.T) {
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

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE dialogs, messages CASCADE")
	require.NoError(t, err, "Failed to clear dialogs and messages")

	t.Run("CreateMessage", func(t *testing.T) {
		testCreateMessage(t, ctx, db)
	})

	t.Run("GetMessage", func(t *testing.T) {
		testGetMessage(t, ctx, db)
	})

	t.Run("GetFirstMessage", func(t *testing.T) {
		testGetFirstMessage(t, ctx, db)
	})

	t.Run("ListMessages", func(t *testing.T) {
		testListMessages(t, ctx, db)
	})
}

func testCreateMessage(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err, "CreateDialog should succeed")

	userMsg, err := db.CreateMessage(ctx, dialog.ID, "test-user-1", "Hello", UserMessageType)
	require.NoError(t, err, "CreateMessage should succeed")
	require.NotEmpty(t, userMsg.ID, "Message ID should not be empty")
	require.Equal(t, dialog.ID, userMsg.DialogID)
	require.Equal(t, "test-user-1", userMsg.UserID)
	require.Equal(t, "Hello", userMsg.Content)
	require.Equal(t, UserMessageType, userMsg.MessageType)
	require.WithinDuration(t, time.Now().UTC(), userMsg.CreatedAt, 2*time.Second)

	var createdAt time.Time
	var userID string
	err = db.QueryRowContext(ctx,
		"SELECT created_at, user_id FROM messages WHERE id = $1", userMsg.ID,
	).Scan(&createdAt, &userID)
	require.NoError(t, err)
	require.Equal(t, userMsg.CreatedAt, createdAt)
	require.Equal(t, "test-user-1", userID)

	updatedDialog, err := db.GetDialog(ctx, dialog.ID)
	require.NoError(t, err)
	require.True(t, updatedDialog.UpdatedAt.After(dialog.UpdatedAt),
		"Dialog timestamp should be updated")

	assistantMsg, err := db.CreateMessage(ctx, dialog.ID, "test-user-1", "Hi there", AssistantMessageType)
	require.NoError(t, err)
	require.Equal(t, AssistantMessageType, assistantMsg.MessageType)

	_, err = db.CreateMessage(ctx, dialog.ID, "test-user-1", "Invalid", "invalid_type")
	require.Error(t, err, "Should reject invalid message type")
	require.Contains(t, err.Error(), "invalid message type")

	t.Run("NonExistentDialog", func(t *testing.T) {
		_, err := db.CreateMessage(ctx, "non-existent-dialog", "test-user-1", "Test", UserMessageType)
		require.Error(t, err, "Should reject non-existent dialog")
		require.Contains(t, err.Error(), "dialog non-existent-dialog not found")
		require.ErrorIs(t, err, ErrNotFound)
	})

	t.Run("DeletedDialog", func(t *testing.T) {
		tempDialog, err := db.CreateDialog(ctx, "test-user-1")
		require.NoError(t, err)
		err = db.DeleteDialog(ctx, "test-user-1", tempDialog.ID)
		require.NoError(t, err)

		_, err = db.CreateMessage(ctx, tempDialog.ID, "test-user-1", "Test", UserMessageType)
		require.Error(t, err, "Should reject deleted dialog")
		require.Contains(t, err.Error(), "dialog "+tempDialog.ID+" not found")
		require.ErrorIs(t, err, ErrNotFound)
	})
}

func testGetMessage(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err)
	msg, err := db.CreateMessage(ctx, dialog.ID, "test-user-1", "Test message", UserMessageType)
	require.NoError(t, err)

	retrieved, err := db.GetMessage(ctx, msg.ID)
	require.NoError(t, err, "GetMessage should succeed")
	require.Equal(t, msg.ID, retrieved.ID)
	require.Equal(t, msg.UserID, retrieved.UserID)
	require.Equal(t, msg.Content, retrieved.Content)
	require.Equal(t, msg.MessageType, retrieved.MessageType)
	require.WithinDuration(t, msg.CreatedAt, retrieved.CreatedAt, time.Millisecond)

	_, err = db.GetMessage(ctx, "non-existent-id")
	require.ErrorIs(t, err, ErrNotFound, "Should return ErrNotFound")
}

func testGetFirstMessage(t *testing.T, ctx context.Context, db *DB) {
	testUserID := "test-user-first"
	dialog, err := db.CreateDialog(ctx, testUserID)
	require.NoError(t, err)

	t.Run("EmptyDialog", func(t *testing.T) {
		_, err := db.GetFirstMessage(ctx, dialog.ID)
		require.ErrorIs(t, err, ErrNotFound, "Should return ErrNotFound for empty dialog")
	})

	msg1, err := db.CreateMessage(ctx, dialog.ID, testUserID, "First message", UserMessageType)
	require.NoError(t, err)

	t.Run("SingleMessage", func(t *testing.T) {
		first, err := db.GetFirstMessage(ctx, dialog.ID)
		require.NoError(t, err, "GetFirstMessage should succeed")
		require.Equal(t, msg1.ID, first.ID)
		require.Equal(t, msg1.Content, first.Content)
		require.Equal(t, msg1.MessageType, first.MessageType)
	})

	time.Sleep(10 * time.Millisecond)
	_, err = db.CreateMessage(ctx, dialog.ID, testUserID, "Second message", AssistantMessageType)
	require.NoError(t, err)

	t.Run("MultipleMessages", func(t *testing.T) {
		first, err := db.GetFirstMessage(ctx, dialog.ID)
		require.NoError(t, err, "GetFirstMessage should succeed")
		require.Equal(t, msg1.ID, first.ID)
		require.Equal(t, msg1.Content, first.Content)
		require.Equal(t, msg1.MessageType, first.MessageType)
	})

	time.Sleep(10 * time.Millisecond)
	_, err = db.CreateMessage(ctx, dialog.ID, testUserID, "Third message", UserMessageType)
	require.NoError(t, err)

	t.Run("ThreeMessages", func(t *testing.T) {
		first, err := db.GetFirstMessage(ctx, dialog.ID)
		require.NoError(t, err, "GetFirstMessage should succeed")
		require.Equal(t, msg1.ID, first.ID)
		require.Equal(t, msg1.Content, first.Content)
		require.Equal(t, msg1.MessageType, first.MessageType)
	})

	t.Run("NonExistentDialog", func(t *testing.T) {
		_, err := db.GetFirstMessage(ctx, "non-existent-dialog")
		require.ErrorIs(t, err, ErrNotFound, "Should return ErrNotFound for non-existent dialog")
	})
}

func testListMessages(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err)

	messages := make([]*Message, 15)
	for i := 0; i < 15; i++ {
		msgType := UserMessageType
		if i%2 == 0 {
			msgType = AssistantMessageType
		}

		createdAt := time.Now().UTC().Add(time.Duration(i) * time.Second)
		msg := &Message{
			ID: fmt.Sprintf("msg-%d", i), DialogID: dialog.ID, UserID: "test-user-1",
			Content:     fmt.Sprintf("Message %d", i),
			MessageType: msgType,
			CreatedAt:   createdAt,
		}

		_, err = db.ExecContext(ctx, `
			INSERT INTO messages (id, dialog_id, user_id, content, message_type, created_at)
			VALUES ($1, $2, $3, $4, $5, $6)
		`, msg.ID, msg.DialogID, msg.UserID, msg.Content, msg.MessageType, msg.CreatedAt)
		require.NoError(t, err)
		messages[i] = msg
	}

	sort.Slice(messages, func(i, j int) bool {
		if messages[i].CreatedAt.Equal(messages[j].CreatedAt) {
			return messages[i].ID > messages[j].ID
		}
		return messages[i].CreatedAt.After(messages[j].CreatedAt)
	})

	t.Run("FirstPage", func(t *testing.T) {
		result, nextToken, err := db.ListMessages(ctx, dialog.ID, "test-user-1", 5, "")
		require.NoError(t, err, "ListMessages should succeed")
		require.Len(t, result, 5, "Should return 5 messages")
		require.NotEmpty(t, nextToken, "Should have next page token")

		require.Equal(t, "Message 14", result[0].Content)
		require.Equal(t, "Message 13", result[1].Content)
		require.Equal(t, "Message 12", result[2].Content)
		require.Equal(t, "Message 11", result[3].Content)
		require.Equal(t, "Message 10", result[4].Content)
	})

	t.Run("SecondPage", func(t *testing.T) {
		_, token, err := db.ListMessages(ctx, dialog.ID, "test-user-1", 5, "")
		require.NoError(t, err)

		result, nextToken, err := db.ListMessages(ctx, dialog.ID, "test-user-1", 5, token)
		require.NoError(t, err)
		require.Len(t, result, 5, "Should return 5 messages")
		require.NotEmpty(t, nextToken, "Should have next page token")

		require.Equal(t, "Message 9", result[0].Content)
		require.Equal(t, "Message 8", result[1].Content)
		require.Equal(t, "Message 7", result[2].Content)
		require.Equal(t, "Message 6", result[3].Content)
		require.Equal(t, "Message 5", result[4].Content)
	})

	t.Run("ThirdPage", func(t *testing.T) {
		var token string
		_, token, err = db.ListMessages(ctx, dialog.ID, "test-user-1", 5, "")
		require.NoError(t, err)
		_, token, err = db.ListMessages(ctx, dialog.ID, "test-user-1", 5, token)
		require.NoError(t, err)

		result, nextToken, err := db.ListMessages(ctx, dialog.ID, "test-user-1", 5, token)
		require.NoError(t, err)
		require.Len(t, result, 5, "Should return 5 messages")
		require.Empty(t, nextToken, "Should have no next token")

		require.Equal(t, "Message 4", result[0].Content)
		require.Equal(t, "Message 3", result[1].Content)
		require.Equal(t, "Message 2", result[2].Content)
		require.Equal(t, "Message 1", result[3].Content)
		require.Equal(t, "Message 0", result[4].Content)
	})

	t.Run("Empty", func(t *testing.T) {
		emptyDialog, err := db.CreateDialog(ctx, "test-user-1")
		require.NoError(t, err)

		result, nextToken, err := db.ListMessages(ctx, emptyDialog.ID, "test-user-1", 10, "")
		require.NoError(t, err)
		require.Empty(t, result, "Should return empty list")
		require.Empty(t, nextToken, "Should have no next token")
	})

	t.Run("InvalidToken", func(t *testing.T) {
		_, _, err := db.ListMessages(ctx, dialog.ID, "test-user-1", 5, "invalid-token")
		require.Error(t, err, "Should return error for invalid token")
	})

	t.Run("InvalidDialog", func(t *testing.T) {
		messages, token, err := db.ListMessages(ctx, "invalid-dialog", "test-user-1", 5, "")
		require.NoError(t, err)
		require.Empty(t, messages)
		require.Empty(t, token)
	})
}
