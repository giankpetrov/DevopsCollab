# Security Policy

## Reporting Security Issues

**IMPORTANT:** Do **NOT** open public GitHub issues for security vulnerabilities.

If you discover a security vulnerability, please report it responsibly:

1. **Email:** security@example.com (replace with actual contact)
2. **Include:**
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact assessment
   - Suggested fix (if available)

3. **Timeline:** We will acknowledge receipt within 48 hours and provide an update within 7 days.

---

## Supported Versions

| Version | Python | Status | Support |
|---------|--------|--------|---------|
| Main    | 3.10+  | Active | Security updates |
| Legacy  | <3.10  | Deprecated | No support |

**Note:** Always use the latest Python 3.12+ for best security.

---

## Security Update Schedule

| Severity | Response Time | Release Timeline |
|----------|---------------|------------------|
| Critical | Immediate | Hotfix release |
| High | 24-48 hours | Next patch release |
| Medium | 1 week | Next minor release |
| Low | 2 weeks | Next minor release |

---

## Best Practices

### API Keys & Secrets

✅ **DO:**
- Store API keys in `.env` files (never in code)
- Use environment variables for all secrets
- Rotate API keys every 90 days
- Use different keys for dev/staging/production
- Log when keys are rotated

❌ **DON'T:**
- Commit `.env` files to git
- Hardcode secrets in source code
- Log API keys or tokens
- Share keys via email or chat
- Use same key across environments

### Code Execution

✅ **DO:**
- Validate all user input before execution
- Use sandboxing with timeout limits
- Monitor resource usage
- Log execution attempts
- Block dangerous operations

❌ **DON'T:**
- Execute arbitrary code from untrusted sources
- Allow file system access
- Skip validation checks
- Ignore timeout limits
- Log sensitive execution details

### Dependencies

✅ **DO:**
- Pin exact dependency versions
- Run `safety check` regularly
- Update dependencies quarterly
- Test updates before deploying
- Review dependency changes

❌ **DON'T:**
- Use loose version constraints (`>=`)
- Ignore security warnings
- Delay critical updates
- Deploy untested versions
- Use abandoned packages

### Docker & Deployment

✅ **DO:**
- Run containers as non-root user
- Set resource limits (CPU, memory)
- Use HTTPS for all API calls
- Enable logging and monitoring
- Regular security updates

❌ **DON'T:**
- Run as root (`USER root`)
- Expose unnecessary ports
- Hardcode secrets in images
- Disable security features
- Ignore security advisories

---

## Required Actions Before Production

### Secrets Management
- [ ] All API keys in `.env` file (not in code)
- [ ] `.env` file in `.gitignore`
- [ ] `.env.example` created with dummy values
- [ ] Secret rotation policy documented
- [ ] Access controls on `.env` file (600 permissions)

### Code Security
- [ ] Input validation implemented
- [ ] Code execution sandboxed with timeout
- [ ] No dangerous imports allowed
- [ ] All user input validated
- [ ] Error messages don't leak information

### Dependencies
- [ ] All versions pinned with exact versions
- [ ] `safety check` passes
- [ ] `bandit` security scan passes
- [ ] No known vulnerabilities

### Docker & Deployment
- [ ] Container runs as non-root user
- [ ] Resource limits configured
- [ ] HTTPS enforced for APIs
- [ ] Logging configured
- [ ] Monitoring configured

### Monitoring & Audit
- [ ] Execution logs created
- [ ] API calls logged (without secrets)
- [ ] Error logging implemented
- [ ] Monitoring/alerting setup
- [ ] Regular log review scheduled

---

## Compliance & Standards

This project follows:

- **OWASP Top 10:** Protection against common web vulnerabilities
- **Python Security:** PEP 656 and security best practices
- **Container Security:** Docker and Kubernetes security standards
- **API Security:** OAuth 2.0 and HTTPS encryption

---

## Incident Response

### If API Key is Compromised

1. Immediately rotate the key in your platform
2. Revoke the old key completely
3. Update `.env` with new key
4. Restart all services
5. Review logs for unauthorized access
6. Check API usage for suspicious activity

### If Code Execution is Exploited

1. Check sandbox logs for malicious code
2. Review agent memory for prompt injection
3. Update validation rules
4. Test the malicious input to verify fix
5. Document the exploit pattern
6. Add to restricted patterns list

### If Container Image is Compromised

1. Immediately stop all running containers
2. Rotate all embedded secrets
3. Rebuild image from clean source
4. Scan image for vulnerabilities
5. Push new image with new digest
6. Redeploy all instances
7. Audit container registry

---

## Dependency Updates

### Weekly
- Monitor security advisories
- Check for urgent patches

### Monthly
- Run `safety check` against dependencies
- Review and approve updates
- Plan testing schedule

### Quarterly
- Update all dependencies
- Test thoroughly in staging
- Document breaking changes
- Deploy to production

---

## Security Testing

### Before Release
```bash
# Scan for Python security issues
bandit -r engine/ cli/ -f json > bandit-report.json

# Check for dependency vulnerabilities
safety check --json > safety-report.json

# Scan for secrets
truffleHog filesystem . --json > secrets-report.json

# Run tests
pytest tests/
```

### Before Deployment
- [ ] All security scans pass
- [ ] No new vulnerabilities found
- [ ] Tests pass (including security tests)
- [ ] Code review completed
- [ ] Security team approval

---

## Key Contacts

| Role | Contact |
|------|---------|
| Security Lead | security@example.com |
| DevOps Team | devops@example.com |
| Incident Response | incident@example.com |

---

## Additional Resources

### Security Documentation
- [SECURITY_ASSESSMENT.md](SECURITY_ASSESSMENT.md) - Full security audit findings
- [SECURITY_CHECKLIST.md](SECURITY_CHECKLIST.md) - Implementation checklist
- [SECURITY_SUMMARY.txt](SECURITY_SUMMARY.txt) - Quick reference

### External Standards
- [OWASP Top 10](https://owasp.org/Top10/)
- [Python Security](https://python.readthedocs.io/en/latest/library/security_warnings.html)
- [Docker Security](https://docs.docker.com/engine/security/)

---

## Policy History

| Date | Version | Changes |
|------|---------|---------|
| 2026-03-13 | 1.0 | Initial security policy |

---

**Last Updated:** 2026-03-13
**Next Review:** 2026-06-13 (Quarterly)

*This is a living document. Updates are made as threats evolve and new best practices emerge.*
