package main

import (
	"fmt"
	"net"
	"net/http"
	"os"
	"os/signal"
	"syscall"

	"sales-assistant/internal/database"
	"sales-assistant/internal/grpcutil"
	"sales-assistant/internal/service/chat"
	"sales-assistant/internal/service/user"

	pb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	userpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/user"
	"github.com/prometheus/client_golang/prometheus/promhttp"
	"github.com/spf13/cobra"
	"go.uber.org/zap"
	"google.golang.org/grpc"
	"gopkg.in/yaml.v3"
)

type Config struct {
	Server struct {
		Host string `yaml:"host"`
		Port int    `yaml:"port"`
	} `yaml:"server"`
	Metrics struct {
		Enabled bool   `yaml:"enabled"`
		Host    string `yaml:"host"`
		Port    int    `yaml:"port"`
	} `yaml:"metrics"`
	Database struct {
		Host           string `yaml:"host"`
		Port           int    `yaml:"port"`
		User           string `yaml:"user"`
		Password       string `yaml:"password"`
		PasswordFile   string `yaml:"password_path"`
		Name           string `yaml:"name"`
		SSLMode        string `yaml:"ssl_mode"`
		MigrationsPath string `yaml:"migrations_path"`
	} `yaml:"database"`
	Chat struct {
		ContextSize   int    `yaml:"context_size"`
		JWTSecretPath string `yaml:"jwt_secret_path"`
		jwtSecret     string `yaml:"-"`
	} `yaml:"chat"`
	Agent grpcutil.GRPCConfig `yaml:"agent"`
}

func loadConfig(path string) (*Config, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("read config file: %w", err)
	}

	var config Config
	if err := yaml.Unmarshal(data, &config); err != nil {
		return nil, fmt.Errorf("parse config file: %w", err)
	}

	if config.Chat.JWTSecretPath != "" {
		jwtSecretData, err := os.ReadFile(config.Chat.JWTSecretPath)
		if err != nil {
			return nil, fmt.Errorf("read JWT secret file: %w", err)
		}
		config.Chat.jwtSecret = string(jwtSecretData)
	} else {
		config.Chat.jwtSecret = os.Getenv("JWT_SECRET")
	}

	if config.Database.PasswordFile != "" {
		dbPasswordData, err := os.ReadFile(config.Database.PasswordFile)
		if err != nil {
			return nil, fmt.Errorf("read database password file: %w", err)
		}
		config.Database.Password = string(dbPasswordData)
	}

	return &config, nil
}

func main() {
	logger, _ := zap.NewProduction()
	defer logger.Sync()
	zap.ReplaceGlobals(logger)

	rootCmd := &cobra.Command{
		Use:   "chat-service",
		Short: "Chat service for the Sales Assistant",
		Long:  "A gRPC chat service for the Sales Assistant application",
		RunE:  run,
	}

	rootCmd.Flags().StringP("config", "c", "config/chat-service.yaml", "Path to config file")

	if err := rootCmd.Execute(); err != nil {
		logger.Fatal("Execute command", zap.Error(err))
	}
}

func run(cmd *cobra.Command, args []string) error {
	sugaredLogger := zap.S()
	configPath, err := cmd.Flags().GetString("config")
	if err != nil {
		return fmt.Errorf("get config flag: %w", err)
	}

	config, err := loadConfig(configPath)
	if err != nil {
		return fmt.Errorf("load config: %w", err)
	}

	dbConfig := &database.Config{
		Host:           config.Database.Host,
		Port:           config.Database.Port,
		User:           config.Database.User,
		Password:       config.Database.Password,
		DBName:         config.Database.Name,
		SSLMode:        config.Database.SSLMode,
		MigrationsPath: config.Database.MigrationsPath,
	}

	db, err := database.New(dbConfig)
	sugaredLogger.Infof("err: %v", err)
	if err != nil {
		return fmt.Errorf("connect to database: %w", err)
	}
	defer db.Close()
	if err := db.ApplyMigrations(dbConfig.MigrationsPath); err != nil {
		return fmt.Errorf("apply migrations: %w", err)
	}

	if config.Database.MigrationsPath != "" {
		sugaredLogger.Info("Applying database migrations", zap.String("path", config.Database.MigrationsPath))
		if err := db.ApplyMigrations(config.Database.MigrationsPath); err != nil {
			return fmt.Errorf("apply migrations: %w", err)
		}
		sugaredLogger.Info("Database migrations applied successfully")
	}

	agentConfig := grpcutil.GRPCConfig{
		Address: config.Agent.Address,
	}

	authConfig := chat.NewAuthConfig(config.Chat.jwtSecret)
	chatService := chat.NewService(db, agentConfig, sugaredLogger.Named("chat-service"), config.Chat.ContextSize, authConfig)
	userService := user.NewService(db, config.Chat.jwtSecret, sugaredLogger.Named("user-service"))

	grpcServer := grpc.NewServer()
	pb.RegisterChatServiceServer(grpcServer, chatService)
	userpb.RegisterUserServiceServer(grpcServer, userService)

	addr := fmt.Sprintf("%s:%d", config.Server.Host, config.Server.Port)
	lis, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("listen on %s: %w", addr, err)
	}

	sugaredLogger.Info("Starting chat service", zap.String("address", addr))
	go func() {
		if err := grpcServer.Serve(lis); err != nil {
			sugaredLogger.Error("Serve failed", zap.Error(err))
		}
	}()

	// Start metrics server if enabled
	if config.Metrics.Enabled {
		metricsAddr := fmt.Sprintf("%s:%d", config.Metrics.Host, config.Metrics.Port)
		mux := http.NewServeMux()
		mux.Handle("/metrics", promhttp.Handler())

		go func() {
			sugaredLogger.Info("Starting metrics server", zap.String("address", metricsAddr))
			if err := http.ListenAndServe(metricsAddr, mux); err != nil {
				sugaredLogger.Error("Metrics server failed", zap.Error(err))
			}
		}()
	}

	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)
	<-sigChan

	sugaredLogger.Info("Shutting down chat service...")
	grpcServer.GracefulStop()
	sugaredLogger.Info("Chat service stopped")

	return nil
}
