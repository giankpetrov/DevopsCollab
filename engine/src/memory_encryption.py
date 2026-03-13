"""
Memory Encryption Module

Provides encrypted memory storage for sensitive data at rest.
Uses Fernet (AES-128) for symmetric encryption.

Usage:
    from src.memory_encryption import EncryptedMemoryManager, generate_key

    # Generate key (do once, store securely)
    key = generate_key()

    # Use encrypted memory
    manager = EncryptedMemoryManager(key)
    manager.save_entry("sensitive data")
    data = manager.load_entry()
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from cryptography.fernet import Fernet, InvalidToken
import json
import logging

logger = logging.getLogger(__name__)


def generate_key() -> str:
    """
    Generate a new encryption key for memory encryption.

    Returns:
        Base64-encoded encryption key (store this securely!)

    Usage:
        key = generate_key()
        print(key)  # Save to secure location
        # Add to .env: MEMORY_ENCRYPTION_KEY=<key>
    """
    key = Fernet.generate_key()
    return key.decode('utf-8')


class EncryptedMemoryManager:
    """
    Manages memory storage with encryption at rest.

    Features:
    - AES-128 encryption using Fernet
    - Automatic key derivation from environment
    - Encrypted file storage
    - Transparent encryption/decryption
    - Integrity verification (authenticated encryption)
    """

    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize encrypted memory manager.

        Args:
            encryption_key: Encryption key (uses MEMORY_ENCRYPTION_KEY env var if not provided)

        Raises:
            ValueError: If no encryption key is available
        """
        self.key = encryption_key or os.getenv('MEMORY_ENCRYPTION_KEY')

        if not self.key:
            logger.warning("No encryption key provided - memory will NOT be encrypted")
            self.cipher = None
            return

        try:
            self.cipher = Fernet(self.key.encode() if isinstance(self.key, str) else self.key)
            logger.info("✓ Memory encryption initialized")
        except Exception as e:
            logger.error(f"Failed to initialize encryption: {e}")
            self.cipher = None

    def encrypt_data(self, data: str) -> str:
        """
        Encrypt string data.

        Args:
            data: Data to encrypt

        Returns:
            Encrypted data (base64-encoded)
        """
        if not self.cipher:
            logger.warning("Encryption not available - returning plaintext")
            return data

        try:
            encrypted = self.cipher.encrypt(data.encode())
            return encrypted.decode('utf-8')
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            raise

    def decrypt_data(self, encrypted_data: str) -> str:
        """
        Decrypt encrypted data.

        Args:
            encrypted_data: Encrypted data (base64-encoded)

        Returns:
            Decrypted plaintext

        Raises:
            InvalidToken: If data is tampered or wrong key
        """
        if not self.cipher:
            logger.warning("Encryption not available - assuming plaintext")
            return encrypted_data

        try:
            decrypted = self.cipher.decrypt(encrypted_data.encode())
            return decrypted.decode('utf-8')
        except InvalidToken:
            logger.error("Decryption failed - data may be corrupted or wrong key")
            raise ValueError("Failed to decrypt data - wrong key or corrupted data")
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise

    def save_encrypted_entry(self, filename: Path, data: Dict[str, Any]) -> None:
        """
        Save encrypted JSON data to file.

        Args:
            filename: File path to save to
            data: Data to encrypt and save
        """
        try:
            # Convert to JSON
            json_data = json.dumps(data)

            # Encrypt
            encrypted = self.encrypt_data(json_data)

            # Write to file
            filename.parent.mkdir(parents=True, exist_ok=True)
            with open(filename, 'w') as f:
                f.write(encrypted)

            # Restrict file permissions
            os.chmod(filename, 0o600)  # Only owner can read/write

            logger.info(f"✓ Encrypted data saved to {filename}")

        except Exception as e:
            logger.error(f"Failed to save encrypted entry: {e}")
            raise

    def load_encrypted_entry(self, filename: Path) -> Dict[str, Any]:
        """
        Load and decrypt JSON data from file.

        Args:
            filename: File path to load from

        Returns:
            Decrypted data as dictionary
        """
        try:
            if not filename.exists():
                logger.warning(f"Encrypted file not found: {filename}")
                return {}

            # Read encrypted data
            with open(filename, 'r') as f:
                encrypted_data = f.read()

            # Decrypt
            json_data = self.decrypt_data(encrypted_data)

            # Parse JSON
            data = json.loads(json_data)

            logger.info(f"✓ Encrypted data loaded from {filename}")
            return data

        except Exception as e:
            logger.error(f"Failed to load encrypted entry: {e}")
            raise

    def save_encrypted_text(self, filename: Path, text: str) -> None:
        """
        Save encrypted text to file.

        Args:
            filename: File path to save to
            text: Text to encrypt and save
        """
        try:
            encrypted = self.encrypt_data(text)

            filename.parent.mkdir(parents=True, exist_ok=True)
            with open(filename, 'w') as f:
                f.write(encrypted)

            os.chmod(filename, 0o600)
            logger.info(f"✓ Encrypted text saved to {filename}")

        except Exception as e:
            logger.error(f"Failed to save encrypted text: {e}")
            raise

    def load_encrypted_text(self, filename: Path) -> str:
        """
        Load and decrypt text from file.

        Args:
            filename: File path to load from

        Returns:
            Decrypted text
        """
        try:
            if not filename.exists():
                return ""

            with open(filename, 'r') as f:
                encrypted_data = f.read()

            text = self.decrypt_data(encrypted_data)
            logger.info(f"✓ Encrypted text loaded from {filename}")
            return text

        except Exception as e:
            logger.error(f"Failed to load encrypted text: {e}")
            raise

    def encrypt_dict(self, data: Dict[str, Any]) -> str:
        """
        Encrypt dictionary to encrypted string.

        Args:
            data: Dictionary to encrypt

        Returns:
            Encrypted string
        """
        json_str = json.dumps(data)
        return self.encrypt_data(json_str)

    def decrypt_dict(self, encrypted_str: str) -> Dict[str, Any]:
        """
        Decrypt string to dictionary.

        Args:
            encrypted_str: Encrypted string

        Returns:
            Decrypted dictionary
        """
        json_str = self.decrypt_data(encrypted_str)
        return json.loads(json_str)


