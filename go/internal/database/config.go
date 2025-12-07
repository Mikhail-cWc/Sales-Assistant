package database

import (
	"fmt"
	"os"
	"time"
)

const (
	defaultMaxOpenConns    = 25
	defaultMaxIdleConns    = 5
	defaultMaxConnLifetime = 5 * time.Minute
)

type Config struct {
	Host            string        `json:"host" yaml:"host"`
	Port            int           `json:"port" yaml:"port"`
	User            string        `json:"user" yaml:"user"`
	Password        string        `json:"password" yaml:"password"`
	DBName          string        `json:"dbname" yaml:"dbname"`
	SSLMode         string        `json:"sslmode" yaml:"sslmode"` // "disable", "require", etc.
	MigrationsPath  string        `json:"migrations_path" yaml:"migrations_path"`
	MaxOpenConns    int           `json:"max_open_conns" yaml:"max_open_conns"`
	MaxIdleConns    int           `json:"max_idle_conns" yaml:"max_idle_conns"`
	MaxConnLifetime time.Duration `json:"max_conn_lifetime" yaml:"max_conn_lifetime"`
}

func (c *Config) ConnectionString() string {
	password := c.Password
	if os.Getenv("DB_PASSWORD") != "" {
		password = string(os.Getenv("DB_PASSWORD"))
	}
	fmt.Println(password)
	return fmt.Sprintf("host=%s port=%d user=%s password=%s dbname=%s sslmode=%s",
		c.Host, c.Port, c.User, password, c.DBName, c.SSLMode)
}

func (c *Config) Init() error {
	if c.Host == "" {
		return fmt.Errorf("database host is required")
	}
	if c.DBName == "" {
		return fmt.Errorf("database name is required")
	}
	if _, err := os.Stat(c.MigrationsPath); os.IsNotExist(err) {
		return fmt.Errorf("migrations path does not exist: %s", c.MigrationsPath)
	}
	if c.MaxOpenConns <= 0 {
		c.MaxOpenConns = defaultMaxOpenConns
	}
	if c.MaxIdleConns <= 0 {
		c.MaxIdleConns = defaultMaxIdleConns
	}
	if c.MaxConnLifetime <= 0 {
		c.MaxConnLifetime = defaultMaxConnLifetime
	}
	return nil
}
