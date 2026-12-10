import os
import sys
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

# Add the Lambda directory to Python's import path
LAMBDA_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAMBDA_DIR))

# Provide test configuration before importing the Lambda module
os.environ["SENDER_EMAIL"] = "contact@example.com"
os.environ["RECIPIENT_EMAIL"] = "recipient@example.com"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"

# Prevent boto3 from creating a real AWS client during import
with patch("boto3.client"):
    import lambda_function as lambda_app


@pytest.fixture
def ses_mock(monkeypatch):
    """Replace the SES client with a mock for each test."""
    mock = Mock()
    monkeypatch.setattr(lambda_app, "ses", mock)
    return mock
