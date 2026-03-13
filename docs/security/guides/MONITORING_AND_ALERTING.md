# Monitoring and Alerting Configuration

**Version:** 1.0
**Status:** Implementation Guide

---

## Overview

This document provides configuration for monitoring the Antigravity system and alerting on security and operational issues.

---

## 1. Log Aggregation Setup

### 1.1 Local Log Management

```bash
# Create log directory structure
mkdir -p artifacts/logs
mkdir -p artifacts/logs/archive

# Set up log rotation (Linux/Mac)
cat > /etc/logrotate.d/antigravity << 'EOF'
/path/to/artifacts/logs/audit-*.jsonl {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
}
EOF
```

### 1.2 Aggregate Logs to External Service

**Option A: Send to CloudWatch (AWS)**

```python
# engine/src/monitoring/cloudwatch_logger.py
import boto3
import json
from datetime import datetime

class CloudWatchMonitor:
    def __init__(self, log_group: str, log_stream: str):
        self.client = boto3.client('logs')
        self.log_group = log_group
        self.log_stream = log_stream

    def send_event(self, event: dict):
        """Send event to CloudWatch."""
        try:
            self.client.put_log_events(
                logGroupName=self.log_group,
                logStreamName=self.log_stream,
                logEvents=[{
                    'timestamp': int(datetime.now().timestamp() * 1000),
                    'message': json.dumps(event)
                }]
            )
        except Exception as e:
            print(f"Failed to send to CloudWatch: {e}")
```

**Option B: Send to DataDog**

```python
# engine/src/monitoring/datadog_logger.py
from datadog import initialize, api
import json

class DatadogMonitor:
    def __init__(self, api_key: str):
        options = {'api_key': api_key}
        initialize(**options)

    def send_event(self, event: dict):
        """Send event to Datadog."""
        try:
            api.Event.create(
                title=f"Antigravity: {event.get('event_type')}",
                text=json.dumps(event),
                tags=['antigravity', event.get('severity', 'info')]
            )
        except Exception as e:
            print(f"Failed to send to Datadog: {e}")
```

**Option C: Send to ELK Stack (Elasticsearch, Logstash, Kibana)**

```json
// logstash configuration
input {
  file {
    path => "/path/to/artifacts/logs/audit-*.jsonl"
    codec => json
    start_position => "beginning"
  }
}

filter {
  if [event_type] == "error" {
    mutate { add_field => { "[@metadata][severity]" => "error" } }
  }
}

output {
  elasticsearch {
    hosts => ["localhost:9200"]
    index => "antigravity-%{+YYYY.MM.dd}"
  }
}
```

---

## 2. Key Metrics to Monitor

### 2.1 Security Metrics

```yaml
# Metrics to track continuously

- name: api_call_failures
  threshold: > 5 in 5 minutes
  action: alert
  severity: high

- name: rate_limit_triggers
  threshold: > 3 per hour
  action: alert
  severity: medium

- name: code_validation_failures
  threshold: > 2 per hour
  action: alert
  severity: high

- name: path_validation_failures
  threshold: > 2 per hour
  action: alert
  severity: high

- name: authentication_failures
  threshold: > 10 per hour
  action: alert
  severity: medium

- name: unusual_tool_execution
  threshold: suspicious patterns
  action: alert
  severity: medium

- name: audit_log_gaps
  threshold: logs older than 1 hour
  action: alert
  severity: critical
```

### 2.2 Performance Metrics

```yaml
- name: api_response_time
  threshold: > 5000ms
  action: warn
  severity: low

- name: code_execution_time
  threshold: > 30s (timeout)
  action: alert
  severity: high

- name: memory_usage
  threshold: > 80%
  action: warn
  severity: medium

- name: disk_usage
  threshold: > 90%
  action: alert
  severity: high

- name: container_restarts
  threshold: > 3 per hour
  action: alert
  severity: high
```

### 2.3 Operational Metrics

```yaml
- name: service_uptime
  threshold: < 99.9%
  action: alert
  severity: high

- name: dependency_updates_available
  threshold: security updates
  action: weekly report
  severity: medium

- name: certificate_expiry
  threshold: < 30 days
  action: alert
  severity: high
```

---

## 3. Alert Configuration

### 3.1 Email Alerts

```python
# engine/src/monitoring/email_alerts.py
import smtplib
from email.mime.text import MIMEText

class EmailAlertManager:
    def __init__(self, smtp_host: str, smtp_port: int, username: str, password: str):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password

    def send_alert(self, subject: str, body: str, recipients: list):
        """Send alert via email."""
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = self.username
        msg['To'] = ', '.join(recipients)

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            print(f"Alert sent: {subject}")
        except Exception as e:
            print(f"Failed to send alert: {e}")
```

### 3.2 Slack Alerts

