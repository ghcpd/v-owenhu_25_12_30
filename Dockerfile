FROM python:3.11-slim
WORKDIR /app
COPY . /app
RUN python -m pip install --upgrade pip
# no external requirements
CMD ["python", "auto_test.py"]
