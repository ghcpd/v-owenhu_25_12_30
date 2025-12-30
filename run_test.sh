#!/bin/bash

# Test runner for Linux/macOS

export DB_PASSWORD="test_password_from_env"

mkdir -p logs

cd "$(dirname "$0")"

python3 auto_test.py
