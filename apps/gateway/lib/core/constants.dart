class AppConstants {
  static const appName = 'TxtFlow Gateway';
  static const defaultServerUrl = String.fromEnvironment(
    'DEFAULT_SERVER_URL',
    defaultValue: '',
  );

  static const channelNative = 'app.txtflow.gateway/native';
  static const workmanagerTask = 'txtflow-gateway-poll';

  static const secureServerUrl = 'secure_server_url';
  static const secureDeviceToken = 'secure_device_token';
  static const secureDeviceId = 'secure_device_id';
  static const secureDeviceName = 'secure_device_name';
  static const secureWorkspaceName = 'secure_workspace_name';
  static const secureConnectionMode = 'secure_connection_mode';
  static const secureProviderId = 'secure_provider_id';
  static const secureGatewayHeaders = 'secure_gateway_headers';
  static const secureCapabilities = 'secure_capabilities';
  static const securePollingInterval = 'secure_polling_interval';
  static const secureWhitelist = 'secure_whitelist';
  static const secureWebhookUrl = 'secure_webhook_url';
  static const secureWebhookHeaders = 'secure_webhook_headers';

  static const prefServiceRunning = 'service_running';
  static const prefPollingInterval = 'polling_interval_minutes';
  static const prefPreferredSim = 'preferred_sim_subscription_id';
  static const prefSelectedSim = 'selected_sim_subscription_id';
  static const prefConfigVersion = 'config_version';
  static const prefLastPollAt = 'last_poll_at';
  static const prefLastServerUrl = 'last_server_url';
  static const prefLogs = 'gateway_logs';
  static const prefNotifications = 'notifications_enabled';
  static const prefProcessedIds = 'processed_message_ids';
  static const prefInboundOutbox = 'inbound_outbox';
  static const prefStatusOutbox = 'status_outbox';
  static const prefPhoneNumber = 'system_phone_number';
  static const prefDeviceInfo = 'cached_device_info';
  static const prefDashboardUrl = 'dashboard_url';
  static const prefLocalDeviceId = 'local_device_id';

  static const maxLogs = 200;
  static const maxProcessedIds = 100;
  static const maxInboundOutbox = 100;
  static const foregroundPollSeconds = 60;
  static const minimumBackgroundMinutes = 15;
}
