package main

import (
	"context"
	"fmt"
	"log"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/protobuf/types/known/emptypb"
)

func main() {
	// Connect to the chat service
	conn, err := grpc.Dial("localhost:50051", grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatalf("Failed to connect to chat service: %v", err)
	}
	defer conn.Close()

	// Create chat client
	client := chat.NewChatServiceClient(conn)

	// Create a new dialog
	fmt.Println("Creating a new dialog...")
	dialog, err := client.CreateDialog(context.Background(), &emptypb.Empty{})
	if err != nil {
		log.Fatalf("Failed to create dialog: %v", err)
	}
	fmt.Printf("Created dialog with ID: %s\n", dialog.GetDialogId())

	// Send a message
	fmt.Println("\nSending a message...")
	req := &chat.SendMessageRequest{
		DialogId:    dialog.GetDialogId(),
		Content:     "Hello, can you help me with a question about product pricing?",
		MessageType: message.MessageType_MESSAGE_TYPE_USER,
	}

	stream, err := client.SendMessage(context.Background(), req)
	if err != nil {
		log.Fatalf("Failed to send message: %v", err)
	}

	// Process the streaming response
	fmt.Println("Receiving response...")
	for {
		resp, err := stream.Recv()
		if err != nil {
			break
		}

		switch r := resp.GetResponse().(type) {
		case *chat.SendMessageResponse_CompleteMessage:
			fmt.Printf("Complete message: %s\n", r.CompleteMessage.GetContent())
		case *chat.SendMessageResponse_Chunk:
			fmt.Printf("Chunk: %s", r.Chunk)
		}
	}

	// List messages in the dialog
	fmt.Println("\nListing messages in dialog...")
	listReq := &chat.ListMessagesRequest{
		DialogId: dialog.GetDialogId(),
		PageSize: 10,
	}
	listResp, err := client.ListMessages(context.Background(), listReq)
	if err != nil {
		log.Fatalf("Failed to list messages: %v", err)
	}

	fmt.Printf("Found %d messages:\n", len(listResp.GetMessages()))
	for i, msg := range listResp.GetMessages() {
		msgType := "User"
		if msg.GetMessageType() == message.MessageType_MESSAGE_TYPE_ASSISTANT {
			msgType = "Assistant"
		}
		fmt.Printf("%d. [%s] %s\n", i+1, msgType, msg.GetContent())
	}

	// List all dialogs
	fmt.Println("\nListing all dialogs...")
	listDialogsReq := &chat.ListDialogsRequest{
		PageSize: 10,
	}
	listDialogsResp, err := client.ListDialogs(context.Background(), listDialogsReq)
	if err != nil {
		log.Fatalf("Failed to list dialogs: %v", err)
	}

	fmt.Printf("Found %d dialogs:\n", len(listDialogsResp.GetDialogs()))
	for i, d := range listDialogsResp.GetDialogs() {
		fmt.Printf("%d. Dialog ID: %s (Created: %v)\n", i+1, d.GetDialogId(), d.GetCreatedAt().AsTime())
	}

	fmt.Println("\nTest completed successfully!")
}
