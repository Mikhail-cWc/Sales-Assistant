package chat

import (
	"context"

	"sales-assistant/internal/database"
	"sales-assistant/internal/grpcutil"

	"go.uber.org/zap"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/types/known/emptypb"
	"google.golang.org/protobuf/types/known/timestamppb"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
	ragpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/rag"
)

const (
	defaultPageSize    = 10
	maxPageSize        = 100
	defaultContextSize = 10
	defaultTopK        = 5
)

type Service struct {
	chat.UnimplementedChatServiceServer
	db     *database.DB
	rag    grpcutil.GRPCConfig
	logger *zap.SugaredLogger
}

func NewService(db *database.DB, ragCfg grpcutil.GRPCConfig, logger *zap.SugaredLogger) *Service {
	return &Service{
		db:     db,
		rag:    ragCfg,
		logger: logger,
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

	messages, _, err := s.db.ListMessages(stream.Context(), req.GetDialogId(), defaultContextSize, "")
	if err != nil {
		s.logger.Errorw("failed to get context messages", "error", err)
		return status.Errorf(codes.Internal, "internal error")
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

	conn, err := grpcutil.NewGRPCConnection(s.rag)
	if err != nil {
		s.logger.Errorw("failed to connect to RAG service", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}
	defer conn.Close()

	ragClient := ragpb.NewRAGServiceClient(conn)

	ragReq := &ragpb.GenerateAnswerRequest{
		Query:     req.GetContent(),
		Context:   protoMessages,
		TopK:      defaultTopK,
		UserId:    "",
		SessionId: req.DialogId,
	}

	ragStream, err := ragClient.GenerateAnswer(stream.Context(), ragReq)
	if err != nil {
		s.logger.Errorw("failed to call RAG service", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}

	var assistantContent string
	for {
		ragResp, err := ragStream.Recv()
		if err != nil {
			break
		}

		switch resp := ragResp.GetResponse().(type) {
		case *ragpb.GenerateAnswerResponse_Chunk:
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
			if err := stream.Send(&chat.SendMessageResponse{
				Response: &chat.SendMessageResponse_RagMetadata{
					RagMetadata: resp.Metadata,
				},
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
