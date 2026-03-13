# Zero-Trust Architecture Guide

**Version:** 1.0
**Status:** Implementation Roadmap

---

## Overview

Zero-trust architecture is a security model based on the principle: **"Never trust, always verify."**

This guide outlines how to implement zero-trust principles in the Antigravity system.

---

## Zero-Trust Principles

### 1. Never Trust, Always Verify

**Current State:**
- API keys trusted if they exist in environment
- Code execution trusted if it passes basic validation

**Zero-Trust Approach:**
- Verify every API key on every request
- Verify every code execution request independently
- Implement request signing and verification

### 2. Assume Breach

**Current State:**
- Assume internal systems are secure
- Trust network is private

**Zero-Trust Approach:**
- Assume every network connection could be compromised
- Encrypt all communications (TLS/HTTPS)
- Verify origins of all requests
- Implement request signing

### 3. Least Privilege Access

**Current State:**
- All tools available to agent
- All sandbox features available

**Zero-Trust Approach:**
- RBAC: Role-Based Access Control
- Tool whitelisting per role
- Sandbox restrictions by role
- Time-bound access tokens

### 4. Segment Everything

**Current State:**
- Monolithic architecture
- No internal segmentation

**Zero-Trust Approach:**
- API Gateway with authentication
- Separate auth service
- Internal service mesh
- Network policies per service

---

## Implementation Phases

### Phase 1: Enhanced Authentication (P3)

#### 1.1 API Key Management

**Goal:** Move from static keys to managed credentials

```python
# engine/src/auth/api_key_manager.py
from datetime import datetime, timedelta, timezone
import secrets
from typing import Optional

class APIKeyManager:
    """Manages API keys with rotation and expiration."""

    def __init__(self):
        self.keys = {}  # In production: use secure key store

    def generate_key(self, name: str, expires_in_days: int = 90) -> str:
        """Generate a new API key with expiration."""
        key = secrets.token_urlsafe(32)
        expiration = datetime.now(timezone.utc) + timedelta(days=expires_in_days)

        self.keys[key] = {
            "name": name,
            "created": datetime.now(timezone.utc),
            "expires": expiration,
            "active": True,
            "last_used": None
        }

        return key

    def verify_key(self, key: str) -> bool:
        """Verify API key is valid and not expired."""
        if key not in self.keys:
            return False

        key_info = self.keys[key]

        # Check expiration
        if key_info["expires"] < datetime.now(timezone.utc):
            return False

        # Check if active
        if not key_info["active"]:
            return False

        # Update last used
        key_info["last_used"] = datetime.now(timezone.utc)

        return True

    def rotate_key(self, old_key: str) -> str:
        """Rotate an API key (retire old, create new)."""
        if old_key not in self.keys:
            raise ValueError("Key not found")

        # Deactivate old key
        self.keys[old_key]["active"] = False

        # Generate new key
        name = self.keys[old_key]["name"]
        return self.generate_key(f"{name}-rotated")

    def get_key_age(self, key: str) -> int:
        """Get age of key in days."""
        if key not in self.keys:
            return None

        created = self.keys[key]["created"]
        age = (datetime.now(timezone.utc) - created).days
        return age

    def require_rotation(self, key: str, max_age_days: int = 90) -> bool:
        """Check if key needs rotation."""
        age = self.get_key_age(key)
        return age and age >= max_age_days
```

#### 1.2 Request Signing

**Goal:** Verify request authenticity using HMAC signatures

```python
# engine/src/auth/request_signing.py
import hmac
import hashlib
import json
from datetime import datetime, timezone

class RequestSigner:
    """Signs and verifies requests using HMAC."""

    def __init__(self, secret: str):
        self.secret = secret.encode()

    def sign_request(self, method: str, path: str, body: dict = None) -> str:
        """Create HMAC signature for request."""
        timestamp = datetime.now(timezone.utc).isoformat()

        # Canonical request format
        canonical = f"{method}|{path}|{timestamp}"

        if body:
            canonical += f"|{json.dumps(body, sort_keys=True)}"

        # Create HMAC
        signature = hmac.new(
            self.secret,
            canonical.encode(),
            hashlib.sha256
        ).hexdigest()

        return f"{signature}|{timestamp}"

    def verify_signature(self, method: str, path: str, signature: str, body: dict = None, max_age_sec: int = 300) -> bool:
        """Verify request signature."""
        try:
            sig, timestamp_str = signature.rsplit("|", 1)
            timestamp = datetime.fromisoformat(timestamp_str)

            # Check age (prevent replay attacks)
            age = (datetime.now(timezone.utc) - timestamp).total_seconds()
            if age > max_age_sec:
                return False

            # Verify signature
            expected_sig = self.sign_request(method, path, body).split("|")[0]
            return hmac.compare_digest(sig, expected_sig)

        except Exception:
            return False
```

