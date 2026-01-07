# Build stage
FROM golang:1.22-alpine AS go-builder
WORKDIR /build
COPY helpers/ ./helpers/
RUN cd helpers && CGO_ENABLED=0 go build -o cu-du-helpers .

# Python MCP server
FROM python:3.12-slim AS mcp-server
RUN apt-get update && apt-get install -y curl \
    && curl -LO "https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl" \
    && chmod +x kubectl && mv kubectl /usr/local/bin/

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/src/
COPY --from=go-builder /build/helpers/cu-du-helpers /app/helpers/
RUN chmod +x /app/helpers/cu-du-helpers

ENV PYTHONPATH=/app/src
EXPOSE 8000
CMD ["python", "-m", "cu_du_mcp.mcp_server"]
