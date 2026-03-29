package database

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"time"

	"github.com/google/uuid"
)

var (
	ErrNotFound = errors.New("not found")
)

type Dialog struct {
	ID        string    `json:"id"`
	UserID    string    `json:"user_id"`
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}

func (db *DB) CreateDialog(ctx context.Context, userID string) (*Dialog, error) {
	query := `
		INSERT INTO dialogs (id, user_id, created_at, updated_at)
		VALUES ($1, $2, $3, $4)
		RETURNING id, user_id, created_at, updated_at
	`

	now := time.Now()
	dialog := &Dialog{
		ID:        uuid.New().String(),
		UserID:    userID,
		CreatedAt: now,
		UpdatedAt: now,
	}

	err := db.QueryRowContext(ctx, query, dialog.ID, dialog.UserID, dialog.CreatedAt, dialog.UpdatedAt).Scan(
		&dialog.ID, &dialog.UserID, &dialog.CreatedAt, &dialog.UpdatedAt,
	)
	if err != nil {
		return nil, fmt.Errorf("create dialog: %w", err)
	}

	return dialog, nil
}

func (db *DB) ListDialogs(ctx context.Context, userID string, pageSize int, pageToken string) ([]*Dialog, string, error) {
	// Validate page size
	if pageSize <= 0 {
		pageSize = 10
	}
	if pageSize > 100 {
		pageSize = 100
	}

	// Decode page token
	decodedPageToken, err := decodePageToken(pageToken)
	if err != nil {
		return nil, "", fmt.Errorf("decode page token: %w", err)
	}
	pageToken = decodedPageToken.ID

	// Build query based on whether we have a page token
	var rows *sql.Rows
	if pageToken == "" {
		// First page query
		query := `
			SELECT id, user_id, created_at, updated_at
			FROM dialogs
			WHERE user_id = $1
			ORDER BY updated_at DESC
			LIMIT $2
		`
		rows, err = db.QueryContext(ctx, query, userID, pageSize+1)
	} else {
		// Subsequent pages query
		query := `
			SELECT id, user_id, created_at, updated_at
			FROM dialogs
			WHERE user_id = $1 AND updated_at < (SELECT updated_at FROM dialogs WHERE id = $2 LIMIT 1)
			ORDER BY updated_at DESC
			LIMIT $3
		`
		rows, err = db.QueryContext(ctx, query, userID, pageToken, pageSize+1)
	}

	if err != nil {
		return nil, "", fmt.Errorf("query dialogs: %w", err)
	}
	defer rows.Close()

	// Process rows
	dialogs := make([]*Dialog, 0, pageSize+1)
	var lastID string

	for rows.Next() {
		var d Dialog
		if err := rows.Scan(&d.ID, &d.UserID, &d.CreatedAt, &d.UpdatedAt); err != nil {
			return nil, "", fmt.Errorf("scan dialog: %w", err)
		}
		dialogs = append(dialogs, &d)
		lastID = d.ID
	}

	// Check for errors during iteration
	if err = rows.Err(); err != nil {
		return nil, "", fmt.Errorf("iterate dialogs: %w", err)
	}

	// Handle pagination
	var nextPageToken string
	if len(dialogs) == pageSize+1 {
		// Remove the extra dialog we fetched for pagination
		dialogs = dialogs[:pageSize]
		nextPageToken, err = encodePageToken(PageToken{ID: lastID})
		if err != nil {
			return nil, "", fmt.Errorf("encode page token: %w", err)
		}
	}

	return dialogs, nextPageToken, nil
}

func (db *DB) GetDialog(ctx context.Context, id string) (*Dialog, error) {
	query := `
		SELECT id, user_id, created_at, updated_at
		FROM dialogs
		WHERE id = $1
	`

	var dialog Dialog
	err := db.QueryRowContext(ctx, query, id).Scan(
		&dialog.ID, &dialog.UserID, &dialog.CreatedAt, &dialog.UpdatedAt,
	)

	switch {
	case errors.Is(err, sql.ErrNoRows):
		return nil, ErrNotFound
	case err != nil:
		return nil, fmt.Errorf("get dialog: %w", err)
	}

	return &dialog, nil
}

func (db *DB) DeleteDialog(ctx context.Context, userID string, id string) error {
	query := `DELETE FROM dialogs WHERE id = $1 AND user_id = $2`

	result, err := db.ExecContext(ctx, query, id, userID)
	if err != nil {
		return fmt.Errorf("delete dialog: %w", err)
	}

	rowsAffected, err := result.RowsAffected()
	if err != nil {
		return fmt.Errorf("check rows affected: %w", err)
	}

	if rowsAffected == 0 {
		return ErrNotFound
	}

	return nil
}

func (db *DB) UpdateDialog(ctx context.Context, id string) error {
	query := `UPDATE dialogs SET updated_at = $1 WHERE id = $2 RETURNING id`

	row := db.QueryRowContext(ctx, query, time.Now().UTC(), id)
	if row.Err() != nil {
		return row.Err()
	}
	var returnedID string
	if err := row.Scan(&returnedID); err != nil {
		if errors.Is(err, sql.ErrNoRows) {
			return ErrNotFound
		}
		return err
	}
	return nil
}
