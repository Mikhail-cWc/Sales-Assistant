package chat

import (
	"context"
	"fmt"
	"net"
	"os"
	"strconv"
	"testing"
	"time"

	"sales-assistant/internal/database"
	"sales-assistant/internal/grpcutil"

	"github.com/golang-jwt/jwt/v5"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
	"go.uber.org/zap"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/types/known/emptypb"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
)

type mockSendMessageServer struct {
	chat.ChatService_SendMessageServer
	sentMessages []*chat.SendMessageResponse
	ctx          context.Context
}

func (m *mockSendMessageServer) Send(resp *chat.SendMessageResponse) error {
	m.sentMessages = append(m.sentMessages, resp)
	return nil
}

func (m *mockSendMessageServer) Context() context.Context {
	return m.ctx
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

	port, err := strconv.Atoi(os.Getenv("DB_PORT"))
	require.NoError(t, err)

	cfg := &database.Config{
		Host:           os.Getenv("DB_HOST"),
		Port:           port,
		User:           os.Getenv("DB_USER"),
		Password:       os.Getenv("DB_PASSWORD"),
		DBName:         os.Getenv("DB_NAME"),
		SSLMode:        getEnv("DB_SSLMODE", "disable"),
		MigrationsPath: mustAbsPath(t, os.Getenv("DB_MIGRATIONS_PATH")),
	}

	db, err := database.New(cfg)
	require.NoError(t, err)
	defer db.Close()

	ctx := context.Background()

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err)

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE messages CASCADE")
	require.NoError(t, err)

	mockAgentAddr := getEnv("CHAT_TEST_AGENT_ADDRESS", "127.0.0.1:50053")

	// Start mock agent server
	mockAgentServer, err := StartMockAgentServer(ctx, mockAgentAddr)
	require.NoError(t, err)
	defer mockAgentServer.Stop()

	logger := zap.NewNop().Sugar()
	auth := NewAuthConfig("test-secret-key")

	service := NewService(db, grpcutil.GRPCConfig{Address: mockAgentAddr}, logger, 0, auth)

	t.Run("CreateDialog", func(t *testing.T) {
		testCreateDialog(t, ctx, service)
	})

	t.Run("ListDialogs", func(t *testing.T) {
		testListDialogs(t, ctx, service, db)
	})

	t.Run("ListDialogsWithPagination", func(t *testing.T) {
		testListDialogsWithPagination(t, ctx, service, db)
	})

	t.Run("DeleteDialog", func(t *testing.T) {
		testDeleteDialog(t, ctx, service)
	})

	if conn, err := net.DialTimeout("tcp", mockAgentAddr, 2*time.Second); err != nil {
		t.Logf("Skipping agent-dependent tests: mock agent service not available at %s", mockAgentAddr)
	} else {
		conn.Close()
		t.Run("SendMessage", func(t *testing.T) {
			testSendMessage(t, ctx, service)
		})

		t.Run("ListMessages", func(t *testing.T) {
			testListMessages(t, ctx, service, db)
		})

		t.Run("ListMessagesWithPagination", func(t *testing.T) {
			testListMessagesWithPagination(t, ctx, service, db)
		})

		t.Run("UnauthorizedAccess", func(t *testing.T) {
			testUnauthorizedAccess(t, ctx, service)
		})

		t.Run("UserIsolation", func(t *testing.T) {
			testUserIsolation(t, ctx, service, db)
		})
	}
}

func testCreateDialog(t *testing.T, ctx context.Context, service *Service) {
	ctx = createAuthContext(ctx, "test-user-1")
	resp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)
	require.NotEmpty(t, resp.DialogId)
	require.NotNil(t, resp.CreatedAt)
	require.NotNil(t, resp.UpdatedAt)
	require.WithinDuration(t, time.Now().UTC(), resp.CreatedAt.AsTime(), 2*time.Second)
	require.WithinDuration(t, time.Now().UTC(), resp.UpdatedAt.AsTime(), 2*time.Second)
}

func testListDialogs(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	_, err := db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err, "Failed to clear dialogs")

	ctx = createAuthContext(ctx, "test-user-1")
	dialogIDs := make([]string, 3)
	for i := 0; i < 3; i++ {
		resp, err := service.CreateDialog(ctx, &emptypb.Empty{})
		require.NoError(t, err)
		dialogIDs[i] = resp.DialogId
		time.Sleep(10 * time.Millisecond)
	}

	resp, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize: 10,
	})
	require.NoError(t, err)
	require.Len(t, resp.Dialogs, 3)
	require.Empty(t, resp.NextPageToken)

	for i := 0; i < len(resp.Dialogs)-1; i++ {
		require.True(t, resp.Dialogs[i].UpdatedAt.AsTime().After(resp.Dialogs[i+1].UpdatedAt.AsTime()),
			"Dialogs should be ordered by updated_at DESC")
	}
}

