# Security Checklist for Antigravity-Based Projects

Use this checklist when starting a new project based on the Antigravity template.

---

## 🚀 Before First Deployment

### Secrets & Environment
- [ ] Never commit `.env` files (verify in `.gitignore`)
- [ ] All API keys use environment variables
- [ ] Docker secrets instead of environment variables (production)
- [ ] Rotate API keys every 90 days
- [ ] Document which secrets are required
- [ ] Create `.env.example` with dummy values

### Code Execution Safety
- [ ] If using `run_python_code()`, understand the security implications
- [ ] Whitelist allowed Python modules
- [ ] Implement code review before execution
- [ ] Set realistic timeout values (not unlimited)
- [ ] Monitor resource usage during execution

### Dependencies
- [ ] Pin all dependency versions (use `==`, not `>=`)
- [ ] Run `safety check` on requirements
- [ ] Run `bandit` for Python security
- [ ] Document dependency update schedule
- [ ] Test updates before deploying

### API Security
- [ ] All external API calls use HTTPS
- [ ] Validate API URLs before connecting
- [ ] Add request timeouts (see `openai_proxy.py:60`)
- [ ] Implement retry logic with exponential backoff
- [ ] Log API calls (but sanitize sensitive data)

---

## 🔒 Development Setup

### Pre-Commit Hooks
```bash
# Copy this to .git/hooks/pre-commit
#!/bin/bash
set -e

# Don't commit .env files
git diff --cached --name-only | grep '\.env' && echo "❌ Cannot commit .env files" && exit 1

# Don't commit API keys
git diff --cached | grep -i "api.key\|api_key\|password" && echo "⚠️ Possible secret in commit" && exit 1

echo "✅ Pre-commit checks passed"
```

### Local Development
```bash
# Install security tools
pip install bandit safety pre-commit

# Run local security scans
bandit -r engine/ cli/
safety check

# Setup pre-commit hooks
pre-commit install
```

---

## 🐳 Docker & Deployment

### Image Security
- [ ] Use slim Python image (not full)
- [ ] Run as non-root user (USER directive)
- [ ] Minimal layer count (use multi-stage build)
- [ ] No `apt-get update` without cleanup
- [ ] Scan image with `docker scan` or Trivy

### Runtime Security
- [ ] Set resource limits (CPU, memory)
- [ ] Use read-only filesystem where possible
- [ ] Don't run privileged mode
- [ ] Mount volumes read-only if possible
- [ ] Set security context properly

### Docker Compose (Development)
```yaml
version: '3.8'
services:
  agent:
    build: .
    container_name: antigravity-agent
    # ✅ DO: Use .env file for secrets
    env_file: .env
    # ❌ DON'T: Hardcode secrets or DEBUG_MODE
    environment:
      - DEBUG_MODE=false
    # ✅ DO: Run as non-root
    user: "1000:1000"
    # ✅ DO: Set resource limits
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 512M
        reservations:
          cpus: '0.5'
          memory: 256M
    volumes:
      - ./artifacts:/app/artifacts
    # ✅ DO: Don't auto-restart in dev
    restart: "no"
```

### Kubernetes (Production)
- [ ] Use Secrets instead of ConfigMaps for sensitive data
- [ ] Set resource requests/limits
- [ ] Enable network policies
- [ ] Use read-only root filesystem
- [ ] Set security context (runAsNonRoot: true)

---

## 📊 Input Validation

### User Tasks/Prompts
```python
# ✅ DO: Validate user input
def validate_user_task(task: str) -> bool:
    if not task or len(task) > 5000:
        return False
    # Block prompt injection patterns
    if re.search(r'(ignore|override|system prompt)', task, re.I):
        return False
    return True

# ❌ DON'T: Pass unchecked input to LLM
# agent.run(user_input)  # ← Bad

# ✅ DO: Validate first
if validate_user_task(user_input):
    agent.run(user_input)
```

### File Paths
```python
# ❌ DON'T: Trust user path
# workspace = Path(user_workspace_input)

# ✅ DO: Validate and resolve paths
workspace = Path(user_workspace_input).resolve()
try:
    workspace.relative_to(Path.home())  # Must be under home
except ValueError:
    raise ValueError("Path must be under home directory")
```

### Code Execution
```python
# ❌ DON'T: Execute arbitrary code
# exec(user_code)

# ✅ DO: Whitelist operations
import ast
tree = ast.parse(user_code)
for node in ast.walk(tree):
    if isinstance(node, ast.Import):
        for alias in node.names:
            if alias.name not in ALLOWED_MODULES:
                raise ValueError(f"Module {alias.name} not allowed")
```

---

## 🔍 Logging & Monitoring

### What to Log
- [ ] Tool execution (with timing, but not sensitive args)
- [ ] API calls and responses (redact secrets)
- [ ] Errors and exceptions
- [ ] Authentication/authorization events
- [ ] Configuration changes

### What NOT to Log
- ❌ API keys or tokens
- ❌ User passwords
- ❌ Full request/response bodies
- ❌ Database connection strings
- ❌ PII without encryption

