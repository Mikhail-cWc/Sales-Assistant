package rag

import (
	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/rag"
)

// Service implements the RAGService gRPC service
type Service struct {
	rag.UnimplementedRAGServiceServer
}

// NewService creates a new RAG service
func NewService() *Service {
	return &Service{}
}

// GenerateAnswer generates an answer based on the query and context
func (s *Service) GenerateAnswer(req *rag.GenerateAnswerRequest, stream rag.RAGService_GenerateAnswerServer) error {
	// For local testing, we'll simulate a simple response
	// In a real implementation, this would use actual RAG techniques

	// Send chunks of the response
	responseChunks := []string{
		"Thank you for your question about: ",
		req.GetQuery(),
		"\n\nBased on the context provided, I can offer the following insights:\n",
		"1. This is a simulated RAG response for local testing.\n",
		"2. In a production environment, this would use actual retrieval-augmented generation techniques.\n",
		"3. The context contained ",
		string(rune(len(req.GetContext()))),
		" messages.\n",
		"4. For more information, please consult the documentation.\n",
	}

	// Send chunks one by one
	for _, chunk := range responseChunks {
		if err := stream.Send(&rag.GenerateAnswerResponse{
			Response: &rag.GenerateAnswerResponse_Chunk{
				Chunk: chunk,
			},
		}); err != nil {
			return err
		}
	}

	// Send metadata
	if err := stream.Send(&rag.GenerateAnswerResponse{
		Response: &rag.GenerateAnswerResponse_Metadata{
			Metadata: &rag.RAGMetadata{
				SourceUrls: []string{
					"https://example.com/document1",
					"https://example.com/document2",
				},
			},
		},
	}); err != nil {
		return err
	}

	// Send complete answer
	completeAnswer := "Thank you for your question. This is a simulated RAG response for local testing purposes. In a production environment, this would use actual retrieval-augmented generation techniques to provide more accurate and contextually relevant answers."
	if err := stream.Send(&rag.GenerateAnswerResponse{
		Response: &rag.GenerateAnswerResponse_CompleteAnswer{
			CompleteAnswer: completeAnswer,
		},
	}); err != nil {
		return err
	}

	return nil
}