func testListDialogsWithPagination(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	_, err := db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err, "Failed to clear dialogs")

	ctx = createAuthContext(ctx, "test-user-1")
	dialogIDs := make([]string, 15)
	for i := 0; i < 15; i++ {
		resp, err := service.CreateDialog(ctx, &emptypb.Empty{})
		require.NoError(t, err)
		dialogIDs[i] = resp.DialogId
		time.Sleep(10 * time.Millisecond)
	}

	countResp, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize: 20,
	})
	require.NoError(t, err)
	require.Len(t, countResp.Dialogs, 15)

	resp1, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize: 5,
	})
	require.NoError(t, err)
	require.Len(t, resp1.Dialogs, 5)
	require.NotEmpty(t, resp1.NextPageToken)

	resp2, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize:  5,
		PageToken: resp1.NextPageToken,
	})
	require.NoError(t, err)
	require.Len(t, resp2.Dialogs, 5)
	require.NotEmpty(t, resp2.NextPageToken)

	resp3, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize:  5,
		PageToken: resp2.NextPageToken,
	})
	require.NoError(t, err)
	if resp3.NextPageToken != "" {
		resp4, err := service.ListDialogs(ctx, &chat.ListDialogsRequest{
			PageSize:  5,
			PageToken: resp3.NextPageToken,
		})
		require.NoError(t, err)
		if len(resp4.Dialogs) == 0 {
		}
	}

	dialogIDMap := make(map[string]bool)
	for _, dialog := range resp1.Dialogs {
		dialogIDMap[dialog.DialogId] = true
	}
	for _, dialog := range resp2.Dialogs {
		require.False(t, dialogIDMap[dialog.DialogId])
		dialogIDMap[dialog.DialogId] = true
	}
	for _, dialog := range resp3.Dialogs {
		require.False(t, dialogIDMap[dialog.DialogId])
		dialogIDMap[dialog.DialogId] = true
	}

	for i := 0; i < len(resp1.Dialogs)-1; i++ {
		require.True(t, resp1.Dialogs[i].UpdatedAt.AsTime().After(resp1.Dialogs[i+1].UpdatedAt.AsTime()))
	}
	for i := 0; i < len(resp2.Dialogs)-1; i++ {
		require.True(t, resp2.Dialogs[i].UpdatedAt.AsTime().After(resp2.Dialogs[i+1].UpdatedAt.AsTime()))
	}
	for i := 0; i < len(resp3.Dialogs)-1; i++ {
		require.True(t, resp3.Dialogs[i].UpdatedAt.AsTime().After(resp3.Dialogs[i+1].UpdatedAt.AsTime()))
	}

	require.True(t, resp1.Dialogs[4].UpdatedAt.AsTime().After(resp2.Dialogs[0].UpdatedAt.AsTime()))
	require.True(t, resp2.Dialogs[4].UpdatedAt.AsTime().After(resp3.Dialogs[0].UpdatedAt.AsTime()))
}

func testDeleteDialog(t *testing.T, ctx context.Context, service *Service) {
	ctx = createAuthContext(ctx, "test-user-1")
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	_, err = service.DeleteDialog(ctx, &chat.DeleteDialogRequest{
		DialogId: createResp.DialogId,
	})
	require.NoError(t, err)

	_, err = service.DeleteDialog(ctx, &chat.DeleteDialogRequest{
		DialogId: uuid.NewString(),
	})
	require.Error(t, err)
}

func testSendMessage(t *testing.T, ctx context.Context, service *Service) {
	ctx = createAuthContext(ctx, "test-user-1")
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	mockServer := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
		ctx:          ctx,
	}

	req := &chat.SendMessageRequest{
		DialogId:    createResp.DialogId,
		Content:     "Hello, world!",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	err = service.SendMessage(req, mockServer)
	require.NoError(t, err)

	completeMessageCount := 0
	for _, msg := range mockServer.sentMessages {
		if msg.GetCompleteMessage() != nil {
			completeMessageCount++
		}
	}
	require.Equal(t, 2, completeMessageCount)

	var userMsg *chat.SendMessageResponse
	for _, msg := range mockServer.sentMessages {
		if msg.GetCompleteMessage() != nil && msg.GetCompleteMessage().MessageType == message.MessageType_MESSAGE_TYPE_USER {
			userMsg = msg
			break
		}
	}
	require.NotNil(t, userMsg)
	require.Equal(t, req.Content, userMsg.GetCompleteMessage().Content)

	var assistantMsg *chat.SendMessageResponse
	for _, msg := range mockServer.sentMessages {
		if msg.GetCompleteMessage() != nil && msg.GetCompleteMessage().MessageType == message.MessageType_MESSAGE_TYPE_ASSISTANT {
			assistantMsg = msg
			break
		}
	}
	require.NotNil(t, assistantMsg)
	require.NotEmpty(t, assistantMsg.GetCompleteMessage().Content)
}

