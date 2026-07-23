# Multi-Factor Authentication (MFA) Troubleshooting

**Document ID:** KB-1011
**Category:** Identity & Access Management
**Owner:** Identity Platform Team
**Last Updated:** March 30, 2026

---

## Background

Acme Corporation requires Multi-Factor Authentication (MFA) for all employees accessing corporate applications, VPN services, and cloud resources. MFA provides an additional layer of security by requiring users to verify their identity using a registered authentication device.

Supported authentication methods include:

- Microsoft Authenticator
- Google Authenticator
- SMS Verification
- Hardware Security Key

---

## Prerequisites

Before troubleshooting:

- Your corporate account is active.
- Your mobile device has internet connectivity.
- The authenticator application is installed.
- Your device time is synchronized automatically.

---

## Resolution Steps

**MFA notification not received**

1. Confirm your phone has internet access.
2. Open the authenticator application manually.
3. Refresh pending approval requests.
4. Retry signing in.

---

**Verification code invalid**

1. Enable automatic date and time on your mobile device.
2. Restart the authenticator application.
3. Generate a new verification code.
4. Retry authentication.

---

**Lost or replaced mobile device**

1. Contact the IT Service Desk.
2. Complete identity verification.
3. Register a new authentication device.
4. Remove the old device from your account.

---

## Common Errors

| Error                          | Possible Cause         | Resolution                  |
| ------------------------------ | ---------------------- | --------------------------- |
| MFA Timeout                    | Approval expired       | Retry login                 |
| Invalid Verification Code      | Device clock incorrect | Synchronize device time     |
| Device Not Registered          | New phone              | Register device             |
| Push Notification Not Received | Network issue          | Open authenticator manually |

---

## Escalation Path

Escalate if:

- The registered device is permanently unavailable.
- MFA enrollment fails repeatedly.
- Multiple employees cannot complete MFA.

Include:

- Username
- Authentication method
- Mobile device type
- Screenshot of the error
- Approximate time

Priority:

- P2 for individual users
- P1 if authentication service is unavailable

---

## Related Articles

- KB-1002 SSO Login
- KB-1003 Password Reset
- KB-1004 Locked User Account
