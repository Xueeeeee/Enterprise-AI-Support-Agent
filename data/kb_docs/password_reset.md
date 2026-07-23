# Password Reset

**Document ID:** KB-1003  
**Category:** Identity & Access Management  
**Owner:** Corporate IT Service Desk  
**Last Updated:** March 12, 2026

---

## Background

Employees can reset their corporate password through the Self-Service Password Portal without contacting IT, provided MFA enrollment is complete.

Passwords expire every 90 days.

---

## Prerequisites

- MFA registered
- Corporate email account
- Active employee status

---

## Resolution Steps

1. Visit:

```
https://password.acmecorp.internal
```

2. Click **Forgot Password**.
3. Enter corporate email.
4. Complete MFA verification.
5. Choose a new password.

Password requirements:

- Minimum 12 characters
- Uppercase
- Lowercase
- Number
- Special character

---

## Common Errors

| Error                  | Cause                        | Resolution                  |
| ---------------------- | ---------------------------- | --------------------------- |
| Password Rejected      | Does not meet policy         | Choose stronger password    |
| Password Recently Used | Password history restriction | Select a different password |
| MFA Failed             | Verification unsuccessful    | Retry authentication        |
| Portal Unavailable     | Maintenance                  | Wait and retry              |

---

## Escalation Path

Escalate if:

- User cannot complete MFA.
- Password reset portal is unavailable.
- Account remains inaccessible after successful reset.

Provide:

- Username
- Screenshot
- Error message
- Approximate time

---

## Related Articles

- KB-1004 Account Locked
- KB-1011 MFA Troubleshooting
