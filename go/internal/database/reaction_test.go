package database

import (
	"context"
	"os"
	"testing"

	"github.com/stretchr/testify/require"
)

func TestMessageReactionOperations(t *testing.T) {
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
	require.NoError(t, err)
	defer db.Close()

	ctx := context.Background()
	_, err = db.ExecContext(ctx, "TRUNCATE TABLE dialogs, messages CASCADE")
	require.NoError(t, err)

	dialog, err := db.CreateDialog(ctx, "user-1")
	require.NoError(t, err)
	msg, err := db.CreateMessage(ctx, dialog.ID, "user-1", "test content", AssistantMessageType)
	require.NoError(t, err)

	t.Run("UpsertReaction_like", func(t *testing.T) {
		err := db.UpsertMessageReaction(ctx, msg.ID, "user-1", ReactionLike)
		require.NoError(t, err)
	})

	t.Run("UpsertReaction_update_to_dislike", func(t *testing.T) {
		err := db.UpsertMessageReaction(ctx, msg.ID, "user-1", ReactionDislike)
		require.NoError(t, err)
	})

	t.Run("DeleteReaction", func(t *testing.T) {
		err := db.DeleteMessageReaction(ctx, msg.ID, "user-1")
		require.NoError(t, err)
	})

	t.Run("DeleteReaction_nonexistent_is_ok", func(t *testing.T) {
		err := db.DeleteMessageReaction(ctx, msg.ID, "user-99")
		require.NoError(t, err)
	})
}
