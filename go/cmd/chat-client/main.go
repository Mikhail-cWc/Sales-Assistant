package main

import (
	"bufio"
	"context"
	"fmt"
	"log"
	"os"
	"strings"
	"time"

	agentpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/agent"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
	"github.com/google/uuid"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/protobuf/types/known/emptypb"
)

func main() {
	conn, err := grpc.Dial("localhost:50051", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatalf("Failed to connect to chat service: %v", err)
	}
	defer conn.Close()

	client := chat.NewChatServiceClient(conn)

	fmt.Println("Chat Client - Available Commands:")
	fmt.Println("  /new - Create a new dialog")
	fmt.Println("  /list - List all dialogs")
	fmt.Println("  /switch <dialog_id> - Switch to a different dialog")
	fmt.Println("  /delete <dialog_id> - Delete a dialog")
	fmt.Println("  /messages - List messages in current dialog")
	fmt.Println("  /quit - Exit the client")
	fmt.Println()

	dialog, err := client.CreateDialog(context.Background(), &emptypb.Empty{})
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
				dialog, err := client.CreateDialog(context.Background(), &emptypb.Empty{})
				if err != nil {
					fmt.Printf("Error creating dialog: %v\n", err)
					continue
				}
				currentDialogID = dialog.GetDialogId()
				fmt.Printf("Created new dialog with ID: %s\n", currentDialogID)

			case input == "/list":
				listDialogs(client)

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
				listMessages(client, currentDialogID)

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
				deleteDialog(client, id)

			default:
				fmt.Println("Unknown command. Available commands: /new, /list, /switch, /delete, /messages, /quit")
			}
			continue
		}

		sendMessage(client, currentDialogID, input)
	}
}

func sendMessage(client chat.ChatServiceClient, dialogID, content string) {
	req := &chat.SendMessageRequest{
		DialogId:    dialogID,
		Content:     content,
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
	defer cancel()

	stream, err := client.SendMessage(ctx, req)
	if err != nil {
		fmt.Printf("Error sending message: %v\n", err)
		return
	}

	const (
		dimGray  = "\x1b[2;90m"
		reset    = "\x1b[0m"
		bold     = "\x1b[1m"
	)

	inThinking := false
	textStarted := false

	for {
		resp, err := stream.Recv()
		if err != nil {
			break
		}

		switch r := resp.GetResponse().(type) {
		case *chat.SendMessageResponse_Event:
			switch e := r.Event.GetEvent().(type) {
			case *agentpb.StreamEvent_Thinking:
				if !inThinking {
					fmt.Printf("%s╭─ thinking ────────────────────────%s\n", dimGray, reset)
					fmt.Print(dimGray)
					inThinking = true
				}
				fmt.Print(e.Thinking.GetContent())
			case *agentpb.StreamEvent_TextChunk:
				if inThinking {
					fmt.Printf("%s\n╰───────────────────────────────────%s\n\n", reset, reset)
					inThinking = false
				}
				if !textStarted {
					fmt.Printf("%sAssistant:%s ", bold, reset)
					textStarted = true
				}
				fmt.Print(e.TextChunk.GetContent())
			case *agentpb.StreamEvent_ToolStart:
				fmt.Printf("\n%s[%s: searching...]%s\n", dimGray, e.ToolStart.GetToolName(), reset)
			case *agentpb.StreamEvent_ToolEnd:
				if e.ToolEnd.GetSuccess() {
					fmt.Printf("%s[%s: done]%s\n", dimGray, e.ToolEnd.GetToolName(), reset)
				} else {
					fmt.Printf("%s[%s: error — %s]%s\n", dimGray, e.ToolEnd.GetToolName(), e.ToolEnd.GetErrorDetail(), reset)
				}
			case *agentpb.StreamEvent_Error:
				fmt.Printf("\n[Error: %s]\n", e.Error.GetMessage())
			case *agentpb.StreamEvent_Completion:
				// text was already streamed incrementally via TextChunk
			}
		case *chat.SendMessageResponse_CompleteMessage:
		}
	}
	if inThinking {
		fmt.Printf("%s\n╰───────────────────────────────────%s\n", reset, reset)
	}
	if !textStarted {
		fmt.Print("Assistant: ")
	}
	fmt.Println()
}

func listDialogs(client chat.ChatServiceClient) {
	req := &chat.ListDialogsRequest{
		PageSize: 10,
	}

	resp, err := client.ListDialogs(context.Background(), req)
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

func listMessages(client chat.ChatServiceClient, dialogID string) {
	req := &chat.ListMessagesRequest{
		DialogId: dialogID,
		PageSize: 20,
	}

	resp, err := client.ListMessages(context.Background(), req)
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

func deleteDialog(client chat.ChatServiceClient, dialogID string) {
	req := &chat.DeleteDialogRequest{
		DialogId: dialogID,
	}

	_, err := client.DeleteDialog(context.Background(), req)
	if err != nil {
		fmt.Printf("Error deleting dialog: %v\n", err)
		return
	}

	fmt.Printf("Successfully deleted dialog: %s\n", dialogID)
}
