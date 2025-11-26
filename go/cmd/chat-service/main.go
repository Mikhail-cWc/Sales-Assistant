package main

import (
	"fmt"
	"net"
	"os"
	"os/signal"
	"syscall"

	"sales-assistant/internal/database"
	"sales-assistant/internal/service/chat"

	pb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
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
	Database struct {
		Host           string `yaml:"host"`
		Port           int    `yaml:"port"`
		User           string `yaml:"user"`
		Password       string `yaml:"password"`
		Name           string `yaml:"name"`
		SSLMode        string `yaml:"ssl_mode"`
		MigrationsPath string `yaml:"migrations_path"`
	} `yaml:"database"`
	RAG struct {
		Address string `yaml:"address"`
	} `yaml:"rag"`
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

	return &config, nil
}

func main() {
	// Initialize logger
	logger, _ := zap.NewProduction()
	defer logger.Sync()

	rootCmd := &cobra.Command{
		Use:   "chat-service",
		Short: "Chat service for the Sales Assistant",
		Long:  "A gRPC chat service for the Sales Assistant application",
		RunE:  run,
	}

	// Add config file flag
	rootCmd.Flags().StringP("config", "c", "config/chat-service.yaml", "Path to config file")

	if err := rootCmd.Execute(); err != nil {
		logger.Fatal("Execute command", zap.Error(err))
	}
}

func run(cmd *cobra.Command, args []string) error {
	// Initialize logger
	logger, err := zap.NewProduction()
	if err != nil {
		return fmt.Errorf("create logger: %w", err)
	}
	defer logger.Sync()

	// Get config file path from flag
	configPath, err := cmd.Flags().GetString("config")
	if err != nil {
		return fmt.Errorf("get config flag: %w", err)
	}

	// Load configuration
	config, err := loadConfig(configPath)
	if err != nil {
		return fmt.Errorf("load config: %w", err)
	}

	// Setup database connection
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
	if err != nil {
		return fmt.Errorf("connect to database: %w", err)
	}
	defer db.Close()

	// Create chat service
	ragConfig := chat.RagConfig{
		Address: config.RAG.Address,
	}
	chatService := chat.NewService(db, ragConfig)

	// Create gRPC server
	grpcServer := grpc.NewServer()
	pb.RegisterChatServiceServer(grpcServer, chatService)

	// Listen on specified host and port
	addr := fmt.Sprintf("%s:%d", config.Server.Host, config.Server.Port)
	lis, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("listen on %s: %w", addr, err)
	}

	// Start server in a goroutine
	logger.Info("Starting chat service", zap.String("address", addr))
	go func() {
		if err := grpcServer.Serve(lis); err != nil {
			logger.Error("Serve failed", zap.Error(err))
		}
	}()

	// Wait for interrupt signal to gracefully shutdown the server
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)
	<-sigChan

	logger.Info("Shutting down chat service...")
	grpcServer.GracefulStop()
	logger.Info("Chat service stopped")

	return nil
}
