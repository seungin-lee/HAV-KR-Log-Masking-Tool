#!/bin/bash
set -e

echo "Building HAV KR Log Masking Tool in Rocky Linux container..."

if ! podman image exists pyqt-builder; then
    echo "Building container image..."
    ./build_container.sh
fi

podman run --rm -it \
  -v "$(pwd):/workspace" \
  --workdir /workspace \
  pyqt-builder \
  bash -c "./build_executable.sh"
