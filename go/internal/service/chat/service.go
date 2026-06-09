package chat

import (
	"context"
	"io"
	"time"

	"sales-assistant/internal/database"
	"sales-assistant/internal/grpcutil"
	"sales-assistant/internal/metrics"

	"go.uber.org/zap"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/emptypb"
	"google.golang.org/protobuf/types/known/timestamppb"

	agentpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/agent"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/chat"
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/message"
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
	auth        *AuthConfig
}

func NewService(db *database.DB, agentCfg grpcutil.GRPCConfig, logger *zap.SugaredLogger, contextSize int, auth *AuthConfig) *Service {
	if contextSize <= 0 {
		contextSize = defaultContextSize
	}
	return &Service{
		db:          db,
		agent:       agentCfg,
		logger:      logger,
		contextSize: contextSize,
		auth:        auth,
	}
}

func (s *Service) CreateDialog(ctx context.Context, _ *emptypb.Empty) (*chat.Dialog, error) {
	startTime := time.Now()
	methodName := "CreateDialog"

	defer func() {
		duration := time.Since(startTime).Seconds()
		metrics.RequestDuration.WithLabelValues(methodName).Observe(duration)
	}()

	userID, err := GetUserIDFromContext(ctx, s.auth)
	if err != nil {
		metrics.AuthAttemptsTotal.WithLabelValues("failed").Inc()
		metrics.RequestsTotal.WithLabelValues(methodName, "unauthenticated").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "authentication").Inc()
		return nil, err
	}

	metrics.AuthAttemptsTotal.WithLabelValues("success").Inc()

	dialog, err := s.db.CreateDialog(ctx, userID)
	if err != nil {
		s.logger.Errorw("failed to create dialog", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	metrics.DialogsCreated.Inc()
	metrics.ActiveDialogs.Inc()
	metrics.RequestsTotal.WithLabelValues(methodName, "success").Inc()

	return &chat.Dialog{
		DialogId:  dialog.ID,
		CreatedAt: timestamppb.New(dialog.CreatedAt),
		UpdatedAt: timestamppb.New(dialog.UpdatedAt),
	}, nil
}

func (s *Service) ListDialogs(ctx context.Context, req *chat.ListDialogsRequest) (*chat.ListDialogsResponse, error) {
	userID, err := GetUserIDFromContext(ctx, s.auth)
	if err != nil {
		return nil, err
	}

	pageSize := int(req.GetPageSize())
	if pageSize <= 0 {
		pageSize = defaultPageSize
	}
	if pageSize > maxPageSize {
		pageSize = maxPageSize
	}

	dialogs, nextPageToken, err := s.db.ListDialogs(ctx, userID, pageSize, req.GetPageToken())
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
	startTime := time.Now()
	methodName := "DeleteDialog"

	defer func() {
		duration := time.Since(startTime).Seconds()
		metrics.RequestDuration.WithLabelValues(methodName).Observe(duration)
	}()

	userID, err := GetUserIDFromContext(ctx, s.auth)
	if err != nil {
		metrics.AuthAttemptsTotal.WithLabelValues("failed").Inc()
		metrics.RequestsTotal.WithLabelValues(methodName, "unauthenticated").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "authentication").Inc()
		return nil, err
	}

	metrics.AuthAttemptsTotal.WithLabelValues("success").Inc()

	err = s.db.DeleteDialog(ctx, userID, req.GetDialogId())
	if err != nil {
		s.logger.Errorw("failed to delete dialog", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	metrics.DialogsDeleted.Inc()
	metrics.ActiveDialogs.Dec()
	metrics.RequestsTotal.WithLabelValues(methodName, "success").Inc()

	return &emptypb.Empty{}, nil
}

func (s *Service) SendMessage(req *chat.SendMessageRequest, stream chat.ChatService_SendMessageServer) error {
	startTime := time.Now()
	methodName := "SendMessage"

	defer func() {
		duration := time.Since(startTime).Seconds()
		metrics.RequestDuration.WithLabelValues(methodName).Observe(duration)
	}()

	userID, err := GetUserIDFromContext(stream.Context(), s.auth)
	if err != nil {
		metrics.AuthAttemptsTotal.WithLabelValues("failed").Inc()
		metrics.RequestsTotal.WithLabelValues(methodName, "unauthenticated").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "authentication").Inc()
		return err
	}

	metrics.AuthAttemptsTotal.WithLabelValues("success").Inc()

	var messageType string
	var messageTypeLabel string
	switch req.GetMessageType() {
	case message.MessageType_MESSAGE_TYPE_USER:
		messageType = database.UserMessageType
		messageTypeLabel = "user"
	case message.MessageType_MESSAGE_TYPE_ASSISTANT:
		messageType = database.AssistantMessageType
		messageTypeLabel = "assistant"
	default:
		messageType = database.UserMessageType
		messageTypeLabel = "user"
	}

	messageStartTime := time.Now()
	userMessage, err := s.db.CreateMessage(
		stream.Context(),
		req.GetDialogId(),
		userID,
		req.GetContent(),
		messageType,
	)
	if err != nil {
		s.logger.Errorw("failed to create user message", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
		return status.Errorf(codes.Internal, "internal error")
	}
	metrics.MessageProcessingDuration.WithLabelValues(messageTypeLabel).Observe(time.Since(messageStartTime).Seconds())
	metrics.MessagesSent.WithLabelValues(messageTypeLabel).Inc()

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
	messages, _, err := s.db.ListMessages(stream.Context(), req.GetDialogId(), userID, s.contextSize+1, "")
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

	agentStartTime := time.Now()
	conn, err := grpcutil.NewGRPCConnection(s.agent)
	if err != nil {
		s.logger.Errorw("failed to connect to agent service", "error", err)
		metrics.AgentRequestsTotal.WithLabelValues("GenerateAnswer", "connection_error").Inc()
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "agent_connection").Inc()
		return status.Errorf(codes.Internal, "internal error")
	}
	defer conn.Close()

	agentClient := agentpb.NewAgentServiceClient(conn)

	agentReq := &agentpb.GenerateAnswerRequest{
		Query:     req.GetContent(),
		Context:   protoMessages,
		TopK:      defaultTopK,
		UserId:    userID,
		SessionId: req.DialogId,
	}

	agentStream, err := agentClient.GenerateAnswer(stream.Context(), agentReq)
	if err != nil {
		s.logger.Errorw("failed to call agent service", "error", err)
		metrics.AgentRequestsTotal.WithLabelValues("GenerateAnswer", "error").Inc()
		metrics.AgentRequestDuration.WithLabelValues("GenerateAnswer").Observe(time.Since(agentStartTime).Seconds())
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "agent_call").Inc()
		return status.Errorf(codes.Internal, "internal error")
	}
	metrics.AgentRequestsTotal.WithLabelValues("GenerateAnswer", "success").Inc()

	// Create assistant message upfront with empty content to have message ID for events
	assistantMessageStartTime := time.Now()
	assistantMessage, err := s.db.CreateMessage(
		stream.Context(),
		req.GetDialogId(),
		userID,
		"", // Empty content initially
		database.AssistantMessageType,
	)
	if err != nil {
		s.logger.Errorw("failed to create assistant message", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
		return status.Errorf(codes.Internal, "internal error")
	}
	metrics.MessageProcessingDuration.WithLabelValues("assistant").Observe(time.Since(assistantMessageStartTime).Seconds())
	metrics.MessagesSent.WithLabelValues("assistant").Inc()

	var assistantContent string
	var sourceUrls []string

	for {
		agentResp, err := agentStream.Recv()
		if err == io.EOF {
			break
		}

		event := agentResp.GetEvent()
		if event == nil {
			continue
		}

		if err := s.saveEventToDatabase(stream.Context(), assistantMessage.ID, event); err != nil {
			s.logger.Warnw("failed to save event to database", "error", err)
		}

		// Forward the event to the client
		if err := stream.Send(&chat.SendMessageResponse{
			Response: &chat.SendMessageResponse_Event{
				Event: event,
			},
		}); err != nil {
			return err
		}

		// Extract content and metadata from specific event types
		switch e := event.GetEvent().(type) {
		case *agentpb.StreamEvent_TextChunk:
			assistantContent += e.TextChunk.GetContent()
		case *agentpb.StreamEvent_Completion:
			assistantContent = e.Completion.GetFullText()
			if e.Completion.GetMetadata() != nil {
				sourceUrls = e.Completion.GetMetadata().GetSourceUrls()
			}
		}
	}

	// Update the assistant message with the final content
	if err := s.db.UpdateMessage(stream.Context(), assistantMessage.ID, assistantContent); err != nil {
		s.logger.Errorw("failed to update assistant message", "error", err)
		return status.Errorf(codes.Internal, "internal error")
	}

	protoAssistantMessage := &message.Message{
		MessageId:   assistantMessage.ID,
		DialogId:    assistantMessage.DialogID,
		Content:     assistantContent,
		MessageType: message.MessageType_MESSAGE_TYPE_ASSISTANT,
		CreatedAt:   timestamppb.New(assistantMessage.CreatedAt),
		SourceUrls:  sourceUrls,
	}

	if err := stream.Send(&chat.SendMessageResponse{
		Response: &chat.SendMessageResponse_CompleteMessage{
			CompleteMessage: protoAssistantMessage,
		},
	}); err != nil {
		return err
	}

	metrics.AgentRequestDuration.WithLabelValues("GenerateAnswer").Observe(time.Since(agentStartTime).Seconds())
	metrics.RequestsTotal.WithLabelValues(methodName, "success").Inc()
	return nil
}

// saveEventToDatabase saves an event from the agent service to the database
func (s *Service) saveEventToDatabase(ctx context.Context, messageID string, event *agentpb.StreamEvent) error {
	var eventType string

	switch event.GetEvent().(type) {
	case *agentpb.StreamEvent_TextChunk:
		eventType = database.EventTypeTextChunk
	case *agentpb.StreamEvent_ToolStart:
		eventType = database.EventTypeToolStart
	case *agentpb.StreamEvent_ToolEnd:
		eventType = database.EventTypeToolEnd
	case *agentpb.StreamEvent_Thinking:
		eventType = database.EventTypeThinking
	case *agentpb.StreamEvent_Error:
		eventType = database.EventTypeError
	case *agentpb.StreamEvent_Completion:
		eventType = database.EventTypeCompletion
	case *agentpb.StreamEvent_FollowUpSuggestions:
		eventType = database.EventTypeFollowUpSuggestions
	default:
		return nil // Skip unknown event types
	}

	_, err := s.db.CreateEvent(ctx, messageID, eventType, event)
	return err
}

func (s *Service) ListMessages(ctx context.Context, req *chat.ListMessagesRequest) (*chat.ListMessagesResponse, error) {
	startTime := time.Now()
	methodName := "ListMessages"

	defer func() {
		duration := time.Since(startTime).Seconds()
		metrics.RequestDuration.WithLabelValues(methodName).Observe(duration)
	}()

	pageSize := int(req.GetPageSize())
	if pageSize <= 0 {
		pageSize = defaultPageSize
	}
	if pageSize > maxPageSize {
		pageSize = maxPageSize
	}

	userID, err := GetUserIDFromContext(ctx, s.auth)
	if err != nil {
		return nil, err
	}

	messages, nextPageToken, err := s.db.ListMessages(ctx, req.GetDialogId(), userID, pageSize, req.GetPageToken())
	if err != nil {
		s.logger.Errorw("failed to list messages", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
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
			Reaction:    m.Reaction,
		})
	}

	metrics.RequestsTotal.WithLabelValues(methodName, "success").Inc()
	return &chat.ListMessagesResponse{
		Messages:      protoMessages,
		NextPageToken: nextPageToken,
	}, nil
}

