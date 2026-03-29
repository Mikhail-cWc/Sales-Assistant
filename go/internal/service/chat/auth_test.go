package chat

import (
	"context"
	"testing"
	"time"

	"github.com/golang-jwt/jwt/v5"
	"github.com/stretchr/testify/require"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/status"
)

func TestAuthConfig_ExtractUserIDFromToken(t *testing.T) {
	secret := "test-secret-key"
	auth := NewAuthConfig(secret)

	t.Run("Valid token", func(t *testing.T) {
		// Create a valid JWT token
		userID := "user-123"
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"user_id": userID,
			"exp":     time.Now().Add(time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(secret))
		require.NoError(t, err)

		// Test extraction
		extractedUserID, err := auth.ExtractUserIDFromToken(tokenString)
		require.NoError(t, err)
		require.Equal(t, userID, extractedUserID)
	})

	t.Run("Valid token with Bearer prefix", func(t *testing.T) {
		// Create a valid JWT token
		userID := "user-456"
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"user_id": userID,
			"exp":     time.Now().Add(time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(secret))
		require.NoError(t, err)

		// Test extraction with Bearer prefix
		extractedUserID, err := auth.ExtractUserIDFromToken("Bearer " + tokenString)
		require.NoError(t, err)
		require.Equal(t, userID, extractedUserID)
	})

	t.Run("Valid token with lowercase bearer prefix", func(t *testing.T) {
		// Create a valid JWT token
		userID := "user-789"
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"user_id": userID,
			"exp":     time.Now().Add(time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(secret))
		require.NoError(t, err)

		// Test extraction with lowercase bearer prefix
		extractedUserID, err := auth.ExtractUserIDFromToken("bearer " + tokenString)
		require.NoError(t, err)
		require.Equal(t, userID, extractedUserID)
	})

	t.Run("Empty token", func(t *testing.T) {
		userID, err := auth.ExtractUserIDFromToken("")
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
		require.Empty(t, userID)
	})

	t.Run("Invalid token", func(t *testing.T) {
		_, err := auth.ExtractUserIDFromToken("invalid-token")
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
	})

	t.Run("Token with wrong secret", func(t *testing.T) {
		// Create a token with a different secret
		wrongSecret := "wrong-secret"
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"user_id": "user-123",
			"exp":     time.Now().Add(time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(wrongSecret))
		require.NoError(t, err)

		// Try to validate with the correct secret
		_, err = auth.ExtractUserIDFromToken(tokenString)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
	})

	t.Run("Expired token", func(t *testing.T) {
		// Create an expired token
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"user_id": "user-123",
			"exp":     time.Now().Add(-time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(secret))
		require.NoError(t, err)

		_, err = auth.ExtractUserIDFromToken(tokenString)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
	})

	t.Run("Token without user_id claim", func(t *testing.T) {
		// Create a token without user_id claim
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"exp": time.Now().Add(time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(secret))
		require.NoError(t, err)

		_, err = auth.ExtractUserIDFromToken(tokenString)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
	})
}

func TestGetUserIDFromContext(t *testing.T) {
	secret := "test-secret-key"
	auth := NewAuthConfig(secret)

	t.Run("Valid context with authorization header", func(t *testing.T) {
		// Create a valid JWT token
		userID := "user-123"
		token := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{
			"user_id": userID,
			"exp":     time.Now().Add(time.Hour).Unix(),
		})
		tokenString, err := token.SignedString([]byte(secret))
		require.NoError(t, err)

		// Create context with authorization header
		ctx := WithAuthorizationHeader(context.Background(), tokenString)

		// Extract user_id from context
		extractedUserID, err := GetUserIDFromContext(ctx, auth)
		require.NoError(t, err)
		require.Equal(t, userID, extractedUserID)
	})

	t.Run("Missing authorization header", func(t *testing.T) {
		ctx := context.Background()
		userID, err := GetUserIDFromContext(ctx, auth)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
		require.Empty(t, userID)
	})

	t.Run("Empty authorization header", func(t *testing.T) {
		ctx := WithAuthorizationHeader(context.Background(), "")
		userID, err := GetUserIDFromContext(ctx, auth)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
		require.Empty(t, userID)
	})

	t.Run("Invalid token in authorization header", func(t *testing.T) {
		ctx := WithAuthorizationHeader(context.Background(), "invalid-token")
		userID, err := GetUserIDFromContext(ctx, auth)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
		require.Empty(t, userID)
	})

	t.Run("Missing metadata in context", func(t *testing.T) {
		ctx := context.Background()
		userID, err := GetUserIDFromContext(ctx, auth)
		require.Error(t, err)
		require.Equal(t, codes.Unauthenticated, status.Code(err))
		require.Empty(t, userID)
	})
}

func TestWithUserID(t *testing.T) {
	ctx := context.Background()
	userID := "user-456"

	newCtx := WithUserID(ctx, userID)

	// Original context should not be modified
	extracted, ok := ctx.Value(UserIDKey).(string)
	require.False(t, ok)
	require.Empty(t, extracted)

	// New context should have the user_id
	extracted, ok = newCtx.Value(UserIDKey).(string)
	require.True(t, ok)
	require.Equal(t, userID, extracted)
}

func TestWithAuthorizationHeader(t *testing.T) {
	ctx := context.Background()
	token := "test-token"

	newCtx := WithAuthorizationHeader(ctx, token)

	// Verify metadata is set correctly
	md, ok := metadata.FromIncomingContext(newCtx)
	require.True(t, ok)

	authHeaders := md.Get(authorizationKey)
	require.Len(t, authHeaders, 1)
	require.Equal(t, token, authHeaders[0])
}
