package metrics

import (
	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promauto"
)

var (
	// Request metrics
	RequestsTotal = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_requests_total",
			Help: "Total number of requests to the chat service",
		},
		[]string{"method", "status"},
	)

	RequestDuration = promauto.NewHistogramVec(
		prometheus.HistogramOpts{
			Name:    "chat_service_request_duration_seconds",
			Help:    "Request duration in seconds",
			Buckets: prometheus.DefBuckets,
		},
		[]string{"method"},
	)

	// Dialog metrics
	DialogsCreated = promauto.NewCounter(
		prometheus.CounterOpts{
			Name: "chat_service_dialogs_created_total",
			Help: "Total number of dialogs created",
		},
	)

	DialogsDeleted = promauto.NewCounter(
		prometheus.CounterOpts{
			Name: "chat_service_dialogs_deleted_total",
			Help: "Total number of dialogs deleted",
		},
	)

	ActiveDialogs = promauto.NewGauge(
		prometheus.GaugeOpts{
			Name: "chat_service_active_dialogs",
			Help: "Number of currently active dialogs",
		},
	)

	// Message metrics
	MessagesSent = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_messages_sent_total",
			Help: "Total number of messages sent",
		},
		[]string{"message_type"},
	)

	MessagesReceived = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_messages_received_total",
			Help: "Total number of messages received",
		},
		[]string{"message_type"},
	)

	MessageProcessingDuration = promauto.NewHistogramVec(
		prometheus.HistogramOpts{
			Name:    "chat_service_message_processing_duration_seconds",
			Help:    "Message processing duration in seconds",
			Buckets: prometheus.DefBuckets,
		},
		[]string{"message_type"},
	)

	// Agent service metrics
	AgentRequestsTotal = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_agent_requests_total",
			Help: "Total number of requests to the agent service",
		},
		[]string{"method", "status"},
	)

	AgentRequestDuration = promauto.NewHistogramVec(
		prometheus.HistogramOpts{
			Name:    "chat_service_agent_request_duration_seconds",
			Help:    "Agent service request duration in seconds",
			Buckets: prometheus.DefBuckets,
		},
		[]string{"method"},
	)

	// Database metrics
	DatabaseOperationsTotal = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_database_operations_total",
			Help: "Total number of database operations",
		},
		[]string{"operation", "status"},
	)

	DatabaseOperationDuration = promauto.NewHistogramVec(
		prometheus.HistogramOpts{
			Name:    "chat_service_database_operation_duration_seconds",
			Help:    "Database operation duration in seconds",
			Buckets: prometheus.DefBuckets,
		},
		[]string{"operation"},
	)

	// Authentication metrics
	AuthAttemptsTotal = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_auth_attempts_total",
			Help: "Total number of authentication attempts",
		},
		[]string{"status"},
	)

	// Error metrics
	ErrorsTotal = promauto.NewCounterVec(
		prometheus.CounterOpts{
			Name: "chat_service_errors_total",
			Help: "Total number of errors",
		},
		[]string{"method", "error_type"},
	)
)
