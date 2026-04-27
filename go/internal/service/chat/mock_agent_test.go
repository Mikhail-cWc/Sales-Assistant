package chat

import (
	"context"
	"net"

	agentpb "github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/agent"
	"google.golang.org/grpc"
)

type MockAgentService struct {
	agentpb.UnimplementedAgentServiceServer
}

func (m *MockAgentService) GenerateAnswer(req *agentpb.GenerateAnswerRequest, stream agentpb.AgentService_GenerateAnswerServer) error {
	// Send a text chunk event
	if err := stream.Send(&agentpb.GenerateAnswerResponse{
		Event: &agentpb.StreamEvent{
			Event: &agentpb.StreamEvent_TextChunk{
				TextChunk: &agentpb.TextChunkEvent{
					Content: "Hello",
				},
			},
		},
	}); err != nil {
		return err
	}

	// Send a completion event with full text and metadata
	if err := stream.Send(&agentpb.GenerateAnswerResponse{
		Event: &agentpb.StreamEvent{
			Event: &agentpb.StreamEvent_Completion{
				Completion: &agentpb.CompletionEvent{
					FullText: "Hello",
					Metadata: &agentpb.AgentMetadata{
						SourceUrls:     []string{"https://example.com"},
						TotalToolCalls: 0,
						LatencyMs:      100,
					},
				},
			},
		},
	}); err != nil {
		return err
	}

	return nil
}

func StartMockAgentServer(ctx context.Context, address string) (*grpc.Server, error) {
	server := grpc.NewServer()
	agentpb.RegisterAgentServiceServer(server, &MockAgentService{})

	lis, err := net.Listen("tcp", address)
	if err != nil {
		return nil, err
	}

	go server.Serve(lis)

	return server, nil
}
