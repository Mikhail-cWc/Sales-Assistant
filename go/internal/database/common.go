package database

import (
	"context"
	"database/sql"
	"encoding/base64"
	"encoding/json"
	"errors"
	"time"
)

type PageToken struct {
	CreatedAt time.Time `json:"created_at"`
	ID        string    `json:"id"`
}

func decodePageToken(pageToken string) (PageToken, error) {
	if pageToken == "" {
		return PageToken{}, nil
	}
	decoded, err := base64.StdEncoding.DecodeString(pageToken)
	if err != nil {
		return PageToken{}, err
	}
	var result PageToken
	if err := json.Unmarshal(decoded, &result); err != nil {
		return result, err
	}
	return result, nil
}

func encodePageToken(pageToken PageToken) (string, error) {
	result, err := json.Marshal(pageToken)
	if err != nil {
		return "", err
	}
	return base64.StdEncoding.EncodeToString(result), nil
}

func (db *DB) Tx(ctx context.Context, opts *sql.TxOptions, callback func(tx *sql.Tx) error) error {
	tx, err := db.BeginTx(ctx, opts)
	if err != nil {
		return err
	}
	if err := callback(tx); err != nil {
		return errors.Join(err, tx.Rollback())
	}
	return tx.Commit()
}
