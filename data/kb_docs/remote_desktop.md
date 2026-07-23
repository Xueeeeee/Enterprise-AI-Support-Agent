# Remote Desktop Connection

**Document ID:** KB-1013
**Category:** Remote Access
**Owner:** Infrastructure Operations Team
**Last Updated:** April 5, 2026

---

## Background

Employees may use Remote Desktop (RDP) to securely connect to corporate workstations or virtual desktops while working remotely.

Remote Desktop access requires an active VPN connection.

---

## Prerequisites

- Corporate VPN connected.
- Remote Desktop access approved.
- Target computer is powered on.
- Firewall policies allow RDP connections.

---

## Resolution Steps

1. Connect to the corporate VPN.
2. Launch Remote Desktop Client.
3. Enter the assigned hostname.
4. Authenticate using your corporate credentials.
5. Complete MFA if prompted.

---

**Unable to Connect**

1. Verify VPN connection.
2. Confirm target computer is online.
3. Verify hostname.
4. Retry connection.

---

## Common Errors

| Error                     | Possible Cause         | Resolution                    |
| ------------------------- | ---------------------- | ----------------------------- |
| Remote Computer Not Found | Incorrect hostname     | Verify computer name          |
| Authentication Failed     | Incorrect credentials  | Reset password                |
| Connection Timed Out      | VPN disconnected       | Reconnect VPN                 |
| Access Denied             | RDP permission missing | Request Remote Desktop access |

---

## Escalation Path

Escalate if:

- VPN is connected but RDP consistently fails.
- Target workstation is unreachable.
- Multiple employees report Remote Desktop failures.

Include:

- Username
- Target hostname
- VPN status
- Screenshot
- Timestamp

Priority:

- P2 for one employee
- P1 for widespread remote access outages

---

## Related Articles

- KB-1001 VPN Setup
- KB-1007 Shared Folder Permissions
