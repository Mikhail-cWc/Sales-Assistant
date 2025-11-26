package chat

import (
	"context"
	"fmt"

	"sales-assistant/internal/database"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/protobuf/types/known/emptypb"
	"google.golang.org/protobuf/types/known/timestamppb"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
	ragpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/rag"
)

// RagConfig represents the RAG service configuration
type RagConfig struct {
	Address string
	// Add other gRPC options as needed
}

// Service implements the ChatService gRPC service
type Service struct {
	chat.UnimplementedChatServiceServer
	db  *database.DB
	rag RagConfig
}

// NewService creates a new chat service
func NewService(db *database.DB, ragCfg RagConfig) *Service {
	return &Service{
		db:  db,
		rag: ragCfg,
	}
}

// CreateDialog creates a new dialog
func (s *Service) CreateDialog(ctx context.Context, _ *emptypb.Empty) (*chat.Dialog, error) {
	dialog, err := s.db.CreateDialog(ctx)
	if err != nil {
		return nil, err
	}

	return &chat.Dialog{
		DialogId:  dialog.ID,
		CreatedAt: timestamppb.New(dialog.CreatedAt),
		UpdatedAt: timestamppb.New(dialog.UpdatedAt),
	}, nil
}

// ListDialogs lists all dialogs with pagination
func (s *Service) ListDialogs(ctx context.Context, req *chat.ListDialogsRequest) (*chat.ListDialogsResponse, error) {
	pageSize := int(req.GetPageSize())
	if pageSize <= 0 {
		pageSize = 10 // default page size
	}
	if pageSize > 100 {
		pageSize = 100 // max page size
	}

	dialogs, nextPageToken, err := s.db.ListDialogs(ctx, pageSize, req.GetPageToken())
	if err != nil {
		return nil, err
	}

	protoDialogs := make([]*chat.Dialog, 0, len(dialogs))
	for _, d := range dialogs {
		protoDialogs = append(protoDialogs, &chat.Dialog{
			DialogId:  d.ID,
			CreatedAt: timestamppb.New(d.CreatedAt),
			UpdatedAt: timestamppb.New(d.UpdatedAt),
		})
	}

	return &chat.ListDialogsResponse{
		Dialogs:       protoDialogs,
		NextPageToken: nextPageToken,
	}, nil
}

// DeleteDialog deletes a dialog by ID
func (s *Service) DeleteDialog(ctx context.Context, req *chat.DeleteDialogRequest) (*emptypb.Empty, error) {
	err := s.db.DeleteDialog(ctx, req.GetDialogId())
	if err != nil {
		return nil, err
	}

	return &emptypb.Empty{}, nil
}

