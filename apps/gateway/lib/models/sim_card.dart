class SimCard {
  const SimCard({
    required this.subscriptionId,
    required this.slotIndex,
    required this.carrierName,
    required this.displayName,
    required this.phoneNumber,
  });

  final int subscriptionId;
  final int slotIndex;
  final String carrierName;
  final String displayName;
  final String phoneNumber;

  String get label {
    final parts = [
      if (displayName.isNotEmpty) displayName,
      if (carrierName.isNotEmpty) carrierName,
    ];
    return parts.isEmpty ? 'SIM ${slotIndex + 1}' : parts.join(' · ');
  }

  factory SimCard.fromMap(Map<dynamic, dynamic> map) {
    return SimCard(
      subscriptionId: (map['subscriptionId'] as num?)?.toInt() ?? -1,
      slotIndex: (map['slotIndex'] as num?)?.toInt() ?? 0,
      carrierName: map['carrierName']?.toString() ?? '',
      displayName: map['displayName']?.toString() ?? '',
      phoneNumber: map['phoneNumber']?.toString() ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'subscriptionId': subscriptionId,
      'slotIndex': slotIndex,
      'label': label,
      'carrierName': carrierName,
      'phoneNumber': phoneNumber.isEmpty ? null : phoneNumber,
    };
  }
}
