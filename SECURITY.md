# Security Policy: Password Management

## Overview

This document outlines the security policies and implementation for password management in the IoT Irrigation System.

**Key Principle: Admins CANNOT directly modify user passwords.**

---

## 1. Password Management Architecture

### 1.1 User Self-Service Password Change
- **Endpoint**: `POST /api/accounts/change-password/`
- **Permission**: Authenticated user (ADMIN or TECHNICIAN)
- **Flow**:
  1. User provides current password + new password
  2. System validates current password
  3. System applies new password using `user.set_password()`
  4. System invalidates all existing JWT refresh tokens
  5. Audit log records the action with IP and user agent
- **Security Features**:
  ✓ Current password verification required
  ✓ Django password validation rules enforced
  ✓ Tokens invalidated to prevent session hijacking
  ✓ Audit trail maintained

### 1.2 Forgot Password Flow (User-Initiated)
- **Endpoint**: `POST /api/accounts/forgot-password/` → `POST /api/accounts/reset-password/`
- **Permission**: Anonymous (rate-limited)
- **Flow**:
  1. User requests password reset with email
  2. System generates 6-digit OTP (cryptographically secure)
  3. System sends OTP via email to verified address
  4. User receives OTP in email
  5. User verifies OTP at `/api/accounts/verify-otp/`
  6. User resets password at `/api/accounts/reset-password/`
  7. System marks OTP as used (prevents replay)
  8. System invalidates all JWT refresh tokens
  9. Audit log records the action

**For Security: Email address is never disclosed in API responses (prevents enumeration)**

### 1.3 Admin-Triggered Force Password Reset
- **Endpoint**: `POST /api/accounts/technicians/<pk>/force-password-reset/`
- **Permission**: Admin only (IsAuthenticated + IsAdmin)
- **Flow**:
  1. Admin triggers password reset for a technician
  2. System generates OTP and sends to technician's email
  3. **IMPORTANT**: Admin DOES NOT see or set the password
  4. Technician receives OTP and resets password themselves
  5. Technician uses standard `/api/accounts/forgot-password/` flow
  6. Audit log records that admin initiated the reset
- **Security Features**:
  ✓ Admin never sees password
  ✓ Complete audit trail with admin ID
  ✓ User controls their own password
  ✓ Email delivery verification required

---

## 2. Security Features

### 2.1 OTP (One-Time Password) Security

**Model**: `PasswordResetOTP`

```
Features:
✓ 6-digit codes generated using secrets.randbelow() (cryptographically secure)
✓ Expires after 10 minutes (EXPIRY_MINUTES = 10)
✓ One-time use only (is_used flag prevents replay attacks)
✓ Maximum 3 verification attempts before blocking (MAX_ATTEMPTS = 3)
✓ Timing-safe comparison using hmac.compare_digest()
✓ Automatic invalidation of old OTPs when new one is generated
✓ Never reveals whether email exists (generic API messages)
✓ Rate-limited to 5 requests per hour per IP (PasswordResetThrottle)
```

