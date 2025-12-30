FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY input.py input_backup.py new_version.py auto_test.py report.json ./

# Set environment variable for secure db_connect
ENV DB_PASSWORD="test_password_from_env"

CMD ["python", "auto_test.py"]
