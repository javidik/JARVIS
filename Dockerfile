FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY its ./its
RUN pip install --no-cache-dir .
CMD ["uvicorn", "its.presentation.api:app", "--host", "0.0.0.0", "--port", "8000"]
