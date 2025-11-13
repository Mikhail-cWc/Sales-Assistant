package database

import (
	"database/sql"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"

	"github.com/stretchr/testify/require"
)

func TestLatestMigrationApplied(t *testing.T) {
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

	err = db.ApplyMigrations(cfg.MigrationsPath)
	require.NoError(t, err, "Migration application failed")

	currentVersion, dirty, err := getCurrentDBVersion(db.DB)
	require.NoError(t, err, "Should get current DB version")
	require.False(t, dirty, "Database should not be in dirty state")

	latestVersion, err := getLatestMigrationVersion(cfg.MigrationsPath)
	require.NoError(t, err, "Should get latest migration version")

	require.Equal(t, latestVersion, currentVersion,
		"Current DB version (%d) should match latest migration version (%d)",
		currentVersion, latestVersion)
}

func getCurrentDBVersion(db *sql.DB) (uint, bool, error) {
	var version uint
	var dirty bool
	err := db.QueryRow("SELECT version, dirty FROM schema_migrations").Scan(&version, &dirty)
	if err != nil {
		return 0, false, fmt.Errorf("query failed: %w", err)
	}
	return version, dirty, nil
}

func getLatestMigrationVersion(migrationsPath string) (uint, error) {
	files, err := os.ReadDir(migrationsPath)
	if err != nil {
		return 0, fmt.Errorf("reading migrations directory failed: %w", err)
	}

	var maxVersion uint
	for _, file := range files {
		if file.IsDir() || !strings.HasSuffix(file.Name(), ".up.sql") {
			continue
		}

		filename := file.Name()
		parts := strings.SplitN(filename, "_", 2)
		if len(parts) < 1 {
			continue
		}

		versionStr := strings.TrimLeft(parts[0], "0")
		if versionStr == "" {
			versionStr = "0"
		}

		version, err := strconv.ParseUint(versionStr, 10, 64)
		if err != nil {
			continue
		}

		if uint(version) > maxVersion {
			maxVersion = uint(version)
		}
	}

	if maxVersion == 0 {
		return 0, fmt.Errorf("no valid migration files found in %s", migrationsPath)
	}
	return maxVersion, nil
}

func mustParseInt(t *testing.T, s string) int {
	i, err := strconv.Atoi(s)
	require.NoError(t, err, "Failed to parse integer from %s", s)
	return i
}

func mustAbsPath(t *testing.T, path string) string {
	abs, err := filepath.Abs(path)
	require.NoError(t, err, "Failed to get absolute path for %s", path)
	return abs
}

func getEnv(key, defaultValue string) string {
	if value, exists := os.LookupEnv(key); exists {
		return value
	}
	return defaultValue
}
