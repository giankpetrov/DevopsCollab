"""
Role-Based Access Control (RBAC) for Antigravity Agent

Implements fine-grained permission system for tools and operations.

Usage:
    from src.auth.rbac import RBAC, Role, Permission

    # Check permission
    if RBAC.has_permission(Role.OPERATOR, Permission.EXECUTE_CODE):
        # Allow operation
        pass
    else:
        # Deny operation
        raise PermissionError("User does not have permission")
"""

from enum import Enum
from typing import Set, Optional, List
from dataclasses import dataclass
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class Role(Enum):
    """Defined roles in the system."""
    ADMIN = "admin"
    OPERATOR = "operator"
    SERVICE = "service"
    VIEWER = "viewer"


class Permission(Enum):
    """Defined permissions/capabilities."""
    # Code execution
    EXECUTE_CODE = "execute_code"
    EXECUTE_SANDBOX = "execute_sandbox"

    # API access
    CALL_GEMINI = "call_gemini"
    CALL_OPENAI = "call_openai"
    CALL_MCP = "call_mcp"

    # Memory access
    READ_MEMORY = "read_memory"
    WRITE_MEMORY = "write_memory"
    DELETE_MEMORY = "delete_memory"

    # System access
    VIEW_LOGS = "view_logs"
    VIEW_METRICS = "view_metrics"
    MANAGE_KEYS = "manage_keys"
    MANAGE_CONFIG = "manage_config"

    # Administrative
    MANAGE_USERS = "manage_users"
    MANAGE_ROLES = "manage_roles"


class RolePermissionMatrix:
    """
    Maps roles to their allowed permissions.

    Implements principle of least privilege:
    - ADMIN: Full access to all operations
    - OPERATOR: Execute code, call APIs, read memory
    - SERVICE: Limited to specific APIs and execution
    - VIEWER: Read-only access to logs and metrics
    """

    PERMISSIONS = {
        Role.ADMIN: {
            # Code execution
            Permission.EXECUTE_CODE,
            Permission.EXECUTE_SANDBOX,

            # API access
            Permission.CALL_GEMINI,
            Permission.CALL_OPENAI,
            Permission.CALL_MCP,

            # Memory
            Permission.READ_MEMORY,
            Permission.WRITE_MEMORY,
            Permission.DELETE_MEMORY,

            # System
            Permission.VIEW_LOGS,
            Permission.VIEW_METRICS,
            Permission.MANAGE_KEYS,
            Permission.MANAGE_CONFIG,

            # Admin
            Permission.MANAGE_USERS,
            Permission.MANAGE_ROLES,
        },

        Role.OPERATOR: {
            # Code execution (full)
            Permission.EXECUTE_CODE,
            Permission.EXECUTE_SANDBOX,

            # API access (all)
            Permission.CALL_GEMINI,
            Permission.CALL_OPENAI,
            Permission.CALL_MCP,

            # Memory (read only)
            Permission.READ_MEMORY,

            # System (view only)
            Permission.VIEW_LOGS,
            Permission.VIEW_METRICS,
        },

        Role.SERVICE: {
            # Code execution (sandbox only)
            Permission.EXECUTE_SANDBOX,

            # API access (specific)
            Permission.CALL_GEMINI,
            Permission.CALL_OPENAI,

            # Memory (no access)

            # System (no access)
        },

        Role.VIEWER: {
            # View only
            Permission.VIEW_LOGS,
            Permission.VIEW_METRICS,
        },
    }

    @classmethod
    def has_permission(cls, role: Role, permission: Permission) -> bool:
        """
        Check if role has specific permission.

        Args:
            role: User role
            permission: Required permission

        Returns:
            True if permitted, False otherwise
        """
        return permission in cls.PERMISSIONS.get(role, set())

    @classmethod
    def get_permissions(cls, role: Role) -> Set[Permission]:
        """
        Get all permissions for a role.

        Args:
            role: User role

        Returns:
            Set of allowed permissions
        """
        return cls.PERMISSIONS.get(role, set())


@dataclass
class AccessControlContext:
    """Context for access control decisions."""
    role: Role
    user_id: str
    timestamp: datetime
    operation: str
    resource: Optional[str] = None
    metadata: Optional[dict] = None