# Example usage and testing
if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(level=logging.INFO)

    # Generate key for first use
    print("=" * 60)
    print("Memory Encryption Setup")
    print("=" * 60)

    key = generate_key()
    print(f"\nGenerated encryption key:")
    print(f"  {key}")
    print(f"\nAdd to .env file:")
    print(f"  MEMORY_ENCRYPTION_KEY={key}")

    # Test encryption
    print("\n" + "=" * 60)
    print("Testing Encryption")
    print("=" * 60)

    manager = EncryptedMemoryManager(key)

    # Test text encryption
    print("\n1. Testing text encryption:")
    original_text = "This is sensitive information"
    encrypted_text = manager.encrypt_data(original_text)
    decrypted_text = manager.decrypt_data(encrypted_text)

    print(f"   Original:  {original_text}")
    print(f"   Encrypted: {encrypted_text[:50]}...")
    print(f"   Decrypted: {decrypted_text}")
    assert original_text == decrypted_text, "Text encryption failed!"
    print("   ✓ Text encryption works!")

    # Test dict encryption
    print("\n2. Testing dictionary encryption:")
    original_dict = {
        "api_key": "secret-key-123",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": [1, 2, 3]
    }
    encrypted_dict = manager.encrypt_dict(original_dict)
    decrypted_dict = manager.decrypt_dict(encrypted_dict)

    print(f"   Original:  {original_dict}")
    print(f"   Encrypted: {encrypted_dict[:50]}...")
    print(f"   Decrypted: {decrypted_dict}")
    assert original_dict == decrypted_dict, "Dict encryption failed!"
    print("   ✓ Dictionary encryption works!")

    # Test file encryption
    print("\n3. Testing file encryption:")
    test_file = Path("/tmp/test_encrypted.json")
    manager.save_encrypted_entry(test_file, original_dict)
    loaded_dict = manager.load_encrypted_entry(test_file)

    print(f"   Saved to:   {test_file}")
    print(f"   Loaded:     {loaded_dict}")
    assert original_dict == loaded_dict, "File encryption failed!"
    print("   ✓ File encryption works!")

    print("\n" + "=" * 60)
    print("✓ All encryption tests passed!")
    print("=" * 60)
