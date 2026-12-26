class DeviceConfig {
  const DeviceConfig({
    required this.deviceId,
    required this.workspaceId,
    required this.workspaceName,
    required this.deviceName,
    required this.pollingIntervalMinutes,
    required this.foregroundPollSeconds,
    required this.preferredSimSubscriptionId,
    required this.configVersion,
    required this.minPollingIntervalMinutes,
    required this.maxPollingIntervalMinutes,
    required this.dashboardUrl,
    required this.serverTime,
  });

  final String deviceId;
  final String workspaceId;
  final String workspaceName;
  final String deviceName;
  final int pollingIntervalMinutes;
  final int foregroundPollSeconds;
  final int? preferredSimSubscriptionId;
  final int configVersion;
  final int minPollingIntervalMinutes;
  final int maxPollingIntervalMinutes;
  final String dashboardUrl;
  final DateTime serverTime;

  factory DeviceConfig.fromJson(Map<String, dynamic> json) {
    return DeviceConfig(
      deviceId: json['deviceId']?.toString() ?? '',
      workspaceId: json['workspaceId']?.toString() ?? '',
      workspaceName: json['workspaceName']?.toString() ?? '',
      deviceName: json['deviceName']?.toString() ?? '',
      pollingIntervalMinutes:
          (json['pollingIntervalMinutes'] as num?)?.toInt() ?? 15,
      foregroundPollSeconds:
          (json['foregroundPollSeconds'] as num?)?.toInt() ?? 60,
      preferredSimSubscriptionId: (json['preferredSimSubscriptionId'] as num?)
          ?.toInt(),
      configVersion: (json['configVersion'] as num?)?.toInt() ?? 1,
      minPollingIntervalMinutes:
          (json['minPollingIntervalMinutes'] as num?)?.toInt() ?? 15,
      maxPollingIntervalMinutes:
          (json['maxPollingIntervalMinutes'] as num?)?.toInt() ?? 1440,
      dashboardUrl: json['dashboardUrl']?.toString() ?? '',
      serverTime:
          DateTime.tryParse(json['serverTime']?.toString() ?? '') ??
          DateTime.now(),
    );
  }
}

class DeviceMessage {
  const DeviceMessage({
    required this.id,
    required this.address,
    required this.body,
    required this.attempt,
  });

  final String id;
  final String address;
  final String body;
  final int attempt;

  factory DeviceMessage.fromJson(Map<String, dynamic> json) {
    return DeviceMessage(
      id: json['id']?.toString() ?? '',
      address: json['address']?.toString() ?? '',
      body: json['body']?.toString() ?? '',
      attempt: (json['attempt'] as num?)?.toInt() ?? 1,
    );
  }
}
