**Last updated: December 11, 2026**

These Terms of Use ("Terms") govern your access to and use of the TxtFlow
website, dashboard, public API, Android gateway app, and related services
(together, the "Service"). By creating an account, downloading the app, pairing a
device, using the API, or otherwise using the Service, you agree to these Terms.

If you do not agree, do not use the Service.

## 1. The Service

TxtFlow is a control plane for an Android SMS gateway. The Android app sends and
receives SMS using the phone's own SIM. The web dashboard and public API queue
messages, manage devices, and display delivery status.

TxtFlow does not provide a carrier network, virtual phone numbers, or guaranteed
SMS delivery. Delivery depends on the phone, SIM, carrier, recipient, and network.

The hosted Service is free during beta. Features, limits, and availability may
change. We may suspend or discontinue the beta at any time.

## 2. Eligibility and accounts

- You must be at least 18 years old or the age of majority in your jurisdiction.
- You must provide accurate account information and keep it current.
- You are responsible for your password, sessions, API keys, devices, and any
  activity under your account.
- You must verify your email to complete setup.
- One person or organization may not use the Service to evade limits,
  suspensions, or abuse controls.

Notify us immediately if you believe your account, device token, or API key has
been compromised.

## 3. Workspaces and devices

A workspace is the container for your devices, messages, and API keys. You are
responsible for the phones you pair and for the people who can access them.

You must:

- Pair only phones you own or are authorized to use.
- Keep the gateway app installed, permissioned, and connected if you want
  messages to send.
- Remove lost or replaced devices promptly.
- Ensure that the SIM and phone plan permit the messages you send.

## 4. SMS, consent, and carrier rules

You are solely responsible for the messages you send and for obtaining any
required consent.

You agree not to use the Service to send:

- Unsolicited marketing or bulk messages.
- Messages that violate anti-spam, telemarketing, or carrier rules.
- Harassment, threats, fraud, phishing, or deceptive content.
- Content that infringes intellectual property or privacy rights.
- Unlawful content or content that facilitates illegal activity.
- Messages to recipients who have opted out.

You must honor opt-outs and maintain appropriate consent records. Personal SIMs
are not intended for high-volume application-to-person traffic. Carriers may
throttle, filter, or suspend a SIM, and TxtFlow cannot prevent or reverse that.

## 5. Message delivery and status

TxtFlow queues messages and records the status reported by the phone and carrier.

- `sent` means Android handed the SMS to the radio; it is not proof of receipt.
- `delivered` depends on a carrier delivery report, which may not be available.
- TxtFlow uses at-most-once dispatch and does not silently re-send claimed
  messages.
- If a phone fails to report a result before the lease expires, the message may
  be marked failed. You can retry it explicitly.

You are responsible for monitoring failures and retrying messages where
appropriate. Do not rely on TxtFlow for emergency, life-safety, or other
time-critical communications without independent verification.

## 6. API use and limits

- API keys are workspace-scoped and must be kept secret.
- Do not expose API keys in client-side browser code or public repositories.
- Rate limits, queue limits, message-size limits, and fair-use limits apply.
- Do not attempt to bypass limits, probe other workspaces, or interfere with the
  Service.
- Use an idempotency key for sends that may be retried.

We may change limits to protect the Service, carriers, and recipients.

## 7. Acceptable use

You agree not to:

- Reverse engineer, scrape, or attack the Service, except as permitted by
  applicable open-source licenses.
- Use the Service to send malware, phishing, or fraudulent messages.
- Impersonate another person or organization.
- Interfere with other users, devices, or the platform's security.
- Use the Service in violation of law, carrier terms, or these Terms.
- Resell or provide the hosted Service to third parties without permission.

We may investigate suspected abuse and cooperate with carriers, authorities, or
affected parties.

## 8. Intellectual property and open source

The TxtFlow name, logo, website, and hosted platform are owned by TxtFlow or its
licensors. The Android gateway and server components are released under the
licenses stated in the project repository. Those licenses govern your use,
modification, and distribution of the source code. These Terms do not grant you
ownership of TxtFlow's trademarks or hosted infrastructure.

You retain ownership of the content you send and the data you provide. You grant
us the limited right to store, process, and transmit that content as needed to
provide the Service, comply with law, and protect the Service.

## 9. Third-party services

The Service depends on third parties such as hosting providers, carriers, email
providers, and Android. Their terms and availability may affect the Service. We
are not responsible for third-party services we do not control.

## 10. Disclaimers

The Service is provided **"as is"** and **"as available"** to the maximum extent
permitted by law. We disclaim warranties of merchantability, fitness for a
particular purpose, non-infringement, and uninterrupted or error-free operation.

We do not warrant that:

- Every message will be delivered.
- Delivery reports will be available.
- The Service will be available at all times.
- A phone, SIM, carrier, or Android device will behave as expected.
- Data will never be lost.

You use the Service at your own risk.

## 11. Limitation of liability

To the maximum extent permitted by law, TxtFlow and its suppliers will not be
liable for indirect, incidental, special, consequential, exemplary, or punitive
damages, or for lost profits, revenue, data, goodwill, or business interruption,
arising from or related to the Service.

Our total liability for any claim relating to the Service will not exceed the
greater of the amount you paid TxtFlow for the Service in the 12 months before
the claim or PHP 1,000. Because the hosted Service is free during beta, this may
be zero. Some jurisdictions do not allow certain limitations, so parts of this
section may not apply to you.

## 12. Indemnity

You agree to indemnify and hold harmless TxtFlow and its officers, employees, and
suppliers from claims, damages, liabilities, and expenses arising from:

- Your messages or content.
- Your violation of these Terms or law.
- Your violation of carrier rules or recipient consent.
- Your misuse of the Service or another person's data.

## 13. Suspension and termination

We may suspend or terminate access if we reasonably believe you:

- Violated these Terms or law.
- Created a security, abuse, or carrier risk.
- Used the Service for spam or unlawful messages.
- Failed to pay applicable fees (none currently).

You may stop using the Service at any time. You can request account deletion by
contacting support. Removing a device revokes its token. We may retain limited
records as required by law or for security.

## 14. Changes to these Terms

We may update these Terms as the Service changes. We will update the "Last
updated" date and provide notice for material changes where appropriate.
Continued use after the effective date means you accept the revised Terms.

## 15. Governing law

These Terms are governed by the laws of the Republic of the Philippines, without
regard to conflict-of-law rules. Disputes will be brought in the competent courts
of the Philippines, unless applicable consumer law requires otherwise.

## 16. Contact

Questions about these Terms: `legal@txtflow.app`

Support: `support@txtflow.app`

Privacy: `privacy@txtflow.app`

See also our [Privacy Policy](/privacy).
