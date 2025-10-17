#!/usr/bin/env bash
set -euo pipefail

image_name=snowglobe
container_name=snowglobe

# GPU support flag - set to true to enable GPU support
ENABLE_GPU=${ENABLE_GPU:-false}

# Build the image (only needs to happen once)
if [ -z "$(docker images -q "$image_name")" ]; then
  docker build -f Dockerfile -t "$image_name" \
    --build-arg uid="$(id -u)" \
    --build-arg ENABLE_GPU="$ENABLE_GPU" \
    --label "org.iqt.user=$USER" \
    .
fi

# Clean up existing container
if [ -n "$(docker ps -aq -f name="^${container_name}$")" ]; then
  docker rm -f "$container_name" >/dev/null 2>&1 || true
fi

# Run container with volume mount for development
if [ "$ENABLE_GPU" = "true" ]; then
  echo "Running with GPU support..."
  docker run --name "$container_name" \
    -it --rm --shm-size=64g \
    --gpus all \
    -p 8000:8000 \
    -v "$(pwd):/home/snowglobe/dev" \
    -w /home/snowglobe/dev \
    "$image_name"
else
  echo "Running CPU-only..."
  docker run --name "$container_name" \
    -it --rm --shm-size=64g \
    -p 8000:8000 \
    -v "$(pwd):/home/snowglobe/dev" \
    -w /home/snowglobe/dev \
    "$image_name"
fi