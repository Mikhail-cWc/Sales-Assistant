package main

import (
	"bufio"
	"context"
	"fmt"
	"log"
	"os"
	"strings"

	agentpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/agent"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/user"
	"github.com/google/uuid"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/metadata"
	"google.golang.org/protobuf/types/known/emptypb"
)

func main() {
	addr := os.Getenv("CHAT_SERVICE_ADDR")
	if addr == "" {
		addr = "localhost:50051"
	}

	conn, err := grpc.Dial(addr, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatalf("Failed to connect to chat service: %v", err)
	}
	defer conn.Close()

	// Authenticate user
	token, err := authenticateUser(conn)
	if err != nil {
		log.Fatalf("Authentication failed: %v", err)
	}

	// Create context with authorization
	authCtx := contextWithToken(context.Background(), token)

	client := chat.NewChatServiceClient(conn)

	fmt.Println("Chat Client - Available Commands:")
	fmt.Println("  /new - Create a new dialog")
	fmt.Println("  /list - List all dialogs")
	fmt.Println("  /switch <dialog_id> - Switch to a different dialog")
	fmt.Println("  /delete <dialog_id> - Delete a dialog")
	fmt.Println("  /messages - List messages in current dialog")
	fmt.Println("  /events <message_id> - Show events for a specific message")
	fmt.Println("  /quit - Exit the client")
	fmt.Println()

	dialog, err := client.CreateDialog(authCtx, &emptypb.Empty{})
	if err != nil {
		log.Fatalf("Failed to create initial dialog: %v", err)
	}
	fmt.Printf("Created new dialog with ID: %s\n", dialog.GetDialogId())
	fmt.Println()

	currentDialogID := dialog.GetDialogId()
	scanner := bufio.NewScanner(os.Stdin)

	for {
		fmt.Printf("[%s] > ", currentDialogID[:8])
		if !scanner.Scan() {
			break
		}

		input := strings.TrimSpace(scanner.Text())
		if input == "" {
			continue
		}

		if strings.HasPrefix(input, "/") {
			switch {
			case input == "/new":
				dialog, err := client.CreateDialog(authCtx, &emptypb.Empty{})
				if err != nil {
					fmt.Printf("Error creating dialog: %v\n", err)
					continue
				}
				currentDialogID = dialog.GetDialogId()
				fmt.Printf("Created new dialog with ID: %s\n", currentDialogID)

			case input == "/list":
				listDialogs(client, authCtx)

			case strings.HasPrefix(input, "/switch "):
				parts := strings.SplitN(input, " ", 2)
				if len(parts) < 2 {
					fmt.Println("Usage: /switch <dialog_id>")
					continue
				}
				id := strings.TrimSpace(parts[1])
				if !isValidUUID(id) {
					fmt.Println("Invalid dialog ID format")
					continue
				}
				currentDialogID = id
				fmt.Printf("Switched to dialog: %s\n", currentDialogID)

			case input == "/messages":
				listMessages(client, authCtx, currentDialogID)

			case strings.HasPrefix(input, "/events "):
				parts := strings.SplitN(input, " ", 2)
				if len(parts) < 2 {
					fmt.Println("Usage: /events <message_id>")
					continue
				}
				messageID := strings.TrimSpace(parts[1])
				if !isValidUUID(messageID) {
					fmt.Println("Invalid message ID format")
					continue
				}
				listMessageEvents(client, authCtx, messageID)

			case input == "/quit":
				fmt.Println("Goodbye!")
				return

			case strings.HasPrefix(input, "/delete "):
				parts := strings.SplitN(input, " ", 2)
				if len(parts) < 2 {
					fmt.Println("Usage: /delete <dialog_id>")
					continue
				}
				id := strings.TrimSpace(parts[1])
				if !isValidUUID(id) {
					fmt.Println("Invalid dialog ID format")
					continue
				}
				deleteDialog(client, authCtx, id)

			default:
				fmt.Println("Unknown command. Available commands: /new, /list, /switch, /delete, /messages, /events, /quit")
			}
			continue
		}

		sendMessage(client, authCtx, currentDialogID, input)
	}
}

