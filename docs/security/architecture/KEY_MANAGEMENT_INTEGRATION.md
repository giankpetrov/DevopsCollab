# Key Management Service Integration Guide

**Version:** 1.0
**Status:** Implementation Guide

---

## Overview

This guide provides instructions for integrating with dedicated Key Management Services (KMS) for secure credential storage and rotation.

---

## Why Use KMS?

### Current Approach (Vulnerable)

```
.env file → Environment variables → Application
     ↓
   Risks:
   • .env file on disk (unencrypted)
   • Visible in environment
   • Hard to rotate
   • No audit trail
   • Accessible to processes
```

### KMS Approach (Secure)

```
AWS KMS/HashiCorp Vault → Encrypted storage → Application
     ↓
   Benefits:
   • Encrypted at rest
   • Encrypted in transit
   • Automatic rotation
   • Full audit trail
   • Fine-grained access control
   • Compliance ready
```

---

## Option 1: AWS Secrets Manager

### 1.1 Setup

```bash
# Install AWS SDK
pip install boto3

# Configure AWS credentials
aws configure

# Create secret
aws secretsmanager create-secret \
    --name antigravity/prod/api-keys \
    --secret-string '{
        "GOOGLE_API_KEY": "your-key",
        "OPENAI_API_KEY": "your-key"
    }'
```

### 1.2 Implementation

```python
# engine/src/secrets/aws_secrets_manager.py
import json
import boto3
from botocore.exceptions import ClientError

class AWSSecretsManager:
    """AWS Secrets Manager integration."""

    def __init__(self, region: str = "us-east-1"):
        self.client = boto3.client('secretsmanager', region_name=region)

    def get_secret(self, secret_name: str) -> dict:
        """Retrieve secret from AWS Secrets Manager."""
        try:
            response = self.client.get_secret_value(SecretId=secret_name)

            if 'SecretString' in response:
                return json.loads(response['SecretString'])
            else:
                # Binary secret
                return {'secret': response['SecretBinary']}

        except ClientError as e:
            raise Exception(f"Failed to retrieve secret: {e}")

    def create_secret(self, secret_name: str, secret_data: dict) -> str:
        """Create a new secret."""
        try:
            response = self.client.create_secret(
                Name=secret_name,
                SecretString=json.dumps(secret_data),
                Tags=[
                    {'Key': 'Application', 'Value': 'Antigravity'},
                    {'Key': 'Environment', 'Value': 'Production'}
                ]
            )
            return response['ARN']

        except ClientError as e:
            raise Exception(f"Failed to create secret: {e}")

    def update_secret(self, secret_name: str, secret_data: dict):
        """Update an existing secret."""
        try:
            self.client.update_secret(
                SecretId=secret_name,
                SecretString=json.dumps(secret_data)
            )
            print(f"Secret updated: {secret_name}")

        except ClientError as e:
            raise Exception(f"Failed to update secret: {e}")

    def rotate_secret(self, secret_name: str, new_secret_data: dict):
        """Rotate a secret."""
        # Get current secret version
        current = self.get_secret(secret_name)

        # Create new version
        try:
            response = self.client.rotate_secret(
                SecretId=secret_name,
                ClientRequestToken=None  # Auto-generate token
            )
            print(f"Secret rotation started: {response['VersionId']}")

            # Update secret with new data
            self.update_secret(secret_name, new_secret_data)

        except ClientError as e:
            # Rotation already in progress
            if 'InvalidRequestException' in str(e):
                print("Rotation already in progress")
            else:
                raise

    def get_secret_version(self, secret_name: str, version_id: str) -> dict:
        """Get specific version of secret."""
        try:
            response = self.client.get_secret_value(
                SecretId=secret_name,
                VersionId=version_id
            )
            return json.loads(response['SecretString'])

        except ClientError as e:
            raise Exception(f"Failed to retrieve secret version: {e}")
```

### 1.3 Integration in Config

```python
# Modified engine/src/config.py
import os
from pathlib import Path
from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings with KMS support."""

    # Use AWS Secrets Manager
    USE_AWS_SECRETS = Field(default=False, description="Use AWS Secrets Manager")
    AWS_SECRET_NAME = Field(default="antigravity/prod/api-keys")
    AWS_REGION = Field(default="us-east-1")

    # Fallback to .env if AWS not available
    GOOGLE_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    def __init__(self, **data):
        super().__init__(**data)

        # Load from AWS Secrets Manager if enabled
        if self.USE_AWS_SECRETS:
            try:
                from secrets.aws_secrets_manager import AWSSecretsManager
                manager = AWSSecretsManager(region=self.AWS_REGION)
                secrets = manager.get_secret(self.AWS_SECRET_NAME)

                self.GOOGLE_API_KEY = secrets.get('GOOGLE_API_KEY', self.GOOGLE_API_KEY)
                self.OPENAI_API_KEY = secrets.get('OPENAI_API_KEY', self.OPENAI_API_KEY)

                print("✓ Secrets loaded from AWS Secrets Manager")
            except Exception as e:
                print(f"⚠ Failed to load from AWS Secrets Manager: {e}")
                print("  Falling back to .env file")
```