### Phase 2: Role-Based Access Control (P3)

#### 2.1 RBAC Implementation

```python
# engine/src/auth/rbac.py
from enum import Enum
from typing import Set

class Role(Enum):
    """Defined roles in the system."""
    ADMIN = "admin"
    OPERATOR = "operator"
    SERVICE = "service"
    GUEST = "guest"

class Permission(Enum):
    """Defined permissions."""
    EXECUTE_CODE = "execute_code"
    CALL_API = "call_api"
    ACCESS_MEMORY = "access_memory"
    MANAGE_KEYS = "manage_keys"
    VIEW_LOGS = "view_logs"

class RolePermissionMatrix:
    """Maps roles to permissions."""

    PERMISSIONS = {
        Role.ADMIN: {
            Permission.EXECUTE_CODE,
            Permission.CALL_API,
            Permission.ACCESS_MEMORY,
            Permission.MANAGE_KEYS,
            Permission.VIEW_LOGS
        },
        Role.OPERATOR: {
            Permission.EXECUTE_CODE,
            Permission.CALL_API,
            Permission.ACCESS_MEMORY,
            Permission.VIEW_LOGS
        },
        Role.SERVICE: {
            Permission.CALL_API,
            Permission.EXECUTE_CODE
        },
        Role.GUEST: {
            Permission.CALL_API
        }
    }

    @classmethod
    def has_permission(cls, role: Role, permission: Permission) -> bool:
        """Check if role has permission."""
        return permission in cls.PERMISSIONS.get(role, set())

    @classmethod
    def get_permissions(cls, role: Role) -> Set[Permission]:
        """Get all permissions for a role."""
        return cls.PERMISSIONS.get(role, set())
```

#### 2.2 Access Control in Tools

```python
# Modified execution_tool.py with RBAC
from src.auth.rbac import RBAC, Permission, Role

def run_python_code(code: str, role: Role = Role.GUEST, timeout: Optional[int] = None) -> str:
    """Execute Python code with role-based restrictions."""

    # Check permission
    if not RBAC.has_permission(role, Permission.EXECUTE_CODE):
        return "Error: User does not have permission to execute code"

    # Additional restrictions based on role
    if role == Role.GUEST:
        # Stricter validation for guest
        if len(code) > 1000:
            return "Error: Guest code limit is 1000 characters"

    # ... rest of function
```

### Phase 3: Segmentation & Isolation (Future)

#### 3.1 API Gateway

```yaml
# api_gateway.yaml - future architecture
apiVersion: v1
kind: Gateway
metadata:
  name: antigravity-gateway

spec:
  selector:
    istio: ingressgateway

  servers:
  - port:
      number: 443
      name: https
      protocol: HTTPS
    tls:
      mode: SIMPLE
      credentialName: api-cert
    hosts:
    - "api.antigravity.local"

  # Authentication required
  - port:
      number: 8080
      name: internal
      protocol: HTTP
    hosts:
    - "*.antigravity.svc.cluster.local"
```

#### 3.2 Service Mesh

```yaml
# Virtual Service for Antigravity
apiVersion: networking.istio.io/v1beta1
kind: VirtualService
metadata:
  name: agent

spec:
  hosts:
  - agent
  http:
  - match:
    - sourceLabels:
        role: admin
    timeout: 30s
    retries:
      attempts: 3

  - match:
    - sourceLabels:
        role: operator
    timeout: 20s
    retries:
      attempts: 2

  - timeout: 10s
    retries:
      attempts: 1
```

---

## Trust Boundaries

### Current Architecture

```
┌─────────────────────────────────────────┐
│        Single Trust Boundary             │
│  (Everything inside is trusted)          │
│                                          │
│  ┌──────────┐  ┌──────────┐             │
│  │   Agent  │──│  Tools   │             │
│  └──────────┘  └──────────┘             │
│       │              │                   │
│       └──────────────┴─────┐             │
│                            │             │
│                      ┌─────────────┐     │
│                      │  External   │     │
│                      │   APIs      │     │
│                      └─────────────┘     │
└─────────────────────────────────────────┘
                  ↓ BREACH
        Everything is compromised
```