func sendMessage(client chat.ChatServiceClient, ctx context.Context, dialogID, content string) {
	req := &chat.SendMessageRequest{
		DialogId:    dialogID,
		Content:     content,
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	stream, err := client.SendMessage(ctx, req)
	if err != nil {
		fmt.Printf("Error sending message: %v\n", err)
		return
	}

	const (
		dimGray = "\x1b[2;90m"
		reset   = "\x1b[0m"
		bold    = "\x1b[1m"
	)

	for {
		resp, err := stream.Recv()
		if err != nil {
			break
		}

		switch r := resp.GetResponse().(type) {
		case *chat.SendMessageResponse_Event:
			event := r.Event
			switch e := event.GetEvent().(type) {
			case *agentpb.StreamEvent_TextChunk:
				fmt.Print(e.TextChunk.GetContent())
			case *agentpb.StreamEvent_ToolStart:
				fmt.Printf("\n[Tool: %s starting...]\n", e.ToolStart.GetToolName())
			case *agentpb.StreamEvent_ToolEnd:
				if e.ToolEnd.GetSuccess() {
					fmt.Printf("[Tool: %s completed]\n", e.ToolEnd.GetToolName())
				} else {
					fmt.Printf("[Tool: %s failed: %s]\n", e.ToolEnd.GetToolName(), e.ToolEnd.GetErrorDetail())
				}
			case *agentpb.StreamEvent_Thinking:
				// Optionally display thinking content
			case *agentpb.StreamEvent_Error:
				fmt.Printf("\n[Error: %s - %s]\n", e.Error.GetCode(), e.Error.GetMessage())
			case *agentpb.StreamEvent_Completion:
				// Completion event contains full text and metadata
			}
		case *chat.SendMessageResponse_CompleteMessage:
			// Complete message received (user or assistant message saved)
		}
	}
	fmt.Println()
}

func listDialogs(client chat.ChatServiceClient, ctx context.Context) {
	req := &chat.ListDialogsRequest{
		PageSize: 10,
	}

	resp, err := client.ListDialogs(ctx, req)
	if err != nil {
		fmt.Printf("Error listing dialogs: %v\n", err)
		return
	}

	fmt.Printf("Found %d dialogs:\n", len(resp.GetDialogs()))
	for i, dialog := range resp.GetDialogs() {
		createdAt := dialog.GetCreatedAt().AsTime().Format("2006-01-02 15:04:05")
		fmt.Printf("%d. %s (Created: %s)\n", i+1, dialog.GetDialogId(), createdAt)
	}
	fmt.Println()
}

func listMessages(client chat.ChatServiceClient, ctx context.Context, dialogID string) {
	req := &chat.ListMessagesRequest{
		DialogId: dialogID,
		PageSize: 20,
	}

	resp, err := client.ListMessages(ctx, req)
	if err != nil {
		fmt.Printf("Error listing messages: %v\n", err)
		return
	}

	fmt.Printf("Found %d messages in dialog %s:\n", len(resp.GetMessages()), dialogID[:8])
	for i, msg := range resp.GetMessages() {
		createdAt := msg.GetCreatedAt().AsTime().Format("15:04:05")
		msgType := "User"
		if msg.GetMessageType() == message.MessageType_MESSAGE_TYPE_ASSISTANT {
			msgType = "Assistant"
		}
		fmt.Printf("%d. [%s][%s] %s\n", i+1, createdAt, msgType, msg.GetContent())
	}
	fmt.Println()
}

func isValidUUID(u string) bool {
	_, err := uuid.Parse(u)
	return err == nil
}

func deleteDialog(client chat.ChatServiceClient, ctx context.Context, dialogID string) {
	req := &chat.DeleteDialogRequest{
		DialogId: dialogID,
	}

	_, err := client.DeleteDialog(ctx, req)
	if err != nil {
		fmt.Printf("Error deleting dialog: %v\n", err)
		return
	}

	fmt.Printf("Successfully deleted dialog: %s\n", dialogID)
}

func listMessageEvents(client chat.ChatServiceClient, ctx context.Context, messageID string) {
	req := &chat.GetMessageEventsRequest{
		MessageId: messageID,
	}

	resp, err := client.GetMessageEvents(ctx, req)
	if err != nil {
		fmt.Printf("Error getting message events: %v\n", err)
		return
	}

	fmt.Printf("Found %d events for message %s:\n", len(resp.GetEvents()), messageID[:8])
	for i, event := range resp.GetEvents() {
		fmt.Printf("%d. ", i+1)
		switch e := event.GetEvent().(type) {
		case *agentpb.StreamEvent_TextChunk:
			fmt.Printf("[TextChunk] %s\n", e.TextChunk.GetContent())
		case *agentpb.StreamEvent_ToolStart:
			fmt.Printf("[ToolStart] Tool: %s, CallID: %s, Input: %s\n",
				e.ToolStart.GetToolName(), e.ToolStart.GetCallId(), e.ToolStart.GetRawInput())
		case *agentpb.StreamEvent_ToolEnd:
			status := "Success"
			if !e.ToolEnd.GetSuccess() {
				status = "Failed"
			}
			fmt.Printf("[ToolEnd] Tool: %s, CallID: %s, Status: %s\n",
				e.ToolEnd.GetToolName(), e.ToolEnd.GetCallId(), status)
		case *agentpb.StreamEvent_Thinking:
			fmt.Printf("[Thinking] %s\n", e.Thinking.GetContent())
		case *agentpb.StreamEvent_Error:
			fmt.Printf("[Error] Code: %s, Message: %s\n", e.Error.GetCode(), e.Error.GetMessage())
		case *agentpb.StreamEvent_Completion:
			metadata := e.Completion.GetMetadata()
			fmt.Printf("[Completion] FullText: %s, ToolCalls: %d, Latency: %dms, Sources: %v\n",
				e.Completion.GetFullText(), metadata.GetTotalToolCalls(), metadata.GetLatencyMs(), metadata.GetSourceUrls())
		}
	}
	fmt.Println()
}

// authenticateUser handles user registration or login
func authenticateUser(conn *grpc.ClientConn) (string, error) {
	userClient := user.NewUserServiceClient(conn)
	scanner := bufio.NewScanner(os.Stdin)

	fmt.Println("Welcome to Chat Client!")
	fmt.Println("1. Register")
	fmt.Println("2. Login")
	fmt.Print("Choose an option (1 or 2): ")

	if !scanner.Scan() {
		return "", fmt.Errorf("input error")
	}

	choice := strings.TrimSpace(scanner.Text())

	var username, password string
	fmt.Print("Username: ")
	if !scanner.Scan() {
		return "", fmt.Errorf("input error")
	}
	username = strings.TrimSpace(scanner.Text())

	fmt.Print("Password: ")
	if !scanner.Scan() {
		return "", fmt.Errorf("input error")
	}
	password = strings.TrimSpace(scanner.Text())

	ctx := context.Background()

	switch choice {
	case "1":
		// Register
		req := &user.RegisterRequest{
			Username: username,
			Password: password,
		}
		resp, err := userClient.Register(ctx, req)
		if err != nil {
			return "", fmt.Errorf("registration failed: %w", err)
		}
		fmt.Println("Registration successful!")
		return resp.GetToken(), nil

	case "2":
		// Login
		req := &user.LoginRequest{
			Username: username,
			Password: password,
		}
		resp, err := userClient.Login(ctx, req)
		if err != nil {
			return "", fmt.Errorf("login failed: %w", err)
		}
		fmt.Println("Login successful!")
		return resp.GetToken(), nil

	default:
		return "", fmt.Errorf("invalid choice")
	}
}

// contextWithToken adds authorization metadata to context
func contextWithToken(ctx context.Context, token string) context.Context {
	md := metadata.Pairs("authorization", "Bearer "+token)
	return metadata.NewOutgoingContext(ctx, md)
}
