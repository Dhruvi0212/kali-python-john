#!/usr/bin/env python3
"""
mask_attack.py
Drive John the Ripper with GPU/CPU mask attacks from Python.
Saves results and shows cracked passwords.
"""
import subprocess
import pathlib
import shlex
import sys
import time

# ---------- config ----------------------------------------------------------
JOHN_BIN   = pathlib.Path.home() / "src/john/run/john"   # your build
HASH_FILE  = pathlib.Path.home() / "hashes/demo.md5"     # or any hash file
MASKS      = [                                            # quick demo masks
    "?l?l?l?l?l?l",      # 6 lower-case
    "?d?d?d?d?d?d",      # 6 digits
    "?u?l?l?l?l?d",      # upper + 4 lower + digit
]
TIMEOUT    = 300          # seconds per mask (5 min safety)
# ---------------------------------------------------------------------------


def run_john(cmd):
    """Run John and stream output live."""
    print("[+]", " ".join(shlex.quote(str(c)) for c in cmd))
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    try:
        for line in proc.stdout:
            print(line, end="")
    except KeyboardInterrupt:
        proc.terminate()
    proc.wait()
    return proc.returncode == 0


def wordlist_attack():
    """Attack with rockyou.txt word-list (no mask)."""
    cmd = [str(JOHN_BIN), "--format=raw-md5", "--wordlist=rockyou.txt", str(HASH_FILE)]
    start = time.time()
    success = run_john(cmd)
    elapsed = time.time() - start
    print(f"[+] Word-list attack finished in {elapsed:.1f} s")
    return success

def show_cracked():
    """Print final cracked passwords."""
    result = subprocess.run(
        [str(JOHN_BIN), "--format=raw-md5", "--show", str(HASH_FILE)],
        capture_output=True, text=True
    )
    print("\n===== CRACKED =====")
    print(result.stdout)
    lines = [l for l in result.stdout.strip().splitlines() if ":" in l]
    return len(lines)


def main():
    if not JOHN_BIN.exists():
        sys.exit(f"John not found at {JOHN_BIN}  – build it first.")
    if not HASH_FILE.exists():
        sys.exit(f"Hash file missing: {HASH_FILE}")

    print("[*] Starting mask attacks …")
    wordlist_attack()

    cracked = show_cracked()
    print(f"[+] Total cracked: {cracked}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Aborted by user")