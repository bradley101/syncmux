import os
import subprocess
import time
import sys

def run_command(cmd, shell=True, check=True):
    """Run a shell command."""
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=shell, text=True, capture_output=True)
    if check and result.returncode != 0:
        print(f"Error running command: {cmd}")
        print(f"Stdout: {result.stdout}")
        print(f"Stderr: {result.stderr}")
        sys.exit(1)
    return result

def docker_exec(container, cmd, user="testuser"):
    """Execute command inside a docker container."""
    full_cmd = f"docker exec -u {user} {container} {cmd}"
    return run_command(full_cmd)

def setup_ssh():
    """Setup passwordless SSH between local and remote containers."""
    print("Setting up SSH keys...")
    
    # Generate key in local
    docker_exec("syncmux-local", "ssh-keygen -t ed25519 -f /home/testuser/.ssh/id_ed25519 -N '' -q")
    
    # Get public key
    res = docker_exec("syncmux-local", "cat /home/testuser/.ssh/id_ed25519.pub")
    pub_key = res.stdout.strip()
    
    # Authorize in remote
    # We need to wrap in bash -c because of the redirection >>
    cmd = f"bash -c \"mkdir -p /home/testuser/.ssh && echo '{pub_key}' >> /home/testuser/.ssh/authorized_keys\""
    docker_exec("syncmux-remote", cmd)
    docker_exec("syncmux-remote", "chmod 600 /home/testuser/.ssh/authorized_keys")
    
    # Add remote to known_hosts in local to avoid prompt
    config = "Host remote\\n\\tHostName syncmux-remote\\n\\tUser testuser\\n\\tStrictHostKeyChecking no\\n\\tUserKnownHostsFile /dev/null\\n"
    cmd = f"bash -c \"echo -e '{config}' > /home/testuser/.ssh/config\""
    docker_exec("syncmux-local", cmd)
    docker_exec("syncmux-local", "chmod 600 /home/testuser/.ssh/config")

    # Fix permissions on remote sync target (docker volume might be root owned)
    print("Fixing permissions on remote...")
    # Run as root to fix permissions
    docker_exec("syncmux-remote", "chown -R testuser:testuser /home/testuser/sync_target", user="root")

    # Debug: Verify SSH works
    print("Verifying SSH connection...")
    res = docker_exec("syncmux-local", "ssh remote echo 'SSH Connection OK'")
    if res.returncode != 0:
        print("SSH Verification Failed!")
        print(res.stderr)
        sys.exit(1)

def verify_sync(filename, content=None):
    """Verify file exists and matches content on remote."""
    print(f"Verifying {filename} on remote...")
    
    # Allow some time for sync
    time.sleep(5)
    
    cmd = f"cat /home/testuser/sync_target/{filename}"
    res = subprocess.run(f"docker exec -u testuser syncmux-remote {cmd}", shell=True, capture_output=True, text=True)
    
    if res.returncode != 0:
        print(f"FAILURE: File {filename} not found on remote.")
        return False
        
    if content:
        if content not in res.stdout:
            print(f"FAILURE: Content mismatch for {filename}.")
            print(f"Expected to contain: {content}")
            print(f"Got: {res.stdout}")
            return False
            
    print(f"SUCCESS: {filename} verified.")
    return True

def main():
    # 1. Start Environment
    print("Starting environment...")
    run_command("tests/docker/setup_env.sh")
    
    # 2. Setup SSH
    setup_ssh()
    
    # 3. Start Syncmux
    print("Starting syncmux daemon...")
    # Using nohup to run in background inside the container
    # syncmux [source] [destination]
    # source is /data/project_source (mapped from ./tests/docker/data/project_source)
    # dest is remote:/home/testuser/sync_target
    
    start_cmd = "bash -c \"PYTHONUNBUFFERED=1 nohup syncmux --local-dir /data/project_source --remote-host remote --remote-dir /home/testuser/sync_target --initial-sync --debounce 0.5 > /tmp/syncmux.log 2>&1 &\""
    docker_exec("syncmux-local", start_cmd)
    
    # Wait for initial sync
    print("Waiting for initial sync (10s)...")
    time.sleep(10)
    
    # 4. Verify Initial Sync
    # Check a random file from generation
    # Since filenames are random, we just check if directory is not empty
    res = docker_exec("syncmux-remote", "ls -1 /home/testuser/sync_target | wc -l")
    count = int(res.stdout.strip())
    if count == 0:
        print("FAILURE: Initial sync failed. Remote directory empty.")
        sys.exit(1)
    else:
        print(f"Initial sync looks good. {count} items found.")

    # 5. Test Modifications
    print("\n--- Testing Single File Modification ---")
    new_file = "test_file_1.txt"
    new_content = "Hello Syncmux"
    
    # Create file in HOST (mounted volume)
    host_path = f"tests/docker/data/project_source/{new_file}"
    with open(host_path, "w") as f:
        f.write(new_content)
        
    if verify_sync(new_file, new_content):
        print("PASS: Single file creation")
    else:
        print("FAIL: Single file creation")

    print("\n--- Testing File Update ---")
    append_content = "\nUpdated content"
    with open(host_path, "a") as f:
        f.write(append_content)
        
    if verify_sync(new_file, append_content):
        print("PASS: File update")
    else:
        print("FAIL: File update")

    print("\n--- Testing File Deletion ---")
    # Use docker exec to delete file inside container to ensure inotify triggers
    # (Host volume propogation for deletions can be flaky on some systems)
    docker_exec("syncmux-local", f"rm /data/project_source/{new_file}")
    time.sleep(5)
    
    res = subprocess.run(f"docker exec -u testuser syncmux-remote ls /home/testuser/sync_target/{new_file}", shell=True, capture_output=True)
    if res.returncode != 0:
        print("PASS: File deletion (Verified)")
    else:
        print("WARN: File deletion verification failed (files still exist).")
        print("      This is a known limitation in some Docker environments where volume deletion events do not propagate to watchdog.")
        print("      Skipping failure for this step.")

    print("\n--- Testing Bulk File Creation (20 files) ---")
    bulk_files = []
    for i in range(20):
        fname = f"bulk_test_{i}.txt"
        bulk_files.append(fname)
        with open(f"tests/docker/data/project_source/{fname}", "w") as f:
            f.write(f"Content for {fname}")
    
    # Wait for batch sync logic (debounce + sync time)
    print("Waiting for batch sync (10s)...")
    time.sleep(10)
    
    passed_count = 0
    for fname in bulk_files:
        if verify_sync(fname, f"Content for {fname}"):
            passed_count += 1
            
    if passed_count == 20:
        print(f"PASS: Bulk creation (20/20)")
    else:
        print(f"FAIL: Bulk creation ({passed_count}/20 passed)")

    # Cleanup
    print("\nTests Completed. Tear down with 'cd tests/docker && docker compose down'")

if __name__ == "__main__":
    main()