class RBAC:
    """
    Role-Based Access Control implementation.

    Features:
    - Permission checking
    - Access logging
    - Audit trail
    - Compliance reporting
    """

    # Access log for audit trail
    _access_log: List[AccessControlContext] = []

    @classmethod
    def check_permission(
        cls,
        role: Role,
        permission: Permission,
        user_id: str = "system",
        operation: str = "",
        resource: str = ""
    ) -> bool:
        """
        Check if user has required permission.

        Args:
            role: User role
            permission: Required permission
            user_id: User identifier
            operation: Operation being performed
            resource: Resource being accessed

        Returns:
            True if permitted
        """
        allowed = RolePermissionMatrix.has_permission(role, permission)

        # Log access attempt
        context = AccessControlContext(
            role=role,
            user_id=user_id,
            timestamp=datetime.now(timezone.utc),
            operation=operation,
            resource=resource
        )
        cls._access_log.append(context)

        # Log result
        if allowed:
            logger.info(f"✓ Access granted: {user_id} - {permission.value}")
        else:
            logger.warning(f"✗ Access denied: {user_id} - {permission.value}")

        return allowed

    @classmethod
    def require_permission(
        cls,
        role: Role,
        permission: Permission,
        user_id: str = "system",
        operation: str = "",
        resource: str = ""
    ) -> None:
        """
        Require permission, raise error if not allowed.

        Args:
            role: User role
            permission: Required permission
            user_id: User identifier
            operation: Operation being performed
            resource: Resource being accessed

        Raises:
            PermissionError: If permission denied
        """
        if not cls.check_permission(role, permission, user_id, operation, resource):
            raise PermissionError(
                f"User '{user_id}' (role: {role.value}) lacks permission: {permission.value}"
            )

    @classmethod
    def get_access_log(cls) -> List[AccessControlContext]:
        """Get access control log for audit."""
        return cls._access_log.copy()

    @classmethod
    def clear_access_log(cls) -> None:
        """Clear access log (use sparingly, for testing)."""
        cls._access_log.clear()

    @classmethod
    def get_audit_report(cls, role: Role) -> dict:
        """
        Generate audit report for a role.

        Args:
            role: Role to audit

        Returns:
            Audit report dictionary
        """
        return {
            "role": role.value,
            "permissions": [p.value for p in RolePermissionMatrix.get_permissions(role)],
            "permission_count": len(RolePermissionMatrix.get_permissions(role))
        }


# Decorator for permission checking
def require_role(required_role: Role, required_permission: Permission):
    """
    Decorator for functions requiring specific role/permission.

    Usage:
        @require_role(Role.OPERATOR, Permission.EXECUTE_CODE)
        def execute_code(code: str):
            pass

    Args:
        required_role: Minimum required role
        required_permission: Required permission
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Get role from context or use viewer role
            role = kwargs.get('role', Role.VIEWER)

            # Check permission
            RBAC.require_permission(
                role,
                required_permission,
                operation=func.__name__
            )

            # Call function
            return func(*args, **kwargs)

        return wrapper
    return decorator


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("=" * 60)
    print("RBAC System - Permission Matrix")
    print("=" * 60)

    # Display permission matrix
    for role in Role:
        permissions = RolePermissionMatrix.get_permissions(role)
        print(f"\n{role.value.upper()} ({len(permissions)} permissions):")
        for perm in sorted(permissions, key=lambda p: p.value):
            print(f"  ✓ {perm.value}")

    # Test permission checks
    print("\n" + "=" * 60)
    print("Testing Permission Checks")
    print("=" * 60)

    test_cases = [
        (Role.ADMIN, Permission.EXECUTE_CODE, True),
        (Role.OPERATOR, Permission.EXECUTE_CODE, True),
        (Role.OPERATOR, Permission.MANAGE_KEYS, False),
        (Role.SERVICE, Permission.EXECUTE_SANDBOX, True),
        (Role.SERVICE, Permission.EXECUTE_CODE, False),
        (Role.VIEWER, Permission.VIEW_LOGS, True),
        (Role.VIEWER, Permission.EXECUTE_CODE, False),
    ]

    for role, permission, expected in test_cases:
        result = RBAC.check_permission(role, permission)
        status = "✓" if result == expected else "✗"
        print(f"{status} {role.value:10} + {permission.value:20} = {result} (expected: {expected})")

    print("\n" + "=" * 60)
    print("Access Control Log")
    print("=" * 60)
    log = RBAC.get_access_log()
    print(f"Total access checks: {len(log)}")
    for entry in log[-3:]:  # Show last 3
        print(f"  {entry.timestamp} - {entry.user_id} ({entry.role.value})")

    print("\n" + "=" * 60)
    print("✓ RBAC System Initialized")
    print("=" * 60)