```python
# engine/src/monitoring/slack_alerts.py
import requests
import json

class SlackAlertManager:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def send_alert(self, title: str, message: str, severity: str = "info"):
        """Send alert to Slack."""
        colors = {
            "critical": "#FF0000",
            "high": "#FF6600",
            "medium": "#FFCC00",
            "low": "#00CC00",
            "info": "#0099CC"
        }

        payload = {
            "attachments": [{
                "color": colors.get(severity, "#0099CC"),
                "title": title,
                "text": message,
                "footer": "Antigravity Security",
                "ts": int(time.time())
            }]
        }

        try:
            response = requests.post(
                self.webhook_url,
                data=json.dumps(payload),
                headers={'Content-Type': 'application/json'}
            )
            if response.status_code == 200:
                print(f"Slack alert sent: {title}")
        except Exception as e:
            print(f"Failed to send Slack alert: {e}")
```

### 3.3 PagerDuty Integration

```python
# engine/src/monitoring/pagerduty_alerts.py
import requests
import json
from datetime import datetime

class PagerDutyAlertManager:
    def __init__(self, integration_key: str):
        self.integration_key = integration_key
        self.api_url = "https://events.pagerduty.com/v2/enqueue"

    def send_incident(self, summary: str, severity: str, details: dict):
        """Create PagerDuty incident."""
        payload = {
            "routing_key": self.integration_key,
            "event_action": "trigger",
            "dedup_key": f"antigravity-{datetime.now().isoformat()}",
            "payload": {
                "summary": summary,
                "severity": severity,
                "source": "Antigravity Agent",
                "custom_details": details
            }
        }

        try:
            response = requests.post(
                self.api_url,
                json=payload,
                headers={'Content-Type': 'application/json'}
            )
            if response.status_code == 202:
                print(f"PagerDuty incident created: {summary}")
        except Exception as e:
            print(f"Failed to create PagerDuty incident: {e}")
```

---

## 4. Dashboards

### 4.1 Grafana Dashboard Configuration

```json
{
  "dashboard": {
    "title": "Antigravity Security & Operations",
    "panels": [
      {
        "title": "API Calls (Last Hour)",
        "targets": [
          {
            "expr": "count(api_call) by (api_name)"
          }
        ]
      },
      {
        "title": "Rate Limit Triggers",
        "targets": [
          {
            "expr": "rate_limit_triggered"
          }
        ]
      },
      {
        "title": "Code Execution Success Rate",
        "targets": [
          {
            "expr": "code_execution_success"
          }
        ]
      },
      {
        "title": "Error Rate by Type",
        "targets": [
          {
            "expr": "count(error) by (error_type)"
          }
        ]
      }
    ]
  }
}
```

### 4.2 Key Visuals

1. **Timeline of Events** - Last 24 hours of API calls and errors
2. **API Health** - Status of Gemini, OpenAI, MCP endpoints
3. **Rate Limit Status** - Current usage vs. quota per API
4. **Error Rates** - Errors over time by type
5. **Performance Trends** - API response times, execution times
6. **Security Posture** - Validation failures, blocked attempts

---

## 5. Health Check Endpoints

### 5.1 Health Check Script

```python
# engine/src/monitoring/health_check.py
import json
from datetime import datetime
from pathlib import Path

def check_health():
    """Comprehensive health check."""
    health = {
        "timestamp": datetime.now().isoformat(),
        "status": "healthy",
        "checks": {}
    }

    # Check audit logs exist
    audit_logs = Path("artifacts/logs")
    health["checks"]["audit_logs"] = {
        "status": "ok" if audit_logs.exists() else "error",
        "last_write": str(max(audit_logs.glob("audit-*.jsonl")).stat().st_mtime)
    }

    # Check API connectivity (basic ping)
    try:
        from src.config import settings
        health["checks"]["config"] = {
            "status": "ok",
            "api_configured": bool(settings.GOOGLE_API_KEY)
        }
    except Exception as e:
        health["checks"]["config"] = {"status": "error", "error": str(e)}

    # Check rate limiter
    try:
        from src.rate_limiter import get_api_rate_limiter
        limiter = get_api_rate_limiter()
        health["checks"]["rate_limiter"] = {
            "status": "ok",
            "gemini_remaining": limiter.get_remaining("gemini"),
            "openai_remaining": limiter.get_remaining("openai")
        }
    except Exception as e:
        health["checks"]["rate_limiter"] = {"status": "error", "error": str(e)}

    # Determine overall status
    errors = [c for c in health["checks"].values() if c.get("status") == "error"]
    if errors:
        health["status"] = "degraded" if len(errors) < 3 else "unhealthy"

    return health

def export_health():
    """Export health check to file."""
    health = check_health()
    with open("artifacts/health_check.json", "w") as f:
        json.dump(health, f, indent=2)
    return health
```

---

## 6. Automated Monitoring

### 6.1 Scheduled Health Checks

```bash
# Add to crontab (checks every 5 minutes)
*/5 * * * * cd /path/to/antigravity && python -c "from src.monitoring.health_check import export_health; export_health()" >> artifacts/logs/health_check.log 2>&1
```

### 6.2 Log Analysis Script