func testListMessages(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	ctx = createAuthContext(ctx, "test-user-1")
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	mockServer := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
		ctx:          ctx,
	}

	req1 := &chat.SendMessageRequest{
		DialogId:    createResp.DialogId,
		Content:     "First message",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	err = service.SendMessage(req1, mockServer)
	require.NoError(t, err)

	mockServer2 := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
		ctx:          ctx,
	}

	req2 := &chat.SendMessageRequest{
		DialogId:    createResp.DialogId,
		Content:     "Second message",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	err = service.SendMessage(req2, mockServer2)
	require.NoError(t, err)

	resp, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
		DialogId: createResp.DialogId,
		PageSize: 10,
	})
	require.NoError(t, err)
	require.Len(t, resp.Messages, 4)
	require.Empty(t, resp.NextPageToken)

	for i := 0; i < len(resp.Messages)-1; i++ {
		require.True(t, resp.Messages[i].CreatedAt.AsTime().After(resp.Messages[i+1].CreatedAt.AsTime()),
			"Messages should be ordered by created_at DESC")
	}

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
	require.Equal(t, 2, userMsgCount)
	require.Equal(t, 2, assistantMsgCount)
}

func testListMessagesWithPagination(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	_, err := db.ExecContext(ctx, "TRUNCATE TABLE messages CASCADE")
	require.NoError(t, err)

	ctx = createAuthContext(ctx, "test-user-1")
	createResp, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.NoError(t, err)

	for i := 0; i < 12; i++ {
		mockServer := &mockSendMessageServer{
			sentMessages: make([]*chat.SendMessageResponse, 0),
			ctx:          ctx,
		}

		req := &chat.SendMessageRequest{
			DialogId:    createResp.DialogId,
			Content:     fmt.Sprintf("Message %d", i),
			MessageType: message.MessageType_MESSAGE_TYPE_USER,
		}

		err = service.SendMessage(req, mockServer)
		require.NoError(t, err)
		time.Sleep(5 * time.Millisecond)
	}

	resp1, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
		DialogId: createResp.DialogId,
		PageSize: 5,
	})
	require.NoError(t, err)
	require.Len(t, resp1.Messages, 5)
	require.NotEmpty(t, resp1.NextPageToken)

	resp2, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
		DialogId:  createResp.DialogId,
		PageSize:  5,
		PageToken: resp1.NextPageToken,
	})
	require.NoError(t, err)
	require.Len(t, resp2.Messages, 5)
	require.NotEmpty(t, resp2.NextPageToken)

	resp3, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
		DialogId:  createResp.DialogId,
		PageSize:  5,
		PageToken: resp2.NextPageToken,
	})
	require.NoError(t, err)
	if resp3.NextPageToken != "" {
		resp4, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
			DialogId:  createResp.DialogId,
			PageSize:  5,
			PageToken: resp3.NextPageToken,
		})
		require.NoError(t, err)
		if len(resp4.Messages) == 0 {
		}
	}

	messageIDMap := make(map[string]bool)
	for _, msg := range resp1.Messages {
		messageIDMap[msg.MessageId] = true
	}
	for _, msg := range resp2.Messages {
		require.False(t, messageIDMap[msg.MessageId])
		messageIDMap[msg.MessageId] = true
	}
	for _, msg := range resp3.Messages {
		require.False(t, messageIDMap[msg.MessageId])
		messageIDMap[msg.MessageId] = true
	}

	for i := 0; i < len(resp1.Messages)-1; i++ {
		require.True(t, resp1.Messages[i].CreatedAt.AsTime().After(resp1.Messages[i+1].CreatedAt.AsTime()))
	}
	for i := 0; i < len(resp2.Messages)-1; i++ {
		require.True(t, resp2.Messages[i].CreatedAt.AsTime().After(resp2.Messages[i+1].CreatedAt.AsTime()))
	}
	for i := 0; i < len(resp3.Messages)-1; i++ {
		require.True(t, resp3.Messages[i].CreatedAt.AsTime().After(resp3.Messages[i+1].CreatedAt.AsTime()))
	}

	if resp3.NextPageToken != "" {
		resp4, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
			DialogId:  createResp.DialogId,
			PageSize:  5,
			PageToken: resp3.NextPageToken,
		})
		require.NoError(t, err)
		if resp4.NextPageToken != "" {
			resp5, err := service.ListMessages(ctx, &chat.ListMessagesRequest{
				DialogId:  createResp.DialogId,
				PageSize:  5,
				PageToken: resp4.NextPageToken,
			})
			require.NoError(t, err)
			if len(resp5.Messages) == 0 {
			}
		}
	}

	require.True(t, resp1.Messages[4].CreatedAt.AsTime().After(resp2.Messages[0].CreatedAt.AsTime()))
	require.True(t, resp2.Messages[4].CreatedAt.AsTime().After(resp3.Messages[0].CreatedAt.AsTime()))
}

