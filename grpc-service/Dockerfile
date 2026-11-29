# Reproducible course baseline; this packages code, not persistent data.
FROM python:3.13.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Install before copying code: code edits can reuse this dependency layer.
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY proto/items.proto ./proto/items.proto
COPY generate.py ./
# Compile with the same pinned tools used in the local virtual environment.
RUN python generate.py
COPY stories.py store.py server.py client.py ./

# Bind inside the container, then publish a LOOPBACK host port with docker run.
ENV GRPC_HOST=0.0.0.0 GRPC_PORT=50051 PROJECT_STORY=greenhouse LOOKUP_DELAY_SECONDS=0 LIST_ITEM_DELAY_SECONDS=0
EXPOSE 50051

# Ordinary application code needs no root privileges.
RUN useradd --uid 1000 --create-home appuser
USER 1000:1000
CMD ["python", "server.py"]
