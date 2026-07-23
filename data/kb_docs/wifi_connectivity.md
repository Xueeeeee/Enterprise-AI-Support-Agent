# Corporate Wi-Fi Connectivity

**Document ID:** KB-1010
**Category:** Network Services
**Owner:** Corporate Network Operations
**Last Updated:** March 28, 2026

---

## Background

Employees working in corporate offices should connect to the secure wireless network **ACME-CORP**. Guest devices should use the **ACME-GUEST** network.

Corporate Wi-Fi uses WPA2 Enterprise authentication with Single Sign-On.

---

## Prerequisites

Before connecting:

- Corporate account is active.
- Wireless adapter is enabled.
- Device has current security updates.

---

## Resolution Steps

**Connect to Wi-Fi**

1. Select **ACME-CORP**.
2. Enter your corporate email.
3. Complete SSO authentication.
4. Approve MFA request.
5. Verify internet connectivity.

---

**Connection Problems**

1. Forget the wireless network.
2. Reconnect.
3. Restart Wi-Fi adapter.
4. Restart the computer.
5. Retry authentication.

---

## Common Errors

| Error                 | Possible Cause        | Resolution                          |
| --------------------- | --------------------- | ----------------------------------- |
| Authentication Failed | Incorrect credentials | Verify password                     |
| No Internet           | DHCP issue            | Renew IP address                    |
| Network Not Found     | Wireless disabled     | Enable Wi-Fi                        |
| Limited Connectivity  | Access point issue    | Move closer to another access point |

---

## Escalation Path

Escalate if:

- Multiple employees cannot connect.
- Wi-Fi repeatedly disconnects.
- Entire office loses connectivity.

Include:

- Office location
- Device name
- Operating system
- SSID
- Screenshot
- Approximate time

Priority:

- P2 for localized issues
- P1 for office-wide outages

---

## Related Articles

- KB-1001 VPN Setup
- KB-1002 SSO Login
