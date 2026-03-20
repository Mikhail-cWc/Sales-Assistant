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
	if err := stream.Send(&agentpb.GenerateAnswerResponse{
		Response: &agentpb.GenerateAnswerResponse_Chunk{
			Chunk: "Hello",
		},
	}); err != nil {
		return err
	}

	if err := stream.Send(&agentpb.GenerateAnswerResponse{
		Response: &agentpb.GenerateAnswerResponse_CompleteAnswer{
			CompleteAnswer: "Hello",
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
