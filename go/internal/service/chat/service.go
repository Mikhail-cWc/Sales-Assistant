package chat

import (
	"context"
	"fmt"
	"io"

	"sales-assistant/internal/database"
	"sales-assistant/internal/grpcutil"

	"go.uber.org/zap"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/types/known/emptypb"
	"google.golang.org/protobuf/types/known/timestamppb"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
	agentpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/agent"
)

const (
	defaultPageSize    = 10
	maxPageSize        = 100
	defaultContextSize = 10
	defaultTopK        = 5
)

type Service struct {
	chat.UnimplementedChatServiceServer
	db          *database.DB
	agent       grpcutil.GRPCConfig
	logger      *zap.SugaredLogger
	contextSize int
}

func NewService(db *database.DB, agentCfg grpcutil.GRPCConfig, logger *zap.SugaredLogger, contextSize int) *Service {
	if contextSize <= 0 {
		contextSize = defaultContextSize
	}
	return &Service{
		db:          db,
		agent:       agentCfg,
		logger:      logger,
		contextSize: contextSize,
	}
}

func (s *Service) CreateDialog(ctx context.Context, _ *emptypb.Empty) (*chat.Dialog, error) {
	dialog, err := s.db.CreateDialog(ctx)
	if err != nil {
		s.logger.Errorw("failed to create dialog", "error", err)
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	return &chat.Dialog{
		DialogId:  dialog.ID,
		CreatedAt: timestamppb.New(dialog.CreatedAt),
		UpdatedAt: timestamppb.New(dialog.UpdatedAt),
	}, nil
}

func (s *Service) ListDialogs(ctx context.Context, req *chat.ListDialogsRequest) (*chat.ListDialogsResponse, error) {
	pageSize := int(req.GetPageSize())
	if pageSize <= 0 {
		pageSize = defaultPageSize
	}
	if pageSize > maxPageSize {
		pageSize = maxPageSize
	}

	dialogs, nextPageToken, err := s.db.ListDialogs(ctx, pageSize, req.GetPageToken())
	if err != nil {
		s.logger.Errorw("failed to list dialogs", "error", err)
		return nil, status.Errorf(codes.Internal, "internal error")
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

func (s *Service) DeleteDialog(ctx context.Context, req *chat.DeleteDialogRequest) (*emptypb.Empty, error) {
	err := s.db.DeleteDialog(ctx, req.GetDialogId())
	if err != nil {
		s.logger.Errorw("failed to delete dialog", "error", err)
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	return &emptypb.Empty{}, nil
}

func (s *Service) SendMessage(req *chat.SendMessageRequest, stream chat.ChatService_SendMessageServer) error {
	var messageType string
	switch req.GetMessageType() {
	case message.MessageType_MESSAGE_TYPE_USER:
		messageType = database.UserMessageType
	case message.MessageType_MESSAGE_TYPE_ASSISTANT:
		messageType = database.AssistantMessageType
	default:
		messageType = database.UserMessageType
	}

	userMessage, err := s.db.CreateMessage(
		stream.Context(),
		req.GetDialogId(),
		req.GetContent(),
		messageType,
	)
	if err != nil {
		s.logger.Errorw("failed to create user message", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}

	protoUserMessage := &message.Message{
		MessageId:   userMessage.ID,
		DialogId:    userMessage.DialogID,
		Content:     userMessage.Content,
		MessageType: req.GetMessageType(),
		CreatedAt:   timestamppb.New(userMessage.CreatedAt),
	}

	if err := stream.Send(&chat.SendMessageResponse{
		Response: &chat.SendMessageResponse_CompleteMessage{
			CompleteMessage: protoUserMessage,
		},
	}); err != nil {
		return err
	}

	// Fetch contextSize+1 because the current user message is already in DB
	// and will be sent separately as query
	messages, _, err := s.db.ListMessages(stream.Context(), req.GetDialogId(), s.contextSize+1, "")
	if err != nil {
		s.logger.Errorw("failed to get context messages", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}

	// DB returns newest first (DESC) — skip the first element (current user message)
	// and reverse the rest to chronological order
	if len(messages) > 0 {
		messages = messages[1:]
	}
	for i, j := 0, len(messages)-1; i < j; i, j = i+1, j-1 {
		messages[i], messages[j] = messages[j], messages[i]
	}

	protoMessages := make([]*message.Message, 0, len(messages))
	for _, m := range messages {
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

	conn, err := grpcutil.NewGRPCConnection(s.agent)
	if err != nil {
		s.logger.Errorw("failed to connect to agent service", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}
	defer conn.Close()

	agentClient := agentpb.NewAgentServiceClient(conn)

	agentReq := &agentpb.GenerateAnswerRequest{
		Query:     req.GetContent(),
		Context:   protoMessages,
		TopK:      defaultTopK,
		UserId:    buildTestUserID(req.GetDialogId()),
		SessionId: req.DialogId,
	}

	agentStream, err := agentClient.GenerateAnswer(stream.Context(), agentReq)
	if err != nil {
		s.logger.Errorw("failed to call agent service", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}

	var assistantContent string
	for {
		agentResp, err := agentStream.Recv()
		if err == io.EOF {
			break
		}
		if err != nil {
			s.logger.Errorw("agent stream recv error", "error", err)
			return status.Errorf(codes.Internal, "internal error")
		}

		ev := agentResp.GetEvent()
		if ev == nil {
			continue
		}
		switch e := ev.GetEvent().(type) {
		case *agentpb.StreamEvent_Error:
			s.logger.Warnw("agent stream error",
				"code", e.Error.GetCode(),
				"message", e.Error.GetMessage(),
			)
		case *agentpb.StreamEvent_Completion:
			assistantContent = e.Completion.GetFullText()
		default:
			// Forward all other events (text, tool_start, tool_end, thinking, etc.) to the client
			if err := stream.Send(&chat.SendMessageResponse{
				Response: &chat.SendMessageResponse_Event{Event: ev},
			}); err != nil {
				return err
			}
		}
	}

	assistantMessage, err := s.db.CreateMessage(
		stream.Context(),
		req.GetDialogId(),
		assistantContent,
		database.AssistantMessageType,
	)
	if err != nil {
		s.logger.Errorw("failed to create assistant message", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}

	protoAssistantMessage := &message.Message{
		MessageId:   assistantMessage.ID,
		DialogId:    assistantMessage.DialogID,
		Content:     assistantMessage.Content,
		MessageType: message.MessageType_MESSAGE_TYPE_ASSISTANT,
		CreatedAt:   timestamppb.New(assistantMessage.CreatedAt),
	}

	if err := stream.Send(&chat.SendMessageResponse{
		Response: &chat.SendMessageResponse_CompleteMessage{
			CompleteMessage: protoAssistantMessage,
		},
	}); err != nil {
		return err
	}

	return nil
}

func buildTestUserID(dialogID string) string {
	if dialogID == "" {
		return "test-anonymous-user"
	}
	return fmt.Sprintf("test-%s", dialogID)
}

func (s *Service) ListMessages(ctx context.Context, req *chat.ListMessagesRequest) (*chat.ListMessagesResponse, error) {
	pageSize := int(req.GetPageSize())
	if pageSize <= 0 {
		pageSize = defaultPageSize
	}
	if pageSize > maxPageSize {
		pageSize = maxPageSize
	}

	messages, nextPageToken, err := s.db.ListMessages(ctx, req.GetDialogId(), pageSize, req.GetPageToken())
	if err != nil {
		s.logger.Errorw("failed to list messages", "error", err)
		return nil, status.Errorf(codes.Internal, "internal error")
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