### Example Logging
```python
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

def log_tool_call(tool_name: str, duration: float, success: bool):
    """Log tool execution without exposing secrets."""
    logger.info(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "event": "tool_executed",
        "tool": tool_name,
        "duration_ms": duration * 1000,
        "success": success
        # NO: args, results, api_keys, tokens
    }))
```

---

## 🔐 Special Cases: MCP Servers

### Configuration Safety
```json
// ✅ DO: Use environment variable injection
{
  "servers": [
    {
      "name": "github",
      "transport": "stdio",
      "command": "npx",
      "args": ["@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_TOKEN": "${GITHUB_TOKEN}"
      }
    }
  ]
}

// ❌ DON'T: Hardcode secrets
// "env": { "GITHUB_TOKEN": "ghp_abc123..." }
```

### File Permissions
```bash
# Restrict MCP config file
chmod 600 mcp_servers.json

# Verify no secrets in git
git ls-tree -r HEAD | grep mcp_servers.json
# Should return nothing
```

---

## 🧪 Testing Security

### Unit Tests
```python
# tests/test_security.py
import pytest
from tools.execution_tool import run_python_code

def test_blocks_os_import():
    """Ensure dangerous imports are blocked."""
    result = run_python_code("import os; os.system('ls')")
    assert "restricted" in result.lower()

def test_blocks_file_write():
    """Ensure file writes are blocked."""
    result = run_python_code("open('/etc/passwd', 'w')")
    assert "restricted" in result.lower()

def test_respects_timeout():
    """Ensure timeout is enforced."""
    result = run_python_code("while True: pass", timeout=1)
    assert "timed out" in result.lower()
```

### Integration Tests
```bash
# Run security scanning
bandit -r engine/ cli/ --exit-code error

# Check for secrets
truffleHog filesystem . --json | grep -q '"True"' && exit 1

# Verify dependencies
safety check --json
```

---

## 📋 Regular Maintenance

### Weekly
- [ ] Check logs for anomalies
- [ ] Review recent commits for security issues
- [ ] Monitor API usage (costs, rate limits)

### Monthly
- [ ] Run `safety check` on dependencies
- [ ] Review and update security policies
- [ ] Check for abandoned dependencies
- [ ] Test disaster recovery procedures

### Quarterly
- [ ] Rotate API keys
- [ ] Update all dependencies
- [ ] Run full security audit
- [ ] Review access logs and permissions
- [ ] Test backup/restore procedures

### Annually
- [ ] Full penetration test
- [ ] Security training for team
- [ ] Update threat model
- [ ] Review compliance requirements

---

## 🚨 Incident Response

### If API Key is Compromised
1. [ ] Immediately rotate the key in your platform
2. [ ] Revoke old key
3. [ ] Update `.env` with new key
4. [ ] Restart all services
5. [ ] Review recent logs for misuse
6. [ ] Check API usage for anomalies

### If Code Execution is Exploited
1. [ ] Check sandbox logs for suspicious code
2. [ ] Review agent memory for injected prompts
3. [ ] Update input validation rules
4. [ ] Test with the malicious prompt to verify fix
5. [ ] Audit what code was executed

### If Docker Image is Compromised
1. [ ] Immediately stop all running containers
2. [ ] Rotate all secrets
3. [ ] Rebuild image from clean source
4. [ ] Push new image with new digest
5. [ ] Redeploy all instances
6. [ ] Audit image registry for unauthorized access

---

## 📚 Resources

### Security References
- [OWASP Top 10](https://owasp.org/Top10/)
- [OWASP API Security](https://owasp.org/www-project-api-security/)
- [Python Security Best Practices](https://python.readthedocs.io/en/latest/library/security_warnings.html)
- [Docker Security](https://docs.docker.com/engine/security/)
- [Kubernetes Security](https://kubernetes.io/docs/concepts/security/)

### Tools
- **Bandit** - Python code security: `pip install bandit`
- **Safety** - Dependency vulnerabilities: `pip install safety`
- **TruffleHog** - Secret scanning: `pip install trufflehog`
- **Trivy** - Container scanning: `https://github.com/aquasecurity/trivy`
- **OWASP ZAP** - Web security testing: `https://www.zaproxy.org/`

### Continuous Integration
- Set up automated security scanning in GitHub Actions/GitLab CI
- Run `bandit`, `safety`, and secret scanning on every push
- Block merges if security checks fail
- Regular dependency updates via Dependabot

---

## ✅ Sign-Off Checklist

Before deploying to production, verify:

- [ ] All secrets are environment variables
- [ ] Dependencies are pinned to specific versions
- [ ] Security scanning passes (bandit, safety)
- [ ] No secrets in git history
- [ ] Docker image runs as non-root
- [ ] Input validation is implemented
- [ ] Logging doesn't expose secrets
- [ ] Rate limiting is configured
- [ ] API calls use HTTPS
- [ ] Timeout limits are reasonable
- [ ] Error messages don't leak information
- [ ] Pre-commit hooks are installed
- [ ] Incident response plan is documented
- [ ] Team has security training
- [ ] Monitoring and alerts are configured

---

**Document Version:** 1.0
**Last Updated:** 2026-03-13
**Next Review:** 2026-06-13
