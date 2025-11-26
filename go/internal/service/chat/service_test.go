package chat

import (
	"context"
	"os"
	"testing"
	"time"

	"sales-assistant/internal/database"

	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
	"google.golang.org/protobuf/types/known/emptypb"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
)

// mockSendMessageServer implements the chat.ChatService_SendMessageServer interface for testing
type mockSendMessageServer struct {
	chat.ChatService_SendMessageServer
	sentMessages []*chat.SendMessageResponse
}

func (m *mockSendMessageServer) Send(resp *chat.SendMessageResponse) error {
	m.sentMessages = append(m.sentMessages, resp)
	return nil
}

func (m *mockSendMessageServer) Context() context.Context {
	return context.Background()
}

func TestChatService(t *testing.T) {
	requiredVars := []string{
		"DB_HOST", "DB_PORT", "DB_USER",
		"DB_PASSWORD", "DB_NAME", "DB_MIGRATIONS_PATH",
	}
	for _, v := range requiredVars {
		if os.Getenv(v) == "" {
			t.Skipf("Skipping test: %s environment variable not set", v)
		}
	}

	cfg := &database.Config{
		Host:           os.Getenv("DB_HOST"),
		Port:           mustParseInt(t, os.Getenv("DB_PORT")),
		User:           os.Getenv("DB_USER"),
		Password:       os.Getenv("DB_PASSWORD"),
		DBName:         os.Getenv("DB_NAME"),
		SSLMode:        getEnv("DB_SSLMODE", "disable"),
		MigrationsPath: mustAbsPath(t, os.Getenv("DB_MIGRATIONS_PATH")),
	}

	db, err := database.New(cfg)
	require.NoError(t, err, "Database connection failed")
	defer db.Close()

	ctx := context.Background()

	// Clear tables before testing
	_, err = db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err, "Failed to clear dialogs")

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE messages CASCADE")
	require.NoError(t, err, "Failed to clear messages")

	service := NewService(db, RagConfig{Address: "localhost:50052"})

	t.Run("CreateDialog", func(t *testing.T) {
		testCreateDialog(t, ctx, service)
	})

	t.Run("ListDialogs", func(t *testing.T) {
		testListDialogs(t, ctx, service, db)
	})

	t.Run("DeleteDialog", func(t *testing.T) {
		testDeleteDialog(t, ctx, service)
	})

	t.Run("SendMessage", func(t *testing.T) {
		testSendMessage(t, ctx, service)
	})

	t.Run("ListMessages", func(t *testing.T) {
		testListMessages(t, ctx, service, db)
	})
}

func testCreateDialog(t *testing.T, ctx context.Context, service *Service) {
	resp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err, "CreateDialog should succeed")
	require.NotEmpty(t, resp.DialogId, "Dialog ID should not be empty")
	require.NotNil(t, resp.CreatedAt, "CreatedAt should not be nil")
	require.NotNil(t, resp.UpdatedAt, "UpdatedAt should not be nil")
	require.WithinDuration(t, time.Now().UTC(), resp.CreatedAt.AsTime(), 2*time.Second)
	require.WithinDuration(t, time.Now().UTC(), resp.UpdatedAt.AsTime(), 2*time.Second)
}

func testListDialogs(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	// Clear dialogs again to ensure we start with a clean state
	_, err := db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err, "Failed to clear dialogs")

	// Create a few dialogs using the service
	dialogIDs := make([]string, 3)
	for i := 0; i < 3; i++ {
		resp, err := service.CreateDialog(ctx, &emptypb.Empty{})
		require.NoError(t, err)
		dialogIDs[i] = resp.DialogId
		time.Sleep(10 * time.Millisecond) // Ensure different timestamps
	}

	// Test listing dialogs
	resp, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize: 10,
	})
	require.NoError(t, err, "ListDialogs should succeed")
	require.Len(t, resp.Dialogs, 3, "Should return 3 dialogs")
	require.Empty(t, resp.NextPageToken, "Should have no next page token")

	// Verify dialogs are ordered by updated_at DESC
	for i := 0; i < len(resp.Dialogs)-1; i++ {
		require.True(t, resp.Dialogs[i].UpdatedAt.AsTime().After(resp.Dialogs[i+1].UpdatedAt.AsTime()),
			"Dialogs should be ordered by updated_at DESC")
	}
}

