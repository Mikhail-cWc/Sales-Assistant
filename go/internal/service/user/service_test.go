package user

import (
	"context"
	"os"
	"strconv"
	"testing"
	"time"

	"sales-assistant/internal/database"

	"github.com/golang-jwt/jwt/v5"
	"github.com/stretchr/testify/require"
	"go.uber.org/zap"

	"github.com/Mikhail-cWc/Sales-Assistant/go/gen/assistant/v1/user"
)

func TestUserService(t *testing.T) {
	requiredVars := []string{
		"DB_HOST", "DB_PORT", "DB_USER",
		"DB_PASSWORD", "DB_NAME", "DB_MIGRATIONS_PATH",
	}
	for _, v := range requiredVars {
		if os.Getenv(v) == "" {
			t.Skipf("Skipping test: %s environment variable not set", v)
		}
	}

	port, err := strconv.Atoi(os.Getenv("DB_PORT"))
	require.NoError(t, err)

	cfg := &database.Config{
		Host:           os.Getenv("DB_HOST"),
		Port:           port,
		User:           os.Getenv("DB_USER"),
		Password:       os.Getenv("DB_PASSWORD"),
		DBName:         os.Getenv("DB_NAME"),
		SSLMode:        getEnv("DB_SSLMODE", "disable"),
		MigrationsPath: mustAbsPath(t, os.Getenv("DB_MIGRATIONS_PATH")),
	}

	db, err := database.New(cfg)
	require.NoError(t, err)
	defer db.Close()

	ctx := context.Background()

	_, err = db.ExecContext(ctx, "TRUNCATE TABLE users CASCADE")
	require.NoError(t, err)

	logger := zap.NewNop().Sugar()

	service := NewService(db, "test-secret-key", logger)

	t.Run("Register", func(t *testing.T) {
		testRegister(t, ctx, service)
	})

	t.Run("RegisterWithEmptyUsername", func(t *testing.T) {
		testRegisterWithEmptyUsername(t, ctx, service)
	})

	t.Run("RegisterWithEmptyPassword", func(t *testing.T) {
		testRegisterWithEmptyPassword(t, ctx, service)
	})

	t.Run("RegisterDuplicateUser", func(t *testing.T) {
		testRegisterDuplicateUser(t, ctx, service)
	})

	t.Run("Login", func(t *testing.T) {
		testLogin(t, ctx, service)
	})

	t.Run("LoginWithEmptyUsername", func(t *testing.T) {
		testLoginWithEmptyUsername(t, ctx, service)
	})

	t.Run("LoginWithEmptyPassword", func(t *testing.T) {
		testLoginWithEmptyPassword(t, ctx, service)
	})

	t.Run("LoginWithInvalidCredentials", func(t *testing.T) {
		testLoginWithInvalidCredentials(t, ctx, service)
	})

	t.Run("LoginWithWrongPassword", func(t *testing.T) {
		testLoginWithWrongPassword(t, ctx, service)
	})

	t.Run("TokenValidation", func(t *testing.T) {
		testTokenValidation(t, ctx, service)
	})
}

func testRegister(t *testing.T, ctx context.Context, service *Service) {
	req := &user.RegisterRequest{
		Username: "testuser",
		Password: "testpassword123",
	}

	resp, err := service.Register(ctx, req)
	require.NoError(t, err)
	require.NotEmpty(t, resp.Token)

	// Verify token is valid JWT
	token, err := jwt.Parse(resp.Token, func(token *jwt.Token) (interface{}, error) {
		return service.secret, nil
	})
	require.NoError(t, err)
	require.True(t, token.Valid)

	// Verify claims
	if claims, ok := token.Claims.(jwt.MapClaims); ok {
		require.Equal(t, "testuser", claims["username"])
		require.Contains(t, claims, "user_id")
		require.NotEmpty(t, claims["user_id"])
		require.NotNil(t, claims["iat"])
		require.NotNil(t, claims["exp"])

		// Verify expiration is approximately 1 week from now
		exp := int64(claims["exp"].(float64))
		iat := int64(claims["iat"].(float64))
		duration := exp - iat
		expectedDuration := int64((7 * 24 * time.Hour).Seconds())
		require.InDelta(t, expectedDuration, duration, 1)
	}
}

func testRegisterWithEmptyUsername(t *testing.T, ctx context.Context, service *Service) {
	req := &user.RegisterRequest{
		Username: "",
		Password: "testpassword123",
	}

	_, err := service.Register(ctx, req)
	require.Error(t, err)
}