---

## Option 2: HashiCorp Vault

### 2.1 Setup

```bash
# Install Vault CLI
# On Mac: brew install vault
# On Linux: https://www.vaultproject.io/downloads

# Start Vault (development mode)
vault server -dev

# Authenticate
export VAULT_ADDR='http://127.0.0.1:8200'
export VAULT_TOKEN='your-root-token'

# Create secret
vault kv put secret/antigravity/prod \
    GOOGLE_API_KEY="your-key" \
    OPENAI_API_KEY="your-key"

# Read secret
vault kv get secret/antigravity/prod
```

### 2.2 Implementation

```python
# engine/src/secrets/vault_manager.py
import hvac
import os

class VaultManager:
    """HashiCorp Vault integration."""

    def __init__(self, url: str = "http://127.0.0.1:8200", token: str = None):
        self.client = hvac.Client(url=url, token=token or os.getenv('VAULT_TOKEN'))
        self.mount_point = "secret"

    def get_secret(self, path: str) -> dict:
        """Retrieve secret from Vault."""
        try:
            response = self.client.secrets.kv.v2.read_secret_version(
                path=path,
                mount_point=self.mount_point
            )
            return response['data']['data']

        except Exception as e:
            raise Exception(f"Failed to retrieve secret: {e}")

    def put_secret(self, path: str, secret_data: dict):
        """Store secret in Vault."""
        try:
            self.client.secrets.kv.v2.create_or_update_secret(
                path=path,
                secret=secret_data,
                mount_point=self.mount_point
            )
            print(f"Secret stored: {path}")

        except Exception as e:
            raise Exception(f"Failed to store secret: {e}")

    def list_secret_versions(self, path: str) -> list:
        """List all versions of a secret."""
        try:
            response = self.client.secrets.kv.v2.read_secret_metadata(
                path=path,
                mount_point=self.mount_point
            )
            return response['data']['versions']

        except Exception as e:
            raise Exception(f"Failed to list versions: {e}")

    def delete_secret_version(self, path: str, version: int):
        """Delete specific version of secret."""
        try:
            self.client.secrets.kv.v2.delete_secret_versions(
                path=path,
                versions=[version],
                mount_point=self.mount_point
            )
            print(f"Version deleted: {path} v{version}")

        except Exception as e:
            raise Exception(f"Failed to delete version: {e}")

    def enable_replication(self, path: str):
        """Enable automatic replication for secret."""
        # Vault Pro feature for HA setup
        pass
```

### 2.3 Integration in Config

```python
# Modified engine/src/config.py with Vault
class Settings(BaseSettings):
    """Application settings with Vault support."""

    # Use Vault
    USE_VAULT = Field(default=False, description="Use HashiCorp Vault")
    VAULT_ADDR = Field(default="http://127.0.0.1:8200")
    VAULT_PATH = Field(default="secret/antigravity/prod")

    GOOGLE_API_KEY: str = ""
    OPENAI_API_KEY: str = ""

    def __init__(self, **data):
        super().__init__(**data)

        # Load from Vault if enabled
        if self.USE_VAULT:
            try:
                from secrets.vault_manager import VaultManager
                vault = VaultManager(url=self.VAULT_ADDR)
                secrets = vault.get_secret(self.VAULT_PATH)

                self.GOOGLE_API_KEY = secrets.get('GOOGLE_API_KEY', self.GOOGLE_API_KEY)
                self.OPENAI_API_KEY = secrets.get('OPENAI_API_KEY', self.OPENAI_API_KEY)

                print("✓ Secrets loaded from Vault")
            except Exception as e:
                print(f"⚠ Failed to load from Vault: {e}")
                print("  Falling back to .env file")
```

---

## Option 3: Google Cloud Secret Manager

### 3.1 Setup

```bash
# Install Google Cloud SDK
pip install google-cloud-secret-manager

# Authenticate
gcloud auth application-default login

# Create secret
echo -n "your-api-key" | gcloud secrets create GOOGLE_API_KEY --data-file=-

# Create secret with JSON
gcloud secrets create antigravity-keys \
    --replication-policy="automatic" \
    --data-file=secrets.json
```

### 3.2 Implementation

