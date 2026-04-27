package database

import (
	"context"
	"os"
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestDialogOperations(t *testing.T) {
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

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err, "Failed to clear dialogs")

	t.Run("CreateDialog", func(t *testing.T) {
		testCreateDialog(t, ctx, db)
	})

	t.Run("GetDialog", func(t *testing.T) {
		testGetDialog(t, ctx, db)
	})

	t.Run("DeleteDialog", func(t *testing.T) {
		testDeleteDialog(t, ctx, db)
	})

	t.Run("ListDialogs", func(t *testing.T) {
		testListDialogs(t, ctx, db)
	})

	t.Run("UpdateDialogTimestamp", func(t *testing.T) {
		testUpdateDialogTimestamp(t, ctx, db)
	})
}

func testCreateDialog(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err, "CreateDialog should succeed")
	require.NotEmpty(t, dialog.ID, "Dialog ID should not be empty")
	require.Equal(t, "test-user-1", dialog.UserID, "UserID should match")
	require.WithinDuration(t, time.Now().UTC(), dialog.CreatedAt, 2*time.Second)
	require.WithinDuration(t, time.Now().UTC(), dialog.UpdatedAt, 2*time.Second)

	var createdAt, updatedAt time.Time
	var userID string
	err = db.QueryRowContext(ctx,
		"SELECT created_at, updated_at, user_id FROM dialogs WHERE id = $1",
		dialog.ID,
	).Scan(&createdAt, &updatedAt, &userID)
	require.NoError(t, err, "Should find created dialog")
	require.Equal(t, dialog.CreatedAt, createdAt)
	require.Equal(t, dialog.UpdatedAt, updatedAt)
	require.Equal(t, "test-user-1", userID)
}

func testGetDialog(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err)

	retrieved, err := db.GetDialog(ctx, dialog.ID)
	require.NoError(t, err, "GetDialog should succeed")
	require.Equal(t, dialog.ID, retrieved.ID)
	require.Equal(t, dialog.UserID, retrieved.UserID)
	require.Equal(t, dialog.CreatedAt, retrieved.CreatedAt)
	require.Equal(t, dialog.UpdatedAt, retrieved.UpdatedAt)

	_, err = db.GetDialog(ctx, uuid.NewString())
	require.ErrorIs(t, err, ErrNotFound, "Should return ErrNotFound")
}

func testDeleteDialog(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err)

	err = db.DeleteDialog(ctx, "test-user-1", dialog.ID)
	require.NoError(t, err, "DeleteDialog should succeed")

	_, err = db.GetDialog(ctx, dialog.ID)
	require.ErrorIs(t, err, ErrNotFound, "Dialog should be deleted")

	err = db.DeleteDialog(ctx, "test-user-1", uuid.NewString())
	require.ErrorIs(t, err, ErrNotFound, "Should return ErrNotFound")
}

func testListDialogs(t *testing.T, ctx context.Context, db *DB) {
	dialogs := make([]*Dialog, 10)
	for i := 0; i < 10; i++ {
		d, err := db.CreateDialog(ctx, "test-user-1")
		require.NoError(t, err)
		dialogs[i] = d
		time.Sleep(10 * time.Millisecond)
	}

	t.Run("FirstPage", func(t *testing.T) {
		result, nextToken, err := db.ListDialogs(ctx, "test-user-1", 5, "")
		require.NoError(t, err, "ListDialogs should succeed")
		require.Len(t, result, 5, "Should return 5 dialogs")
		require.NotEmpty(t, nextToken, "Should have next page token")
		require.True(t, result[0].UpdatedAt.After(result[4].UpdatedAt),
			"Results should be ordered newest first")
	})

	t.Run("SecondPage", func(t *testing.T) {
		_, token, err := db.ListDialogs(ctx, "test-user-1", 5, "")
		require.NoError(t, err)

		result, nextToken, err := db.ListDialogs(ctx, "test-user-1", 5, token)
		require.NoError(t, err)
		require.Len(t, result, 5, "Should return 5 dialogs")
		require.NotEmpty(t, nextToken, "Should have next page token")
	})

	t.Run("FinalPage", func(t *testing.T) {
		var (
			token string
			err   error
		)
		for i := 0; i < 2; i++ {
			_, token, err = db.ListDialogs(ctx, "test-user-1", 5, token)
			require.NoError(t, err)
		}

		result, nextToken, err := db.ListDialogs(ctx, "test-user-1", 5, token)
		require.NoError(t, err)
		require.Len(t, result, 0, "Should return no dialogs")
		require.Empty(t, nextToken, "Should have no next token")
	})

	t.Run("Empty", func(t *testing.T) {
		_, err := db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
		require.NoError(t, err)

		result, nextToken, err := db.ListDialogs(ctx, "test-user-1", 10, "")
		require.NoError(t, err)
		require.Empty(t, result, "Should return empty list")
		require.Empty(t, nextToken, "Should have no next token")
	})

	t.Run("InvalidToken", func(t *testing.T) {
		_, _, err := db.ListDialogs(ctx, "test-user-1", 5, "invalid-token")
		require.Error(t, err, "Should return error for invalid token")
	})
}

func testUpdateDialogTimestamp(t *testing.T, ctx context.Context, db *DB) {
	dialog, err := db.CreateDialog(ctx, "test-user-1")
	require.NoError(t, err)
	originalUpdatedAt := dialog.UpdatedAt

	time.Sleep(100 * time.Millisecond)
	err = db.UpdateDialog(ctx, dialog.ID)
	require.NoError(t, err, "UpdateDialogTimestamp should succeed")

	updated, err := db.GetDialog(ctx, dialog.ID)
	require.NoError(t, err)

	require.True(t, updated.UpdatedAt.After(originalUpdatedAt),
		"UpdatedAt should be refreshed")
	require.Equal(t, dialog.CreatedAt, updated.CreatedAt,
		"CreatedAt should not change")

	err = db.UpdateDialog(ctx, uuid.NewString())
	require.ErrorIs(t, err, ErrNotFound, "Should return ErrNotFound")
}
