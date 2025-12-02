package grpcutil

import (
	"fmt"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/keepalive"
)

type GRPCConfig struct {
	Address           string `yaml:"address"`
	TLSEnabled        bool   `yaml:"tls_enabled"`
	CertFile          string `yaml:"cert_file"`
	KeyFile           string `yaml:"key_file"`
	CAFile            string `yaml:"ca_file"`
	ConnectionTimeout int    `yaml:"connection_timeout"`
	RequestTimeout    int    `yaml:"request_timeout"`
	MaxMessageSize    int    `yaml:"max_message_size"`
	KeepaliveTime     int    `yaml:"keepalive_time"`
	KeepaliveTimeout  int    `yaml:"keepalive_timeout"`
}

func NewGRPCConnection(config GRPCConfig) (*grpc.ClientConn, error) {
	var opts []grpc.DialOption

	if config.TLSEnabled {
		var creds credentials.TransportCredentials
		var err error

		if config.CertFile != "" && config.KeyFile != "" {
			creds, err = credentials.NewServerTLSFromFile(config.CertFile, config.KeyFile)
			if err != nil {
				return nil, fmt.Errorf("TLS credentials from cert/key files: %w", err)
			}
		} else if config.CAFile != "" {
			creds, err = credentials.NewClientTLSFromFile(config.CAFile, "")
			if err != nil {
				return nil, fmt.Errorf("load CA certificate: %w", err)
			}
		} else {
			creds = credentials.NewTLS(nil)
		}
		opts = append(opts, grpc.WithTransportCredentials(creds))
	} else {
		opts = append(opts, grpc.WithTransportCredentials(insecure.NewCredentials()))
	}

	if config.ConnectionTimeout > 0 {
		opts = append(opts, grpc.WithTimeout(time.Duration(config.ConnectionTimeout)*time.Second))
	}

	if config.MaxMessageSize > 0 {
		opts = append(opts, grpc.WithDefaultCallOptions(grpc.MaxCallRecvMsgSize(config.MaxMessageSize)))
		opts = append(opts, grpc.WithDefaultCallOptions(grpc.MaxCallSendMsgSize(config.MaxMessageSize)))
	}

	if config.KeepaliveTime > 0 || config.KeepaliveTimeout > 0 {
		keepaliveOpt := grpc.WithKeepaliveParams(keepalive.ClientParameters{
			Time:    time.Duration(config.KeepaliveTime) * time.Second,
			Timeout: time.Duration(config.KeepaliveTimeout) * time.Second,
		})
		opts = append(opts, keepaliveOpt)
	}

	conn, err := grpc.Dial(config.Address, opts...)
	if err != nil {
		return nil, fmt.Errorf("dial gRPC server: %w", err)
	}

	return conn, nil
}
