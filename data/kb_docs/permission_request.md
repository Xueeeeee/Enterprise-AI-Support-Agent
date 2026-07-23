# Shared Folder and Drive Permission Request

**Document ID:** KB-1007
**Category:** Access Management
**Owner:** Identity & Access Management Team
**Last Updated:** March 25, 2026

---

## Background

Employees may require access to shared folders, network drives, SharePoint sites, or cloud storage to perform their job responsibilities. Access is granted according to the principle of least privilege and requires approval from the designated data owner.

---

## Prerequisites

Before requesting access:

- Confirm the folder or site exists.
- Verify that your manager approves the request.
- Identify the business owner of the resource.

---

## Resolution Steps

**Request Access**

1. Open the IT Service Portal.
2. Select **Access Request**.
3. Choose the resource type.
4. Enter the folder path or SharePoint URL.
5. Specify Read or Read/Write access.
6. Submit the request.

Access requests typically require approval from the data owner.

---

**Verify Access**

After approval:

1. Sign out of the application.
2. Sign back in.
3. Confirm the resource is accessible.

---

## Common Errors

| Error                            | Possible Cause          | Resolution             |
| -------------------------------- | ----------------------- | ---------------------- |
| Access Denied                    | Approval not completed  | Wait for approval      |
| Folder Not Found                 | Incorrect path          | Verify folder location |
| Permission Inherited Incorrectly | Group membership issue  | Contact IAM Team       |
| SharePoint Error 403             | Missing site permission | Submit access request  |

---

## Escalation Path

Escalate if:

- Access is still unavailable after approval.
- Permissions disappear unexpectedly.
- Multiple employees lose access.

Include:

- Username
- Resource name
- Requested permission level
- Approval ticket number
- Screenshot

Priority:

- P2 for individual access issues
- P1 if an entire team loses access

---

## Related Articles

- KB-1002 SSO Login
- KB-1006 Software License Request