// SendMessage sends a message and returns a streaming response
func (s *Service) SendMessage(req *chat.SendMessageRequest, stream chat.ChatService_SendMessageServer) error {
	// Convert protobuf message type to database message type
	var messageType string
	switch req.GetMessageType() {
	case message.MessageType_MESSAGE_TYPE_USER:
		messageType = database.UserMessageType
	case message.MessageType_MESSAGE_TYPE_ASSISTANT:
		messageType = database.AssistantMessageType
	default:
		messageType = database.UserMessageType // default to user message
	}

	// Create the user message in the database
	userMessage, err := s.db.CreateMessage(
		stream.Context(),
		req.GetDialogId(),
		req.GetContent(),
		messageType,
	)
	if err != nil {
		return err
	}

	// Convert to protobuf message
	protoUserMessage := &message.Message{
		MessageId:   userMessage.ID,
		DialogId:    userMessage.DialogID,
		Content:     userMessage.Content,
		MessageType: req.GetMessageType(),
		CreatedAt:   timestamppb.New(userMessage.CreatedAt),
	}

	// Send the complete user message
	if err := stream.Send(&chat.SendMessageResponse{
		Response: &chat.SendMessageResponse_CompleteMessage{
			CompleteMessage: protoUserMessage,
		},
	}); err != nil {
		return err
	}

	// Get context messages for RAG
	messages, _, err := s.db.ListMessages(stream.Context(), req.GetDialogId(), 10, "")
	if err != nil {
		return fmt.Errorf("get context messages: %w", err)
	}

	// Convert database messages to protobuf messages
	protoMessages := make([]*message.Message, 0, len(messages))
	for _, m := range messages {
		// Convert database message type to protobuf message type
		var msgType message.MessageType
		switch m.MessageType {
		case database.UserMessageType:
			msgType = message.MessageType_MESSAGE_TYPE_USER
		case database.AssistantMessageType:
			msgType = message.MessageType_MESSAGE_TYPE_ASSISTANT
		default:
			msgType = message.MessageType_MESSAGE_TYPE_UNSPECIFIED
		}

		protoMessages = append(protoMessages, &message.Message{
			MessageId:   m.ID,
			DialogId:    m.DialogID,
			Content:     m.Content,
			MessageType: msgType,
			CreatedAt:   timestamppb.New(m.CreatedAt),
		})
	}

	// Connect to RAG service
	conn, err := grpc.Dial(s.rag.Address, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		return fmt.Errorf("connect to RAG service: %w", err)
	}
	defer conn.Close()

	// Create RAG client
	ragClient := ragpb.NewRAGServiceClient(conn)

	// Prepare RAG request
	ragReq := &ragpb.GenerateAnswerRequest{
		Query:   req.GetContent(),
		Context: protoMessages,
		TopK:    5,
	}

	// Call RAG service
	ragStream, err := ragClient.GenerateAnswer(stream.Context(), ragReq)
	if err != nil {
		return fmt.Errorf("call RAG service: %w", err)
	}

	// Process RAG response stream
	var assistantContent string
	for {
		ragResp, err := ragStream.Recv()
		if err != nil {
			break
		}

		switch resp := ragResp.GetResponse().(type) {
		case *ragpb.GenerateAnswerResponse_Chunk:
			// Send chunk to client
			if err := stream.Send(&chat.SendMessageResponse{
				Response: &chat.SendMessageResponse_Chunk{
					Chunk: resp.Chunk,
				},
			}); err != nil {
				return err
			}
			assistantContent += resp.Chunk
		case *ragpb.GenerateAnswerResponse_CompleteAnswer:
			assistantContent = resp.CompleteAnswer
		case *ragpb.GenerateAnswerResponse_Metadata:
			// We could send metadata to the client if needed
			// For now, we'll just log it
		}
	}

	// Create the assistant message in the database
	assistantMessage, err := s.db.CreateMessage(
		stream.Context(),
		req.GetDialogId(),
		assistantContent,
		database.AssistantMessageType,
	)
	if err != nil {
		return err
	}

	// Convert to protobuf message
	protoAssistantMessage := &message.Message{
		MessageId:   assistantMessage.ID,
		DialogId:    assistantMessage.DialogID,
		Content:     assistantMessage.Content,
		MessageType: message.MessageType_MESSAGE_TYPE_ASSISTANT,
		CreatedAt:   timestamppb.New(assistantMessage.CreatedAt),
	}

	// Send the complete assistant message
	if err := stream.Send(&chat.SendMessageResponse{
		Response: &chat.SendMessageResponse_CompleteMessage{
			CompleteMessage: protoAssistantMessage,
		},
	}); err != nil {
		return err
	}

	return nil
}

// ListMessages lists messages for a dialog with pagination
func (s *Service) ListMessages(ctx context.Context, req *chat.ListMessagesRequest) (*chat.ListMessagesResponse, error) {
	pageSize := int(req.GetPageSize())
	if pageSize <= 0 {
		pageSize = 10 // default page size
	}
	if pageSize > 100 {
		pageSize = 100 // max page size
	}

	messages, nextPageToken, err := s.db.ListMessages(ctx, req.GetDialogId(), pageSize, req.GetPageToken())
	if err != nil {
		return nil, err
	}

	protoMessages := make([]*message.Message, 0, len(messages))
	for _, m := range messages {
		// Convert database message type to protobuf message type
		var messageType message.MessageType
		switch m.MessageType {
		case database.UserMessageType:
			messageType = message.MessageType_MESSAGE_TYPE_USER
		case database.AssistantMessageType:
			messageType = message.MessageType_MESSAGE_TYPE_ASSISTANT
		default:
			messageType = message.MessageType_MESSAGE_TYPE_UNSPECIFIED
		}

		protoMessages = append(protoMessages, &message.Message{
			MessageId:   m.ID,
			DialogId:    m.DialogID,
			Content:     m.Content,
			MessageType: messageType,
			CreatedAt:   timestamppb.New(m.CreatedAt),
		})
	}

	return &chat.ListMessagesResponse{
		Messages:      protoMessages,
		NextPageToken: nextPageToken,
	}, nil
}
