# Incident Response Playbook

**Version:** 1.0
**Last Updated:** 2026-03-13
**Status:** Active

---

## Table of Contents

1. [Overview](#overview)
2. [Incident Classification](#incident-classification)
3. [Response Procedures](#response-procedures)
4. [Communication Plan](#communication-plan)
5. [Recovery Procedures](#recovery-procedures)
6. [Post-Incident Review](#post-incident-review)

---

## Overview

This playbook provides step-by-step procedures for responding to security incidents affecting the Antigravity system. It covers detection, response, recovery, and post-incident activities.

### Incident Response Team

| Role | Responsibility | Contact |
|------|-----------------|---------|
| **Incident Commander** | Coordinates response | security@example.com |
| **Security Lead** | Technical investigation | security@example.com |
| **DevOps Lead** | Infrastructure remediation | devops@example.com |
| **Communications Lead** | Stakeholder notifications | comms@example.com |

### Response Times

- **Severity 1 (Critical):** Response within 15 minutes
- **Severity 2 (High):** Response within 1 hour
- **Severity 3 (Medium):** Response within 4 hours
- **Severity 4 (Low):** Response within 24 hours

---

## Incident Classification

### Severity Levels

#### Severity 1: Critical
**Impact:** System compromise, data breach, active exploitation

Examples:
- Unauthorized API key access (confirmed unauthorized use)
- Confirmed code execution exploit
- Container escape or privilege escalation
- Data exfiltration in progress
- Supply chain compromise

**Response Time:** IMMEDIATE (< 15 min)

#### Severity 2: High
**Impact:** Significant security control failure, potential compromise

Examples:
- API key exposure in logs (no evidence of use)
- Potential prompt injection attempt
- Failed security control
- Unpatched critical vulnerability discovered
- Suspicious audit log entries

**Response Time:** Urgent (< 1 hour)

#### Severity 3: Medium
**Impact:** Security issue requiring attention

Examples:
- Outdated dependency with medium CVE
- Configuration error in security settings
- Failed login attempt (repeated)
- Unusual API usage pattern
- Pre-commit hook bypass

**Response Time:** Soon (< 4 hours)

#### Severity 4: Low
**Impact:** Informational or minor security matter

Examples:
- Security library update available
- Audit log rotation
- Access review finding
- Documentation update needed
- Low-severity CVE

**Response Time:** Standard (< 24 hours)

---

## Response Procedures

### Procedure 1: API Key Compromise

**Symptoms:**
- API key found in logs
- Unauthorized API requests detected
- Unknown resource access
- Cost spike in API billing

**Steps:**

1. **IMMEDIATE (0-5 min)**
   - [ ] Acknowledge the incident
   - [ ] Declare Severity 1/2 based on evidence of use
   - [ ] Notify Incident Commander
   - [ ] Start incident log

2. **INVESTIGATION (5-15 min)**
   ```bash
   # Check audit logs for unauthorized access
   grep -r "API_KEY\|api_key" artifacts/logs/

   # Review recent API calls
   tail -100 artifacts/logs/audit-*.jsonl | grep "api_call"

   # Check cloud provider for unauthorized usage
   # (AWS CloudTrail, GCP Cloud Logging, etc.)
   ```

3. **REMEDIATION (15-30 min)**
   - [ ] Revoke compromised API key in provider
   - [ ] Generate new API key
   - [ ] Update `.env` file with new key
   - [ ] Restart all services:
     ```bash
     docker-compose down
     docker-compose up -d
     ```
   - [ ] Verify service is operational

4. **INVESTIGATION (30-60 min)**
   - [ ] Review all API calls from last 24 hours
   - [ ] Identify which resources were accessed
   - [ ] Check for data exfiltration
   - [ ] Document findings

5. **NOTIFICATION (60-90 min)**
   - [ ] Notify affected users if data accessed
   - [ ] Contact cloud provider if abuse detected
   - [ ] File incident report

---

### Procedure 2: Code Execution Exploit

**Symptoms:**
- Unexpected code execution in sandbox
- System resource exhaustion
- File system access in logs
- Unintended operations logged

**Steps:**

1. **IMMEDIATE (0-5 min)**
   - [ ] Declare Severity 1/2
   - [ ] Preserve evidence (DON'T delete logs)
   - [ ] Isolate affected instance if needed
   - [ ] Start incident log

2. **INVESTIGATION (5-30 min)**
   ```bash
   # Check sandbox execution logs
   tail -50 artifacts/logs/audit-*.jsonl | grep "code_execution"

   # Review the malicious code
   # (if captured in logs/memory)

   # Check system calls made
   # (if available in container logs)
   docker logs antigravity-agent | grep -i execute
   ```

3. **REMEDIATION (30-60 min)**
   - [ ] Stop affected service:
     ```bash
     docker-compose down
     ```
   - [ ] Review and update code validation patterns in `execution_tool.py`
   - [ ] Add blocked pattern for exploit:
     ```python
     # In engine/src/tools/execution_tool.py
     # Add to DANGEROUS_PATTERNS:
     r'<exploit_pattern>',
     ```
   - [ ] Rebuild and restart:
     ```bash
     docker-compose build
     docker-compose up -d
     ```

4. **VERIFICATION (60-90 min)**
   - [ ] Test that exploit is now blocked
   - [ ] Verify code execution limits are working
   - [ ] Check audit logs for any residual issues

5. **COMMUNICATION (90-120 min)**
   - [ ] Document incident
   - [ ] Share learnings with team
   - [ ] Update security policies if needed

---

### Procedure 3: Dependency Vulnerability

**Symptoms:**
- CVE announcement in security tools
- `safety check` reports vulnerability
- `bandit` reports new issue
- Dependency update available

**Steps:**

1. **IMMEDIATE (0-5 min)**
   - [ ] Assess severity based on CVSS score
   - [ ] Determine if vulnerability affects your code path
   - [ ] Declare appropriate severity level

2. **ASSESSMENT (5-30 min)**
   ```bash
   # Check if package is actually used
   grep -r "<package_name>" engine/src/ cli/src/

   # Understand the vulnerability
   # (CVE database, GitHub security advisory)

   # Check if update is available
   pip index versions <package_name>
   ```

3. **REMEDIATION (30-120 min)**
   - [ ] Check if update available:
     ```bash
     pip install --upgrade <package_name>
     ```
   - [ ] If no update, consider alternatives
   - [ ] Run tests:
     ```bash
     pytest engine/tests/
     ```
   - [ ] Update requirements file with new version
   - [ ] Commit and deploy

4. **VERIFICATION (120-180 min)**
   - [ ] Verify service works with new version
   - [ ] Run `safety check` again
   - [ ] Monitor for any issues in production

---

### Procedure 4: Unauthorized Access Attempt

**Symptoms:**
- Multiple failed login attempts
- Unusual API usage pattern
- Rate limiting triggered
- Suspicious audit log entries

**Steps:**

1. **IMMEDIATE (0-5 min)**
   - [ ] Review audit logs for patterns
   - [ ] Determine if access was granted
   - [ ] Declare severity based on success rate

2. **INVESTIGATION (5-30 min)**
   ```bash
   # Analyze failed attempts
   grep "failed\|denied\|rate_limited" artifacts/logs/audit-*.jsonl

   # Identify source IP if available
   # Check for brute force patterns
   ```

3. **RESPONSE (30-60 min)**
   - [ ] If brute force: Implement rate limiting (already in place)
   - [ ] If weak auth: Strengthen authentication
   - [ ] Review access logs for legitimate issues

4. **HARDENING (60-120 min)**
   - [ ] Consider IP whitelisting (if applicable)
   - [ ] Review and strengthen API key rotation policy
   - [ ] Add additional monitoring/alerting

---

## Communication Plan

### Notification Matrix

| Incident Type | Internal | Customers | Public |
|---------------|----------|-----------|--------|
| Critical | Immediate | Within 1h | Within 2h |
| High | Within 30m | Within 2h | Within 4h |
| Medium | Within 1h | Within 4h | If applicable |
| Low | Within 24h | If applicable | No |

### Notification Templates

**Template 1: Initial Notification**
```
Subject: Security Incident - [Incident ID]

We are aware of a security incident and have initiated our incident response procedures.

Details:
- Incident Type: [type]
- Severity: [level]
- Detected: [time]
- Status: INVESTIGATING

We are actively investigating and will provide updates every [interval].

Next update: [time]
```

**Template 2: Status Update**
```
Subject: Update - Security Incident [Incident ID]

Status: [INVESTIGATING|MITIGATING|RESOLVED]

Action Taken:
- [action 1]
- [action 2]

Current Impact:
- [impact]

Next Steps:
- [step 1]
- [step 2]

Expected Resolution: [time]
```

**Template 3: Resolution Notification**
```
Subject: Resolved - Security Incident [Incident ID]

The incident has been resolved.

Summary:
- Root Cause: [cause]
- Resolution: [resolution]
- Resolution Time: [duration]

Follow-up Actions:
- [action 1]
- [action 2]

Thank you for your patience.
```

---

## Recovery Procedures

### Service Recovery Checklist

```bash
# 1. Verify the issue is fixed
git log --oneline | head -5
docker-compose ps

# 2. Restart services
docker-compose down
docker-compose up -d

# 3. Run health checks
curl http://localhost:8000/health  # If applicable

# 4. Verify connectivity
python agent.py "test query"

# 5. Check logs for errors
tail -20 artifacts/logs/audit-*.jsonl

# 6. Monitor for 5 minutes
watch docker-compose ps
```

### Data Recovery (if needed)

```bash
# Backup current state
cp -r artifacts/ artifacts-backup-$(date +%Y%m%d-%H%M%S)

# Restore from backup
cp -r artifacts-backup-20260313-120000/ artifacts/

# Verify restoration
ls -la artifacts/logs/
```

---

## Post-Incident Review

### Timeline

1. **Day 0:** Incident declared, response begins
2. **Day 1:** Incident resolved, basic review
3. **Day 3:** Initial post-incident review
4. **Day 7:** Full post-incident review
5. **Day 30:** Long-term follow-up

### Post-Incident Review Template

```markdown
# Post-Incident Review - [Incident ID]

## Executive Summary
[One paragraph summary of what happened]

## Timeline
- [Time]: Event triggered
- [Time]: Detection
- [Time]: Response began
- [Time]: Issue resolved
- [Time]: Verification complete

Duration: [X minutes/hours]

## Root Cause Analysis
### What Happened
[Detailed explanation]

### Why It Happened
[Root cause]

### Why We Didn't Catch It Before
[Detection gap analysis]

## Impact Assessment
- Systems Affected: [list]
- Data Affected: [yes/no, describe]
- Users Affected: [number]
- Severity: [1-4]
- Duration: [X minutes]

## Response Assessment
- Response Time: [X minutes] - Good/Poor
- Resolution Time: [X minutes] - Good/Poor
- Communication: Effective/Needs Improvement

## Lessons Learned
1. [Lesson 1]
2. [Lesson 2]
3. [Lesson 3]

## Preventive Actions
1. [Action]: [Owner] - [Timeline]
2. [Action]: [Owner] - [Timeline]
3. [Action]: [Owner] - [Timeline]

## Approval
- [Name]: [Date]
```

### Action Items Template

| Action | Owner | Priority | Timeline | Status |
|--------|-------|----------|----------|--------|
| Implement [X] | [Person] | High | 1 week | Pending |
| Update [doc] | [Person] | Medium | 2 weeks | Pending |
| Monitor [X] | [Person] | High | Ongoing | Pending |

---

## Appendix: Tools & Resources

### Useful Commands

```bash
# View recent audit logs
tail -100 artifacts/logs/audit-*.jsonl | jq .

# Filter by event type
grep "api_call" artifacts/logs/audit-*.jsonl | jq .

# Count incidents
grep "error" artifacts/logs/audit-*.jsonl | wc -l

# View rate limit status
python -c "from src.rate_limiter import get_api_rate_limiter; l=get_api_rate_limiter(); print(f'Gemini: {l.get_remaining(\"gemini\")}')"

# Check container status
docker-compose logs --tail=50 agent
```

### External Resources

- **NIST Incident Response:** https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r2.pdf
- **OWASP Incident Handling:** https://owasp.org/www-community/Incident_Handling
- **AWS Security Incident Response:** https://docs.aws.amazon.com/whitepapers/latest/security-best-practices/incident-response.html

---

**Document Status:** Active
**Last Review:** 2026-03-13
**Next Review:** 2026-09-13 (Quarterly)

*Keep this playbook accessible and updated. Test procedures quarterly.*