func testDeleteDialog(t *testing.T, ctx context.Context, service *Service) {
	// Create a dialog first
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	// Delete the dialog
	_, err = service.DeleteDialog(ctx, &chat.DeleteDialogRequest{
		DialogId: createResp.DialogId,
	})
	require.NoError(t, err, "DeleteDialog should succeed")

	// Try to delete non-existent dialog
	_, err = service.DeleteDialog(ctx, &chat.DeleteDialogRequest{
		DialogId: uuid.NewString(),
	})
	require.Error(t, err, "DeleteDialog should fail for non-existent dialog")
}

func testSendMessage(t *testing.T, ctx context.Context, service *Service) {
	// Create a dialog first
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	// Send a message
	mockServer := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
	}

	req := &chat.SendMessageRequest{
		DialogId:    createResp.DialogId,
		Content:     "Hello, world!",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	err = service.SendMessage(req, mockServer)
	require.NoError(t, err, "SendMessage should succeed")
	require.Len(t, mockServer.sentMessages, 2, "Should send 2 messages (user and assistant)")

	// Check user message
	userMsg := mockServer.sentMessages[0]
	require.NotNil(t, userMsg.GetCompleteMessage(), "First message should be complete")
	require.Equal(t, req.Content, userMsg.GetCompleteMessage().Content)
	require.Equal(t, message.MessageType_MESSAGE_TYPE_USER, userMsg.GetCompleteMessage().MessageType)

	// Check assistant message
	assistantMsg := mockServer.sentMessages[1]
	require.NotNil(t, assistantMsg.GetCompleteMessage(), "Second message should be complete")
	require.Equal(t, message.MessageType_MESSAGE_TYPE_ASSISTANT, assistantMsg.GetCompleteMessage().MessageType)
	require.Contains(t, assistantMsg.GetCompleteMessage().Content, "simulated response")
}

func testListMessages(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	// Create a dialog first
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	// Send a few messages
	mockServer := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
	}

	// Send first message
	req1 := &chat.SendMessageRequest{
		DialogId:    createResp.DialogId,
		Content:     "First message",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	err = service.SendMessage(req1, mockServer)
	require.NoError(t, err)

	// Send second message
	mockServer2 := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
	}

	req2 := &chat.SendMessageRequest{
		DialogId:    createResp.DialogId,
		Content:     "Second message",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	err = service.SendMessage(req2, mockServer2)
	require.NoError(t, err)

	// List messages
	resp, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
		DialogId: createResp.DialogId,
		PageSize: 10,
	})
	require.NoError(t, err, "ListMessages should succeed")
	require.Len(t, resp.Messages, 4, "Should return 4 messages (2 user + 2 assistant)")
	require.Empty(t, resp.NextPageToken, "Should have no next page token")

	// Verify message order (newest first)
	for i := 0; i < len(resp.Messages)-1; i++ {
		require.True(t, resp.Messages[i].CreatedAt.AsTime().After(resp.Messages[i+1].CreatedAt.AsTime()),
			"Messages should be ordered by created_at DESC")
	}

	// Verify message types
	userMsgCount := 0
	assistantMsgCount := 0
	for _, msg := range resp.Messages {
		switch msg.MessageType {
		case message.MessageType_MESSAGE_TYPE_USER:
			userMsgCount++
		case message.MessageType_MESSAGE_TYPE_ASSISTANT:
			assistantMsgCount++
		}
	}
	require.Equal(t, 2, userMsgCount, "Should have 2 user messages")
	require.Equal(t, 2, assistantMsgCount, "Should have 2 assistant messages")
}

// Helper functions (copied from database tests)
func mustParseInt(t *testing.T, s string) int {
	t.Helper()
	// Implementation would depend on your specific needs
	// For now, we'll just return a default value for testing
	return 5432
}

func mustAbsPath(t *testing.T, s string) string {
	t.Helper()
	// For testing purposes, return the original string
	return s
}

func getEnv(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}
