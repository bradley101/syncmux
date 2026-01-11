#!/bin/bash
set -e

# Ensure we are in the directory of the script
cd "$(dirname "$0")"

echo "Building Base Image..."
# Build base image from repo root
cd ../..
docker build -t syncmux-base -f tests/docker/Dockerfile.base .

echo "Generating Test Data..."
python3 tests/docker/generate_c_project.py tests/docker/data/project_source --files 50

echo "Starting Containers..."
cd tests/docker
docker compose up -d --build

echo "Environment Setup Complete."
echo "Remote container: syncmux-remote"
echo "Local container: syncmux-local"