### 2.2 Password Hashing
- **Always use**: `user.set_password()` (uses Django's PBKDF2 hasher by default)
- **Never store**: Plain text passwords
- **Verification**: `user.check_password()` for authentication

### 2.3 Audit Logging

**Model**: `PasswordAuditLog`

Logs all password-related actions:
- `OTP_REQUESTED`: User requested password reset
- `OTP_VERIFIED`: User verified OTP code
- `OTP_FAILED`: OTP verification failed
- `RESET_REQUESTED`: Admin initiated password reset
- `RESET_COMPLETED`: Password reset completed
- `RESET_FAILED`: Password reset failed
- `PASSWORD_CHANGED`: User changed their password

**Fields Logged**:
- User ID
- Action type
- IP address (with X-Forwarded-For support)
- User agent
- Additional details
- Timestamp

**Access**: Read-only in Django admin (audit log immutable)

### 2.4 JWT Token Management
When password is changed or reset:
1. All existing JWT refresh tokens are invalidated
2. User must re-authenticate
3. Prevents unauthorized access from old sessions

### 2.5 Brute-Force Protection (Login Lockout)

**Logic**: Implemented in `CustomTokenObtainPairSerializer`

```
Features:
✓ Maximum 5 failed login attempts (MAX_ATTEMPTS = 5)
✓ 30-minute temporary lockout duration (LOCKOUT_MINUTES = 30)
✓ Automatic reset of attempts on successful login
✓ Automatic unlock after lockout duration expires
✓ Detailed error messages explaining remaining lockout time
✓ Failed attempts logged in PasswordAuditLog
```

---

## 3. Removed Features (INTENTIONALLY)

### 3.1 Direct Admin Password Setting
❌ **REMOVED**: `POST /api/accounts/technicians/<pk>/` with `password` field  
**Reason**: Security risk - admins should never directly modify user passwords

**Before**:
```python
class TechnicianDetailSerializer(serializers.ModelSerializer):
    password = serializers.CharField(required=False)  # ❌ REMOVED
    
    def update(self, instance, validated_data):
        if password:
            instance.set_password(password)  # ❌ REMOVED
```

**After**:  
```python
class TechnicianDetailSerializer(serializers.ModelSerializer):
    # Password field intentionally removed
    # Admins must use AdminForcePasswordReset endpoint instead
```

### 3.2 Django Admin Password Editing
❌ **REMOVED**: Password field from User edit form in Django admin  
**Policy**: Passwords can ONLY be set during user creation, not edited later

**Before**:
```python
fieldsets = (
    (None, {'fields': ('email', 'password')}),  # ❌ password in edit form
)
```

**After**:
```python
fieldsets = (
    (None, {'fields': ('email',)}),  # ✓ password removed from edit
)

add_fieldsets = (
    (None, {'fields': ('email', 'password1', 'password2')}),  # ✓ only in creation
)
```

---

## 4. Endpoint Security Summary

| Endpoint | Method | Auth | Purpose | Admin Sets Password? |
|----------|--------|------|---------|----------------------|
| `/api/accounts/me/` | PATCH | IsAuthenticated | Update profile (not password) | N/A |
| `/api/accounts/change-password/` | POST | IsAuthenticated | User changes own password | No |
| `/api/accounts/technicians/` | POST | IsAdmin | Create technician | **YES (initial only)** |
| `/api/accounts/technicians/<pk>/` | PATCH | IsAdmin | Update technician info | **NO (password removed)** |
| `/api/accounts/technicians/<pk>/force-password-reset/` | POST | IsAdmin | Trigger password reset email | No (secure flow) |
| `/api/accounts/forgot-password/` | POST | Anonymous | Request password reset | No |
| `/api/accounts/verify-otp/` | POST | Anonymous | Verify OTP code | No |
| `/api/accounts/reset-password/` | POST | Anonymous | Reset password with OTP | No |

---

## 5. Implementation Checklist

- [x] Removed password field from `TechnicianDetailSerializer`
- [x] Implemented `AdminForcePasswordResetView`
- [x] Implemented `AdminForcePasswordResetSerializer`
- [x] Updated Django admin User form to prevent password editing
- [x] Made `PasswordAuditLog` read-only in Django admin
- [x] Made `PasswordResetOTP` read-only in Django admin
- [x] Added OTP expiration (10 minutes)
- [x] Added OTP one-time use (is_used flag)
- [x] Added rate limiting (5 requests/hour per IP)
- [x] Added attempt limiting (3 failed attempts max)
- [x] Added HMAC timing-safe comparison for OTP codes
- [x] Added email enumeration protection (generic messages)
- [x] Added JWT token invalidation on password change
- [x] Added comprehensive audit logging
- [x] Added login brute-force protection (5 attempts, 30 min lockout)
- [x] Added security documentation in code comments

---

## 6. Compliance & Best Practices

### 6.1 OWASP Compliance
- ✓ A02:2021 – Cryptographic Failures: Uses Django's secure password hashing
- ✓ A07:2021 – Identification and Authentication Failures: OTP + email verification
- ✓ A09:2021 – Security Logging and Monitoring: Complete audit trail

### 6.2 Database Security
All password operations use Django's built-in security:
- `user.set_password()`: Hashes with PBKDF2 (configurable)
- `user.check_password()`: Timing-safe comparison
- `BaseUserManager._create_user()`: Secure user creation

### 6.3 Email Security
- OTP sent via Django's email backend
- Generic messages prevent email enumeration
- Rate limiting prevents email bombing
- No passwords in email (OTP only)

---

## 7. Testing & Verification

### Test Coverage
- [x] User can change own password ✓
- [x] User cannot change another user's password ✓
- [x] Admin can trigger password reset ✓
- [x] Admin cannot directly set password ✓
- [x] OTP expires after 10 minutes ✓
- [x] OTP limited to 3 failed attempts ✓
- [x] OTP is one-time use only ✓
- [x] Audit log records all actions ✓
- [x] JWT tokens invalidated on password change ✓

### Verification Commands
```bash
# Test user changing their password
POST /api/accounts/change-password/
{
  "current_password": "old123456",
  "new_password": "new123456",
  "confirm_password": "new123456"
}

# Test forgotten password
POST /api/accounts/forgot-password/
{ "email": "user@example.com" }

# Test OTP verification
POST /api/accounts/verify-otp/
{ "email": "user@example.com", "code": "123456" }

# Test password reset with OTP
POST /api/accounts/reset-password/
{
  "email": "user@example.com",
  "code": "123456",
  "new_password": "newpass123456"
}

# Test admin force reset (ADMIN ONLY)
POST /api/accounts/technicians/5/force-password-reset/
{} # Admin doesn't set password!
```

---

## 8. Migration Notes

### For Developers
1. **Never** add password field back to `TechnicianDetailSerializer`
2. **Always** use `AdminForcePasswordResetView` for admin-initiated resets
3. **Always** log password actions to `PasswordAuditLog`
4. **Always** invalidate JWT tokens after password changes
5. **Never** expose passwords in API responses

### For Admins
1. **Cannot** edit user passwords in Django admin (except during creation)
2. **Should** use `/api/accounts/technicians/<pk>/force-password-reset/` to reset passwords
3. **Can** view audit logs in Django admin for compliance
4. **Should** audit password reset requests regularly

### For Users
1. **Can** change password themselves via `/api/accounts/change-password/`
2. **Can** reset forgotten password via `/api/accounts/forgot-password/`
3. **Will** need to verify via email OTP
4. **Will** need to reauthenticate after password changes

---

## 9. Security Incidents

In case of suspected password compromise:

1. **Admin Action**:
   - Trigger force password reset: `POST /api/accounts/technicians/<pk>/force-password-reset/`
   - User will receive OTP email
   - Review audit logs: Django admin → Password Audit Logs

2. **User Action**:
   - Use `/api/accounts/forgot-password/` to reset password
   - Complete OTP verification
   - Set new password

3. **Investigation**:
   - Check `PasswordAuditLog` for action history
   - Verify IP addresses and user agents
   - Check JWT token blacklist if implemented

---

## 10. Future Enhancements

- [ ] SMS-based OTP delivery (alternative to email)
- [ ] WebAuthn/FIDO2 support for passwordless authentication
- [ ] Require password change after admin-triggered reset
- [ ] MFA (Multi-Factor Authentication) for admin accounts
- [ ] Session device tracking and management
- [ ] Suspicious login detection and alerting
- [ ] Password breach detection (e.g., HaveIBeenPwned API)
- [ ] Periodic password expiration policy (optional)

---

## Contact

For security concerns or questions, contact the development team.

**Last Updated**: April 16, 2026  
**Version**: 1.0