func mustAbsPath(t *testing.T, s string) string {
	t.Helper()
	return s
}

func getEnv(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}

// createAuthContext creates a context with a valid JWT token for the given user ID
func createAuthContext(ctx context.Context, userID string) context.Context {
	secret := "test-secret-key"
	token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
		"user_id": userID,
		"exp":     time.Now().Add(time.Hour).Unix(),
	})
	tokenString, err := token.SignedString([]byte(secret))
	if err != nil {
		panic(err)
	}
	return WithAuthorizationHeader(ctx, tokenString)
}

func testUnauthorizedAccess(t *testing.T, ctx context.Context, service *Service) {
	// Test CreateDialog without authorization header
	_, err := service.CreateDialog(ctx, &emptypb.Empty{})
	require.Error(t, err)
	require.Equal(t, codes.Unauthenticated, status.Code(err))

	// Test ListDialogs without authorization header
	_, err = service.ListDialogs(ctx, &chat.ListDialogsRequest{
		PageSize: 10,
	})
	require.Error(t, err)
	require.Equal(t, codes.Unauthenticated, status.Code(err))

	// Test DeleteDialog without authorization header
	_, err = service.DeleteDialog(ctx, &chat.DeleteDialogRequest{
		DialogId: uuid.NewString(),
	})
	require.Error(t, err)
	require.Equal(t, codes.Unauthenticated, status.Code(err))

	// Test SendMessage without authorization header
	mockServer := &mockSendMessageServer{
		sentMessages: make([]*chat.SendMessageResponse, 0),
		ctx:          ctx,
	}
	req := &chat.SendMessageRequest{
		DialogId:    uuid.NewString(),
		Content:     "Hello",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}
	err = service.SendMessage(req, mockServer)
	require.Error(t, err)
	require.Equal(t, codes.Unauthenticated, status.Code(err))
}

func testUserIsolation(t *testing.T, ctx context.Context, service *Service, db *database.DB) {
	_, err := db.ExecContext(ctx, "TRUNCATE TABLE dialogs CASCADE")
	require.NoError(t, err, "Failed to clear dialogs")

	// Create dialog for user1
	ctx1 := createAuthContext(ctx, "user-1")
	dialog1, err := service.CreateDialog(ctx1, &emptypb.Empty{})
	require.NoError(t, err)

	// Create dialog for user2
	ctx2 := createAuthContext(ctx, "user-2")
	dialog2, err := service.CreateDialog(ctx2, &emptypb.Empty{})
	require.NoError(t, err)

	// User1 should only see their own dialog
	resp1, err := service.ListDialogs(ctx1, &chat.ListDialogsRequest{
		PageSize: 10,
	})
	require.NoError(t, err)
	require.Len(t, resp1.Dialogs, 1)
	require.Equal(t, dialog1.DialogId, resp1.Dialogs[0].DialogId)

	// User2 should only see their own dialog
	resp2, err := service.ListDialogs(ctx2, &chat.ListDialogsRequest{
		PageSize: 10,
	})
	require.NoError(t, err)
	require.Len(t, resp2.Dialogs, 1)
	require.Equal(t, dialog2.DialogId, resp2.Dialogs[0].DialogId)

	// User1 should not be able to delete user2's dialog
	_, err = service.DeleteDialog(ctx1, &chat.DeleteDialogRequest{
		DialogId: dialog2.DialogId,
	})
	require.Error(t, err)

	// User2 should be able to delete their own dialog
	_, err = service.DeleteDialog(ctx2, &chat.DeleteDialogRequest{
		DialogId: dialog2.DialogId,
	})
	require.NoError(t, err)

	// Verify user2's dialog is deleted
	resp2After, err := service.ListDialogs(ctx2, &chat.ListDialogsRequest{
		PageSize: 10,
	})
	require.NoError(t, err)
	require.Len(t, resp2After.Dialogs, 0)
}
