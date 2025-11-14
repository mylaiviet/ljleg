# CredentialMate Production Login - Credentials & Access Guide

**Production URL**: https://credentialmate.com

---

## Quick Start

### Login URL
```
https://credentialmate.com/login
```

### Test Credentials

| Email | Password | Role | Status |
|-------|----------|------|--------|
| admin@test.com | TestPass123! | admin | Active |
| provider@test.com | TestPass123! | provider | Active |
| testuser@test.com | TestPass123! | provider | Active |
| blueshift@test.com | TestPass123! | admin | Active |

---

## How to Login

1. **Navigate to**: https://credentialmate.com/login
2. **Enter Email**: Use any email from the table above
3. **Enter Password**: TestPass123!
4. **Click Login**
5. **Expected Result**: Redirects to dashboard with user profile loaded

---

## What You Can Do After Login

### Admin Users
- Access admin panel
- Manage users
- View system settings
- Access governance and compliance reports

### Provider Users
- View your profile
- Upload documents and medical licenses
- Track CME activities and compliance
- View compliance status across states

---

## If Login Fails

### Problem: "Incorrect email or password"
- Verify you're entering the exact email from the table above
- Password is case-sensitive: `TestPass123!` (with exclamation mark)
- Verify you're on production site: https://credentialmate.com (not localhost)

### Problem: "User not found"
- The user may not exist in the production database
- Try one of the verified credentials above
- Contact support if you need additional test users

### Problem: Page won't load
- Check your internet connection
- Try in an incognito/private browser window
- Clear browser cache and cookies
- Try a different browser

---

## Technical Details

### API Endpoint
```
POST https://credentialmate.com/api/auth/login
Content-Type: application/json

{
  "email": "admin@test.com",
  "password": "TestPass123!"
}
```

### Response (Success - 200 OK)
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Token Expiration
- **Access Token**: 30 minutes
- **Refresh Token**: 7 days
- Tokens stored in browser localStorage automatically

---

## Recent Fix

**Issue**: Production login was failing with "Incorrect email or password" even with correct credentials.

**Root Cause**: bcrypt/passlib compatibility issue in the backend container.

**Solution**: Added bcrypt fallback in password verification (deployed 2025-11-11).

**Status**: RESOLVED - Login fully functional

---

## Support

### For Login Issues
1. Check credentials above
2. Clear browser cache
3. Try incognito mode
4. Contact support with error message

### For Feature Issues
- Submit issue through app support menu
- Include your user email
- Describe steps to reproduce

---

## Security Notes

- Never share your password
- Tokens are stored securely in browser
- Always use HTTPS (https://credentialmate.com)
- Clear cookies when using shared computers

---

**Last Updated**: 2025-11-11
**Status**: Production Ready