### Zero-Trust Architecture

```
           ┌─────────────────┐
           │   User Request  │
           └────────┬────────┘
                    │ Verify: TLS, Auth
                    ▼
           ┌─────────────────┐
           │ API Gateway     │
           │ (Auth Service)  │
           └────────┬────────┘
                    │ Verify: JWT, Signature
                    ▼
    ┌──────────────────────────────────┐
    │      Agent (with Role)           │
    │  ┌────────────────────────────┐  │
    │  │  Task Validation           │  │
    │  │  - Permission check        │  │
    │  │  - Rate limit check        │  │
    │  │  - Input validation        │  │
    │  └─────────────┬──────────────┘  │
    │                ▼                  │
    │  ┌────────────────────────────┐  │
    │  │  Tool Execution            │  │
    │  │  - Sign request            │  │
    │  │  - Verify response         │  │
    │  │  - Log access              │  │
    │  └─────────────┬──────────────┘  │
    └────────────────┼─────────────────┘
                     │ Verify: Signature, TLS
                     ▼
           ┌─────────────────┐
           │  External API   │
           │  (Encrypted)    │
           └─────────────────┘
```

---

## Defense in Depth

### Layer 1: Perimeter

```
┌─────────────────────────────────────────┐
│  TLS/HTTPS                              │
│  • Encryption in transit                │
│  • Certificate verification             │
└─────────────────────────────────────────┘
```

### Layer 2: Authentication

```
┌─────────────────────────────────────────┐
│  Multi-factor Authentication            │
│  • API key verification                 │
│  • Request signing (HMAC)               │
│  • Token expiration                     │
└─────────────────────────────────────────┘
```

### Layer 3: Authorization

```
┌─────────────────────────────────────────┐
│  Role-Based Access Control              │
│  • Role verification                    │
│  • Permission checking                  │
│  • Resource-level access                │
└─────────────────────────────────────────┘
```

### Layer 4: Execution

```
┌─────────────────────────────────────────┐
│  Input Validation                       │
│  • Task validation                      │
│  • Code validation                      │
│  • Path validation                      │
│  • Rate limiting                        │
└─────────────────────────────────────────┘
```

### Layer 5: Audit

```
┌─────────────────────────────────────────┐
│  Comprehensive Logging                  │
│  • All access logged                    │
│  • All API calls tracked                │
│  • All errors recorded                  │
└─────────────────────────────────────────┘
```

---

## Implementation Roadmap

### Phase 1: Enhanced Authentication (Current)
- ✅ API key expiration
- ✅ Request signing (HMAC)
- ✅ Signature verification

**Timeline:** 2 weeks | **Effort:** Medium

### Phase 2: RBAC (Current)
- ✅ Role definitions
- ✅ Permission matrix
- ✅ Tool-level access control

**Timeline:** 2 weeks | **Effort:** Medium

### Phase 3: Service Mesh (Future)
- ⏳ API Gateway implementation
- ⏳ Internal service authentication
- ⏳ Network policies

**Timeline:** 4-6 weeks | **Effort:** High

### Phase 4: Advanced Security (Future)
- ⏳ Behavioral anomaly detection
- ⏳ Real-time threat response
- ⏳ Advanced audit analytics

**Timeline:** 6-8 weeks | **Effort:** High

---

## Quick Implementation Checklist

- [ ] Implement APIKeyManager
- [ ] Implement RequestSigner
- [ ] Add RBAC system
- [ ] Update tools with permission checks
- [ ] Add role to API contracts
- [ ] Update audit logging to include role
- [ ] Document role assignments
- [ ] Test RBAC enforcement
- [ ] Setup monitoring for denied access
- [ ] Create runbook for role management

---

## Resources

- **NIST Zero Trust Architecture:** https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf
- **Google BeyondCorp:** https://cloud.google.com/solutions/beyondcorp
- **Zero Trust Model (Forrester):** https://www.forrester.com/report/The+Zero+Trust+eXtended+Platform

---

**Status:** Ready for Phase 1 implementation
**Last Updated:** 2026-03-13
**Next Review:** 2026-06-13
