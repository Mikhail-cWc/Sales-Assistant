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
	CreatedAt time.Time `json:"created_at"`
	UpdatedAt time.Time `json:"updated_at"`
}

func (db *DB) CreateDialog(ctx context.Context) (*Dialog, error) {
	query := `
		INSERT INTO dialogs (id, created_at, updated_at)
		VALUES ($1, $2, $3)
		RETURNING id, created_at, updated_at
	`

	now := time.Now()
	dialog := &Dialog{
		ID:        uuid.New().String(),
		CreatedAt: now,
		UpdatedAt: now,
	}

	err := db.QueryRowContext(ctx, query, dialog.ID, dialog.CreatedAt, dialog.UpdatedAt).Scan(
		&dialog.ID, &dialog.CreatedAt, &dialog.UpdatedAt,
	)
	if err != nil {
		return nil, fmt.Errorf("create dialog: %w", err)
	}

	return dialog, nil
}

func (db *DB) ListDialogs(ctx context.Context, pageSize int, pageToken string) ([]*Dialog, string, error) {
	decodedPageToken, err := decodePageToken(pageToken)
	if err != nil {
		return nil, "", err
	}
	pageToken = decodedPageToken.ID

	baseQuery := `
		SELECT id, created_at, updated_at 
		FROM dialogs
		WHERE updated_at < (SELECT updated_at FROM dialogs WHERE id = $1)
		ORDER BY updated_at DESC
		LIMIT $2
	`

	firstPageQuery := `
		SELECT id, created_at, updated_at 
		FROM dialogs
		ORDER BY updated_at DESC
		LIMIT $1
	`

	var rows *sql.Rows

	if pageToken == "" {
		rows, err = db.QueryContext(ctx, firstPageQuery, pageSize+1)
	} else {
		rows, err = db.QueryContext(ctx, baseQuery, pageToken, pageSize+1)
	}

	if err != nil {
		return nil, "", fmt.Errorf("query dialogs: %w", err)
	}
	defer rows.Close()

	dialogs := make([]*Dialog, 0, pageSize+1)
	var lastID string

	for rows.Next() {
		var d Dialog
		if err := rows.Scan(&d.ID, &d.CreatedAt, &d.UpdatedAt); err != nil {
			return nil, "", fmt.Errorf("scan dialog: %w", err)
		}
		dialogs = append(dialogs, &d)
		lastID = d.ID
	}

	var nextPageToken string
	if len(dialogs) == pageSize+1 {
		dialogs = dialogs[:pageSize]
		nextPageToken, err = encodePageToken(PageToken{ID: lastID})
		if err != nil {
			return nil, "", err
		}
	}

	return dialogs, nextPageToken, nil
}

func (db *DB) GetDialog(ctx context.Context, id string) (*Dialog, error) {
	query := `
		SELECT id, created_at, updated_at 
		FROM dialogs 
		WHERE id = $1
	`

	var dialog Dialog
	err := db.QueryRowContext(ctx, query, id).Scan(
		&dialog.ID, &dialog.CreatedAt, &dialog.UpdatedAt,
	)

	switch {
	case errors.Is(err, sql.ErrNoRows):
		return nil, ErrNotFound
	case err != nil:
		return nil, fmt.Errorf("get dialog: %w", err)
	}

	return &dialog, nil
}

func (db *DB) DeleteDialog(ctx context.Context, id string) error {
	query := `DELETE FROM dialogs WHERE id = $1`

	result, err := db.ExecContext(ctx, query, id)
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
