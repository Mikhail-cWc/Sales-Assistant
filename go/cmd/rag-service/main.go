package main

import (
	"fmt"
	"net"
	"os"
	"os/signal"
	"syscall"

	"sales-assistant/internal/service/rag"

	pb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/rag"
	"github.com/spf13/cobra"
	"go.uber.org/zap"
	"google.golang.org/grpc"
)

func main() {
	// Initialize logger
	logger, _ := zap.NewProduction()
	defer logger.Sync()

	rootCmd := &cobra.Command{
		Use:   "rag-service",
		Short: "RAG service for the Sales Assistant",
		Long:  "A gRPC RAG service for the Sales Assistant application",
		RunE:  run,
	}

	// Add flags
	rootCmd.Flags().StringP("host", "", "localhost", "Host to bind the server to")
	rootCmd.Flags().IntP("port", "p", 50052, "Port to bind the server to")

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

	// Get flags
	host, err := cmd.Flags().GetString("host")
	if err != nil {
		return fmt.Errorf("get host flag: %w", err)
	}

	port, err := cmd.Flags().GetInt("port")
	if err != nil {
		return fmt.Errorf("get port flag: %w", err)
	}

	// Create RAG service
	ragService := rag.NewService()

	// Create gRPC server
	grpcServer := grpc.NewServer()
	pb.RegisterRAGServiceServer(grpcServer, ragService)

	// Listen on specified host and port
	addr := fmt.Sprintf("%s:%d", host, port)
	lis, err := net.Listen("tcp", addr)
	if err != nil {
		return fmt.Errorf("listen on %s: %w", addr, err)
	}

	// Start server in a goroutine
	logger.Info("Starting RAG service", zap.String("address", addr))
	go func() {
		if err := grpcServer.Serve(lis); err != nil {
			logger.Error("Serve failed", zap.Error(err))
		}
	}()

	// Wait for interrupt signal to gracefully shutdown the server
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)
	<-sigChan

	logger.Info("Shutting down RAG service...")
	grpcServer.GracefulStop()
	logger.Info("RAG service stopped")

	return nil
}