func (s *Service) GetMessageEvents(ctx context.Context, req *chat.GetMessageEventsRequest) (*chat.GetMessageEventsResponse, error) {
	startTime := time.Now()
	methodName := "GetMessageEvents"

	defer func() {
		duration := time.Since(startTime).Seconds()
		metrics.RequestDuration.WithLabelValues(methodName).Observe(duration)
	}()

	events, err := s.db.GetEventsByMessage(ctx, req.GetMessageId())
	if err != nil {
		s.logger.Errorw("failed to get events for message", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	protoEvents := make([]*agentpb.StreamEvent, 0, len(events))
	for _, dbEvent := range events {
		// Unmarshal the event data from JSONB
		var event agentpb.StreamEvent
		if err := proto.Unmarshal(dbEvent.EventData, &event); err != nil {
			s.logger.Warnw("failed to unmarshal event data", "error", err, "event_id", dbEvent.ID)
			continue
		}
		protoEvents = append(protoEvents, &event)
	}

	metrics.RequestsTotal.WithLabelValues(methodName, "success").Inc()
	return &chat.GetMessageEventsResponse{
		Events: protoEvents,
	}, nil
}

func (s *Service) GetFirstMessage(ctx context.Context, req *chat.GetFirstMessageRequest) (*message.Message, error) {
	startTime := time.Now()
	methodName := "GetFirstMessage"

	defer func() {
		duration := time.Since(startTime).Seconds()
		metrics.RequestDuration.WithLabelValues(methodName).Observe(duration)
	}()

	msg, err := s.db.GetFirstMessage(ctx, req.GetDialogId())
	if err != nil {
		s.logger.Errorw("failed to get first message", "error", err)
		metrics.RequestsTotal.WithLabelValues(methodName, "error").Inc()
		metrics.ErrorsTotal.WithLabelValues(methodName, "database").Inc()
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	var messageType message.MessageType
	switch msg.MessageType {
	case database.UserMessageType:
		messageType = message.MessageType_MESSAGE_TYPE_USER
	case database.AssistantMessageType:
		messageType = message.MessageType_MESSAGE_TYPE_ASSISTANT
	default:
		messageType = message.MessageType_MESSAGE_TYPE_UNSPECIFIED
	}

	metrics.RequestsTotal.WithLabelValues(methodName, "success").Inc()
	return &message.Message{
		MessageId:   msg.ID,
		DialogId:    msg.DialogID,
		Content:     msg.Content,
		MessageType: messageType,
		CreatedAt:   timestamppb.New(msg.CreatedAt),
	}, nil
}

func (s *Service) SetMessageReaction(ctx context.Context, req *chat.SetMessageReactionRequest) (*chat.SetMessageReactionResponse, error) {
	userID, err := GetUserIDFromContext(ctx, s.auth)
	if err != nil {
		return nil, err
	}

	reaction := req.GetReaction()
	messageID := req.GetMessageId()

	switch reaction {
	case database.ReactionLike, database.ReactionDislike:
		if err := s.db.UpsertMessageReaction(ctx, messageID, userID, reaction); err != nil {
			s.logger.Errorw("failed to upsert message reaction", "error", err, "message_id", messageID)
			return nil, status.Errorf(codes.Internal, "internal error")
		}
	case "":
		if err := s.db.DeleteMessageReaction(ctx, messageID, userID); err != nil {
			s.logger.Errorw("failed to delete message reaction", "error", err, "message_id", messageID)
			return nil, status.Errorf(codes.Internal, "internal error")
		}
	default:
		return nil, status.Errorf(codes.InvalidArgument, "invalid reaction: must be 'like', 'dislike', or ''")
	}

	return &chat.SetMessageReactionResponse{Reaction: reaction}, nil
}
