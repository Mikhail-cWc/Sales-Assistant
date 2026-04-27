package chat

import (
	"context"
	"fmt"
	"strings"

	"github.com/golang-jwt/jwt/v5"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/status"
)

const (
	authorizationKey = "authorization"
)

type contextKey string

const (
	UserIDKey contextKey = "user_id"
)

type AuthConfig struct {
	Secret string
}

func NewAuthConfig(secret string) *AuthConfig {
	return &AuthConfig{
		Secret: secret,
	}
}

func (a *AuthConfig) ExtractUserIDFromToken(tokenString string) (string, error) {
	if tokenString == "" {
		return "", status.Errorf(codes.Unauthenticated, "authorization token is required")
	}

	tokenString = strings.TrimPrefix(strings.TrimPrefix(tokenString, "Bearer "), "bearer ")

	token, err := jwt.Parse(tokenString, func(token *jwt.Token) (interface{}, error) {
		if _, ok := token.Method.(*jwt.SigningMethodHMAC); !ok {
			return nil, fmt.Errorf("unexpected signing method: %v", token.Header["alg"])
		}
		return []byte(a.Secret), nil
	})

	if err != nil {
		return "", status.Errorf(codes.Unauthenticated, "invalid token: %v", err)
	}

	if !token.Valid {
		return "", status.Errorf(codes.Unauthenticated, "invalid token")
	}

	claims, ok := token.Claims.(jwt.MapClaims)
	if !ok {
		return "", status.Errorf(codes.Unauthenticated, "invalid token claims")
	}

	userID, ok := claims["user_id"].(string)
	if !ok {
		return "", status.Errorf(codes.Unauthenticated, "user_id not found in token")
	}

	return userID, nil
}

func GetUserIDFromContext(ctx context.Context, auth *AuthConfig) (string, error) {
	md, ok := metadata.FromIncomingContext(ctx)
	if !ok {
		return "", status.Errorf(codes.Unauthenticated, "metadata not found in context")
	}

	authHeaders := md.Get(authorizationKey)
	if len(authHeaders) == 0 {
		return "", status.Errorf(codes.Unauthenticated, "authorization header not found")
	}

	authHeader := authHeaders[0]
	if authHeader == "" {
		return "", status.Errorf(codes.Unauthenticated, "authorization header is empty")
	}

	return auth.ExtractUserIDFromToken(authHeader)
}

func WithUserID(ctx context.Context, userID string) context.Context {
	return context.WithValue(ctx, UserIDKey, userID)
}

func WithAuthorizationHeader(ctx context.Context, token string) context.Context {
	md := metadata.Pairs(authorizationKey, token)
	return metadata.NewIncomingContext(ctx, md)
}
