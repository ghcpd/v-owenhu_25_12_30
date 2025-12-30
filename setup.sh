#!/bin/bash

# Setup script for Linux/macOS

set -e

echo "=== Security Backport Test Environment Setup ==="
echo "Platform: Linux/macOS"
echo ""

# Check if Python 3.7+ is available
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | awk '{print $2}')
echo "Python version: $PYTHON_VERSION"

# Create logs directory
if [ ! -d "logs" ]; then
    mkdir -p logs
    echo "Created logs directory"
fi

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

# Set environment variable
export DB_PASSWORD="test_password_from_env"

echo ""
echo "=== Setup Complete ==="
echo "Run tests with: python3 auto_test.py"