```python
# engine/src/monitoring/log_analyzer.py
import json
from pathlib import Path
from datetime import datetime, timedelta

class LogAnalyzer:
    def __init__(self, log_dir: str = "artifacts/logs"):
        self.log_dir = Path(log_dir)

    def analyze_last_hour(self):
        """Analyze logs from last hour."""
        stats = {
            "total_events": 0,
            "errors": 0,
            "api_calls": 0,
            "tool_executions": 0,
            "error_types": {},
            "top_tools": {}
        }

        cutoff = datetime.now() - timedelta(hours=1)

        for log_file in self.log_dir.glob("audit-*.jsonl"):
            with open(log_file) as f:
                for line in f:
                    try:
                        event = json.loads(line)
                        event_time = datetime.fromisoformat(event.get("timestamp", ""))

                        if event_time < cutoff:
                            continue

                        stats["total_events"] += 1

                        event_type = event.get("event_type")
                        if event_type == "error":
                            stats["errors"] += 1
                            error_type = event.get("error_type", "unknown")
                            stats["error_types"][error_type] = stats["error_types"].get(error_type, 0) + 1
                        elif event_type == "api_call":
                            stats["api_calls"] += 1
                        elif event_type == "tool_execution":
                            stats["tool_executions"] += 1
                            tool = event.get("tool_name", "unknown")
                            stats["top_tools"][tool] = stats["top_tools"].get(tool, 0) + 1

                    except json.JSONDecodeError:
                        pass

        return stats

    def export_report(self):
        """Export analysis report."""
        stats = self.analyze_last_hour()
        report_file = self.log_dir / f"analysis-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"

        with open(report_file, "w") as f:
            json.dump(stats, f, indent=2)

        return stats
```

---

## 7. Configuration Examples

### 7.1 Environment Variables for Monitoring

```bash
# .env additions for monitoring

# Monitoring service
MONITORING_ENABLED=true
MONITORING_SERVICE=datadog  # datadog, cloudwatch, elk, local

# Datadog
DATADOG_API_KEY=<your-api-key>
DATADOG_APP_KEY=<your-app-key>

# CloudWatch
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_REGION=us-east-1
CLOUDWATCH_LOG_GROUP=/antigravity/agent

# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL

# PagerDuty
PAGERDUTY_INTEGRATION_KEY=<your-integration-key>

# Email alerts
EMAIL_SMTP_HOST=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_USERNAME=alerts@example.com
EMAIL_PASSWORD=<your-password>
EMAIL_RECIPIENTS=security@example.com,devops@example.com
```

### 7.2 Alert Rules Configuration

```yaml
# alert_rules.yaml
alerts:
  - name: critical_error_rate
    condition: error_count > 10 in 5m
    actions:
      - type: email
        severity: critical
      - type: slack
        channel: "#security-alerts"
      - type: pagerduty
        severity: critical

  - name: rate_limit_exhaustion
    condition: rate_limited == true
    actions:
      - type: slack
        channel: "#ops-alerts"
      - type: datadog
        severity: warning

  - name: audit_log_gap
    condition: last_log_older_than(1h)
    actions:
      - type: email
        severity: critical
      - type: pagerduty
        severity: critical

  - name: suspicious_code_execution
    condition: validation_failure > 3 in 10m
    actions:
      - type: slack
        channel: "#security-alerts"
      - type: email
        severity: high
```

---

## 8. Compliance & Reporting

### 8.1 Daily Summary Report

```python
# Daily security summary email
Daily Summary:
- Total API calls: X
- Total errors: Y
- Rate limit triggers: Z
- Code validation failures: A
- Unusual patterns: B
- Action items: []
```

### 8.2 Weekly Security Report

```markdown
# Weekly Security Report

## Summary
- Incidents: X
- Security events: Y
- Vulnerabilities discovered: Z

## Metrics
- API availability: 99.9%
- Error rate: 0.1%
- Rate limit usage: 45%

## Recommendations
1. [Action item]
2. [Action item]
```

### 8.3 Monthly Audit Report

- Detailed incident analysis
- Trend analysis (errors, performance)
- Compliance status
- Security posture assessment
- Recommendations

---

## Setup Instructions

### Quick Start

```bash
# 1. Enable local monitoring
mkdir -p artifacts/logs

# 2. Setup log rotation (Linux/Mac)
sudo cp monitoring_logrotate /etc/logrotate.d/antigravity

# 3. Start health checks
crontab -e  # Add health check schedule

# 4. (Optional) Connect to external service
# Edit .env with monitoring credentials
# Restart agent
docker-compose restart
```

### Testing Alerts

```bash
# Trigger a test alert
python -c "
from src.monitoring.slack_alerts import SlackAlertManager
manager = SlackAlertManager('YOUR_WEBHOOK_URL')
manager.send_alert('Test Alert', 'This is a test', 'info')
"
```

---

**Status:** Ready for implementation
**Last Updated:** 2026-03-13
**Next Review:** 2026-06-13