func testRegisterWithEmptyPassword(t *testing.T, ctx context.Context, service *Service) {
	req := &user.RegisterRequest{
		Username: "testuser2",
		Password: "",
	}

	_, err := service.Register(ctx, req)
	require.Error(t, err)
}

func testRegisterDuplicateUser(t *testing.T, ctx context.Context, service *Service) {
	req := &user.RegisterRequest{
		Username: "duplicateuser",
		Password: "testpassword123",
	}

	// First registration should succeed
	_, err := service.Register(ctx, req)
	require.NoError(t, err)

	// Second registration with same username should fail
	_, err = service.Register(ctx, req)
	require.Error(t, err)
}

func testLogin(t *testing.T, ctx context.Context, service *Service) {
	// First register a user
	registerReq := &user.RegisterRequest{
		Username: "loginuser",
		Password: "loginpassword123",
	}
	_, err := service.Register(ctx, registerReq)
	require.NoError(t, err)

	// Now login with the same credentials
	loginReq := &user.LoginRequest{
		Username: "loginuser",
		Password: "loginpassword123",
	}

	resp, err := service.Login(ctx, loginReq)
	require.NoError(t, err)
	require.NotEmpty(t, resp.Token)

	// Verify token is valid JWT
	token, err := jwt.Parse(resp.Token, func(token *jwt.Token) (interface{}, error) {
		return service.secret, nil
	})
	require.NoError(t, err)
	require.True(t, token.Valid)

	// Verify claims
	if claims, ok := token.Claims.(jwt.MapClaims); ok {
		require.Equal(t, "loginuser", claims["username"])
		require.Contains(t, claims, "user_id")
		require.NotEmpty(t, claims["user_id"])
	}
}

func testLoginWithEmptyUsername(t *testing.T, ctx context.Context, service *Service) {
	req := &user.LoginRequest{
		Username: "",
		Password: "testpassword123",
	}

	_, err := service.Login(ctx, req)
	require.Error(t, err)
}

func testLoginWithEmptyPassword(t *testing.T, ctx context.Context, service *Service) {
	req := &user.LoginRequest{
		Username: "testuser",
		Password: "",
	}

	_, err := service.Login(ctx, req)
	require.Error(t, err)
}

func testLoginWithInvalidCredentials(t *testing.T, ctx context.Context, service *Service) {
	req := &user.LoginRequest{
		Username: "nonexistentuser",
		Password: "testpassword123",
	}

	_, err := service.Login(ctx, req)
	require.Error(t, err)
}

func testLoginWithWrongPassword(t *testing.T, ctx context.Context, service *Service) {
	// First register a user
	registerReq := &user.RegisterRequest{
		Username: "wrongpassuser",
		Password: "correctpassword123",
	}
	_, err := service.Register(ctx, registerReq)
	require.NoError(t, err)

	// Try to login with wrong password
	loginReq := &user.LoginRequest{
		Username: "wrongpassuser",
		Password: "wrongpassword123",
	}

	_, err = service.Login(ctx, loginReq)
	require.Error(t, err)
}

func testTokenValidation(t *testing.T, ctx context.Context, service *Service) {
	req := &user.RegisterRequest{
		Username: "tokenuser",
		Password: "tokenpassword123",
	}

	resp, err := service.Register(ctx, req)
	require.NoError(t, err)

	// Parse and validate token
	token, err := jwt.Parse(resp.Token, func(token *jwt.Token) (interface{}, error) {
		// Verify signing method
		if _, ok := token.Method.(*jwt.SigningMethodHMAC); !ok {
			return nil, jwt.ErrSignatureInvalid
		}
		return service.secret, nil
	})
	require.NoError(t, err)
	require.True(t, token.Valid)

	// Verify all required claims exist
	claims, ok := token.Claims.(jwt.MapClaims)
	require.True(t, ok)
	require.Contains(t, claims, "username")
	require.Contains(t, claims, "user_id")
	require.Contains(t, claims, "iat")
	require.Contains(t, claims, "exp")

	// Verify username matches
	require.Equal(t, "tokenuser", claims["username"])
	require.NotEmpty(t, claims["user_id"])

	// Verify token is not expired
	if exp, ok := claims["exp"].(float64); ok {
		require.Greater(t, int64(exp), time.Now().Unix())
	}

	// Verify issued at is in the past
	if iat, ok := claims["iat"].(float64); ok {
		require.LessOrEqual(t, int64(iat), time.Now().Unix())
	}
}

func mustAbsPath(t *testing.T, s string) string {
	t.Helper()
	return s
}

func getEnv(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}
