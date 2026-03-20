package user

import (
	"context"
	"errors"
	"fmt"
	"time"

	"sales-assistant/internal/database"

	"github.com/golang-jwt/jwt/v5"
	"go.uber.org/zap"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/user"
)

const (
	tokenLifetime = 7 * 24 * time.Hour // 1 week
)

type Service struct {
	user.UnimplementedUserServiceServer
	db     *database.DB
	logger *zap.SugaredLogger
	secret []byte
}

func NewService(db *database.DB, secret string, logger *zap.SugaredLogger) *Service {
	return &Service{
		db:     db,
		logger: logger,
		secret: []byte(secret),
	}
}

func (s *Service) Register(ctx context.Context, req *user.RegisterRequest) (*user.RegisterResponse, error) {
	if req.GetUsername() == "" {
		return nil, status.Errorf(codes.InvalidArgument, "username is required")
	}
	if req.GetPassword() == "" {
		return nil, status.Errorf(codes.InvalidArgument, "password is required")
	}

	newUser, err := s.db.CreateUser(ctx, req.GetUsername(), req.GetPassword())
	if err != nil {
		s.logger.Errorw("failed to create user", "error", err, "username", req.GetUsername())
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	token, err := s.generateToken(newUser.ID, req.GetUsername())
	if err != nil {
		s.logger.Errorw("failed to generate token", "error", err)
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	return &user.RegisterResponse{
		Token: token,
	}, nil
}

func (s *Service) Login(ctx context.Context, req *user.LoginRequest) (*user.LoginResponse, error) {
	if req.GetUsername() == "" {
		return nil, status.Errorf(codes.InvalidArgument, "username is required")
	}
	if req.GetPassword() == "" {
		return nil, status.Errorf(codes.InvalidArgument, "password is required")
	}

	dbUser, err := s.db.GetUserByUsername(ctx, req.GetUsername())
	if err != nil {
		if errors.Is(err, database.ErrNotFound) {
			s.logger.Warnw("user not found", "username", req.GetUsername())
			return nil, status.Errorf(codes.Unauthenticated, "invalid credentials")
		}
		s.logger.Errorw("failed to get user", "error", err, "username", req.GetUsername())
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	if err := s.db.VerifyPassword(dbUser.HashedPassword, req.GetPassword()); err != nil {
		s.logger.Warnw("invalid password", "username", req.GetUsername())
		return nil, status.Errorf(codes.Unauthenticated, "invalid credentials")
	}

	token, err := s.generateToken(dbUser.ID, req.GetUsername())
	if err != nil {
		s.logger.Errorw("failed to generate token", "error", err)
		return nil, status.Errorf(codes.Internal, "internal error")
	}

	return &user.LoginResponse{
		Token: token,
	}, nil
}

func (s *Service) generateToken(userID, username string) (string, error) {
	now := time.Now()
	expiresAt := now.Add(tokenLifetime)

	claims := jwt.MapClaims{
		"user_id":  userID,
		"username": username,
		"iat":      now.Unix(),
		"exp":      expiresAt.Unix(),
	}

	token := jwt.NewWithClaims(jwt.SigningMethodHS256, claims)
	tokenString, err := token.SignedString(s.secret)
	if err != nil {
		return "", fmt.Errorf("sign token: %w", err)
	}

	return tokenString, nil
}
