# Single Sign-On (SSO) Login Troubleshooting

**Document ID:** KB-1002  
**Category:** Identity & Access Management  
**Owner:** Identity Platform Team  
**Last Updated:** March 20, 2026

---

## Background

Acme Corporation uses Single Sign-On (SSO) to provide employees with secure access to enterprise applications using one corporate identity.

Supported applications include:

- Jira
- GitLab
- Workday
- Microsoft 365
- Salesforce

Authentication is managed through the Corporate Identity Portal.

---

## Prerequisites

Before troubleshooting:

- Corporate account is active.
- Password has not expired.
- MFA is configured.
- Browser cookies are enabled.

---

## Resolution Steps

**Login loop**

1. Close all browser windows.
2. Clear browser cookies for:

```
login.acmecorp.internal
```

3. Open a new browser session.
4. Navigate to the application again.

---

**Invalid credentials**

1. Verify email format.
2. Confirm password.
3. Reset password if necessary.

---

**Blank login page**

1. Disable browser extensions.
2. Try Incognito mode.
3. Try another supported browser.

---

## Common Errors

| Error           | Cause                          | Resolution     |
| --------------- | ------------------------------ | -------------- |
| Redirect Loop   | Cached authentication cookie   | Clear cookies  |
| Invalid Session | Expired login session          | Sign in again  |
| Unauthorized    | Missing application permission | Request access |
| 403 Forbidden   | Identity policy restriction    | Contact IT     |

---

## Escalation Path

Escalate if:

- Multiple users experience login failures.
- Authentication service is unavailable.
- Identity provider returns server errors.

Required information:

- Username
- Browser
- Timestamp
- Screenshot
- Application name

---

## Related Articles

- KB-1001 VPN Setup
- KB-1003 Password Reset
