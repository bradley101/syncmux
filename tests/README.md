# Containerized Test Framework 🐳

This directory contains a Docker-based test framework designed to verify `syncmux` functionality in a simulated remote development environment.

## Design

The framework simulates a real-world scenario with two isolated environments:

1.  **Local Dev Machine (`syncmux-local`)**:
    *   Simulates your laptop.
    *   Has the source code mounted via a host volume (`./tests/docker/data/project_source`).
    *   Runs the `syncmux` daemon.
2.  **Remote Server (`syncmux-remote`)**:
    *   Simulates the destination server.
    *   Runs an SSH server (`sshd`).
    *   Has an internal Docker volume (`sync_target`) separate from the host to ensure true network synchronization.

### Components

*   **`tests/docker/`**: Contains Dockerfiles and orchestration scripts.
    *   `Dockerfile.base`: Setup with Python, rsync, SSH client/server.
    *   `Dockerfile.remote`: Starts SSHD.
    *   `Dockerfile.local`: Test runner client.
    *   `docker-compose.yml`: Defines the services and network.
*   **`tests/test_containerized.py`**: The main test runner script.
    *   Builds and starts containers.
    *   Sets up passwordless SSH keys automatically.
    *   Runs `syncmux`.
    *   Performs CRUD operations on files and verifies synchronization.

## Requirements

*   Docker
*   Docker Compose (or `docker compose` plugin)

## How It Works

1.  **Setup**: The runner calls `apps/docker/setup_env.sh` to build a base image and generate a dummy C project (50+ files) for testing.
2.  **Orchestration**: `docker compose up` starts the containers connected via a private bridge network.
3.  **SSH Config**: The runner generates an ed25519 keypair inside the local container and installs the public key into the remote container's `authorized_keys`.
4.  **Sync**: `syncmux` is started in the local container, mirroring the dummy project to the remote container.
5.  **Validation**:
    *   **Single File**: Creates/Updates a file and verifies it appears on remote.
    *   **Bulk**: Generates 20 files simultaneously to verify batch processing.
    *   **Deletion**: Verifies file removal (Note: Inotify events for deletions on Docker volumes can be flaky, so this step attempts verification but may skip failure).

## Running Tests

From the repository root:

```bash
python3 tests/test_containerized.py
```

To clean up manually:

```bash
cd tests/docker && docker compose down
```