```python
# engine/src/secrets/gcp_secret_manager.py
from google.cloud import secretmanager
import json

class GCPSecretManager:
    """Google Cloud Secret Manager integration."""

    def __init__(self, project_id: str):
        self.project_id = project_id
        self.client = secretmanager.SecretManagerServiceClient()

    def get_secret(self, secret_id: str, version_id: str = "latest") -> str:
        """Retrieve secret from Google Cloud."""
        try:
            name = f"projects/{self.project_id}/secrets/{secret_id}/versions/{version_id}"
            response = self.client.access_secret_version(request={"name": name})
            return response.payload.data.decode("UTF-8")

        except Exception as e:
            raise Exception(f"Failed to retrieve secret: {e}")

    def get_secret_dict(self, secret_id: str, version_id: str = "latest") -> dict:
        """Retrieve JSON secret from Google Cloud."""
        secret_string = self.get_secret(secret_id, version_id)
        return json.loads(secret_string)

    def create_secret(self, secret_id: str, secret_data: str):
        """Create a new secret."""
        try:
            parent = f"projects/{self.project_id}"
            secret = self.client.create_secret(
                request={
                    "parent": parent,
                    "secret_id": secret_id,
                    "secret": {"replication": {"automatic": {}}}
                }
            )
            print(f"Secret created: {secret.name}")

            # Add initial version
            self.client.add_secret_version(
                request={
                    "parent": secret.name,
                    "payload": {"data": secret_data.encode("UTF-8")}
                }
            )

        except Exception as e:
            raise Exception(f"Failed to create secret: {e}")

    def destroy_secret(self, secret_id: str):
        """Destroy a secret (after 30 days)."""
        try:
            name = f"projects/{self.project_id}/secrets/{secret_id}"
            self.client.destroy_secret(request={"name": name})
            print(f"Secret destroyed: {secret_id}")

        except Exception as e:
            raise Exception(f"Failed to destroy secret: {e}")
```

---

## Comparison

| Feature | AWS Secrets Manager | Vault | GCP Secret Manager |
|---------|--------|-------|-----|
| **Cost** | Pay-per-secret | Self-hosted/Managed | Pay-per-access |
| **Setup** | Easy (AWS account) | Medium | Easy (GCP account) |
| **Multi-cloud** | No | Yes | No |
| **On-premises** | No | Yes | No |
| **Rotation** | Automated | Manual | Manual |
| **HA/DR** | Built-in | Requires setup | Built-in |
| **Compliance** | Strong | Depends | Strong |

---

## Rotation Strategy

### Automatic Rotation (AWS)

```yaml
# AWS Lambda for automatic rotation
Runtime: python3.9
Handler: lambda_function.lambda_handler

Environment:
  Variables:
    SECRET_NAME: antigravity/prod/api-keys
    ROTATION_DAYS: 90

Code:
  - Check if rotation needed
  - Generate new API key
  - Test new key
  - Update secret in AWS
  - Update application configuration
  - Verify functionality
```

### Manual Rotation Process

```bash
# 1. Generate new key in API provider
NEW_KEY=$(curl -X POST https://api.provider.com/keys/generate)

# 2. Update secret in KMS
vault kv put secret/antigravity/prod \
    GOOGLE_API_KEY="$NEW_KEY"

# 3. Restart application
docker-compose restart

# 4. Verify new key works
python agent.py "test query"

# 5. Deactivate old key after verification
curl -X DELETE https://api.provider.com/keys/$OLD_KEY_ID

# 6. Document rotation
echo "Rotated on $(date)" >> rotation.log
```

---

## Implementation Checklist

### Phase 1: Evaluation
- [ ] Assess KMS options (AWS, Vault, GCP)
- [ ] Evaluate costs and compliance requirements
- [ ] Decide on rotation strategy
- [ ] Get necessary access/permissions

### Phase 2: Development
- [ ] Implement chosen KMS client
- [ ] Update config.py to use KMS
- [ ] Add fallback to .env file
- [ ] Test secret retrieval

### Phase 3: Deployment
- [ ] Migrate secrets to KMS
- [ ] Update environment variables
- [ ] Test in staging environment
- [ ] Deploy to production
- [ ] Monitor for issues

### Phase 4: Operations
- [ ] Setup automated rotation
- [ ] Document rotation procedures
- [ ] Monitor secret access logs
- [ ] Train team on new workflow

---

## Environment Setup

```bash
# AWS
export USE_AWS_SECRETS=true
export AWS_SECRET_NAME=antigravity/prod/api-keys
export AWS_REGION=us-east-1

# OR Vault
export USE_VAULT=true
export VAULT_ADDR=http://vault.example.com:8200
export VAULT_PATH=secret/antigravity/prod
export VAULT_TOKEN=$VAULT_TOKEN  # From secure storage

# OR GCP
export USE_GCP_SECRETS=true
export GCP_PROJECT_ID=my-project
```

---

## Security Best Practices

1. **Least Privilege:** Only application needs read access
2. **Audit Trail:** Enable full logging of secret access
3. **Rotation:** Rotate every 90 days minimum
4. **Monitoring:** Alert on unusual access patterns
5. **Backup:** Keep backup of secrets in secure location
6. **Testing:** Test rotation before going live
7. **Documentation:** Document rotation procedures
8. **Compliance:** Ensure KMS choice meets compliance needs

---

## Resources

- **AWS Secrets Manager:** https://aws.amazon.com/secrets-manager/
- **HashiCorp Vault:** https://www.vaultproject.io/
- **Google Secret Manager:** https://cloud.google.com/secret-manager
- **NIST Key Management:** https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-57Pt1R5.pdf

---

**Status:** Ready for Phase 1 evaluation
**Last Updated:** 2026-03-13
**Next Review:** 2026-06-13
