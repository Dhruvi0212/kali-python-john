#!/usr/bin/env python3
"""
John the Ripper automation demo
Creates 200 random MD5 hashes, cracks them with John, shows results.
Tested on Kali 2024.x with John built in ~/src/john/run/john
"""

import os
import sys
import time
import string
import secrets
import hashlib
import pathlib
import subprocess
import threading
from collections import Counter

# ---------- configuration ---------------------------------------------------
JOHN_PATH   = pathlib.Path.home() / "src/john/run/john"
HASH_FILE   = pathlib.Path("fake200.hash")
WORD_DIR    = pathlib.Path("wordlists")
ROCKYOU_MINI= WORD_DIR / "rockyou-mini.txt"
CUSTOM_DICT = WORD_DIR / "custom.txt"
MASK_TRIALS = ["?l?l?l?l?l?l", "?d?d?d?d?d?d", "?u?l?l?l?l?d"]  # quick masks
MAX_RUN_TIME= 300          # seconds before we kill John (5 min safety)
# ---------------------------------------------------------------------------

# ---------- helpers ---------------------------------------------------------
def print_banner(msg):
    print("\n" + "="*60 + f"\n{msg}\n" + "="*60)

def run(cmd, capture=True, live=False):
    """Run shell cmd, show output live if requested."""
    if isinstance(cmd, list):
        cmd = [str(c) for c in cmd]
    print("[CMD] " + " ".join(cmd))
    if live:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            print(line, end="")
        proc.wait()
        return proc.returncode == 0
    else:
        result = subprocess.run(cmd, capture_output=capture, text=True)
        return result

def john_exists():
    return JOHN_PATH.exists()

# ---------- word-list builders ----------------------------------------------
def build_rockyou_mini(lines=50_000):
    """Grab first 50k lines from rockyou.txt (fast download)."""
    WORD_DIR.mkdir(exist_ok=True)
    if ROCKYOU_MINI.exists():
        return
    print("Building mini-rockyou …")
    rockyou_full = pathlib.Path.home() / "src/john/run/rockyou.txt"
    if rockyou_full.exists():
        txt = rockyou_full.read_text(errors="ignore").splitlines()[:lines]
    else:
        # quick fetch if missing
        url = "https://github.com/danielmiessler/SecLists/raw/master/Passwords/Leaked-Databases/rockyou.txt.tar.gz"
        run(["wget", "-q", url, "-O", "rock.tgz"])
        run(["tar", "-xzf", "rock.tgz"])
        txt = pathlib.Path("rockyou.txt").read_text(errors="ignore").splitlines()[:lines]
        pathlib.Path("rockyou.txt").unlink(missing_ok=True)
        pathlib.Path("rock.tgz").unlink(missing_ok=True)
    ROCKYOU_MINI.write_text("\n".join(txt))

def build_custom_dict():
    """Append small custom set: seasons, years, keyboard walks."""
    data = [
        "password", "123456", "qwerty", "letmein", "welcome", "admin",
        "summer2024", "winter2024", "spring", "autumn", "sunshine",
        "iloveyou", "football", "baseball", "dragon", "monkey",
        "superman", "starwars", "master", "hello", "freedom"
    ]
    # add years 1980-2030
    data += [str(y) for y in range(1980, 2031)]
    # simple keyboard walks
    data += ["qwe123", "1q2w3e", "zxcvbn", "asdfgh"]
    CUSTOM_DICT.write_text("\n".join(data))

# ---------- hash generator --------------------------------------------------
def random_password(min_len=6, max_len=8):
    alphabet = string.ascii_letters + string.digits
    length = secrets.choice(range(min_len, max_len + 1))
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def create_hash_file(count=200):
    print(f"Generating {count} random MD5 hashes …")
    lines = []
    for i in range(1, count + 1):
        pw = random_password()
        h = hashlib.md5(pw.encode()).hexdigest()
        lines.append(f"user{i:03d}:{h}")
    HASH_FILE.write_text("\n".join(lines))
    print(f"Saved -> {HASH_FILE}")

# ---------- cracking --------------------------------------------------------
def crack_with_wordlist(wordlist, rules=None):
    cmd = [JOHN_PATH, f"--wordlist={wordlist}", str(HASH_FILE)]
    if rules:
        cmd.append(f"--rules={rules}")
    return run(cmd, live=True)

def crack_with_mask(mask):
    cmd = [JOHN_PATH, f"--mask={mask}", str(HASH_FILE)]
    return run(cmd, live=True)

# ---------- progress watcher (optional thread) -----------------------------
def progress_watcher():
    """Print john status every 10 s until finished."""
    while True:
        time.sleep(10)
        result = run([JOHN_PATH, "--status"], capture=True)
        if result.returncode != 0:
            break
        print("[STATUS]", result.stdout.splitlines()[0])

# ---------- results ---------------------------------------------------------
def show_results():
    result = run([JOHN_PATH, "--show", str(HASH_FILE)], capture=True)
    lines = result.stdout.splitlines()
    cracked = [l.split(":")[0] for l in lines if ":" in l]
    total = len(HASH_FILE.read_text().splitlines())
    print_banner("CRACKED PASSWORDS")
    for u, p in zip(cracked, lines):
        print(u, "->", p.split(":")[-1])
    print(f"\nTotal cracked: {len(cracked)} / {total}")
    return cracked

def stats(cracked):
    """Tiny stats: most common lengths & endings."""
    print_banner("STATS")
    lengths = [len(p) for p in cracked]
    endings = [p[-2:] for p in cracked]
    print("Length freq :", Counter(lengths).most_common(3))
    print("Ending freq :", Counter(endings).most_common(3))

# ---------- main ------------------------------------------------------------
def main():
    if not john_exists():
        print("John not found at", JOHN_PATH)
        print("Please build John first (~/src/john/run/john)")
        sys.exit(1)

    print_banner("1. PREP WORDLISTS")
    build_rockyou_mini()
    build_custom_dict()

    print_banner("2. CREATE 200 RANDOM MD5 HASHES")
    create_hash_file()

    print_banner("3. WORDLIST ATTACK (rockyou-mini + best64 rules)")
    crack_with_wordlist(ROCKYOU_MINI, rules="best64")

    print_banner("4. CUSTOM DICT ATTACK")
    crack_with_wordlist(CUSTOM_DICT)

    print_banner("5. MASK ATTACKS (short masks)")
    for m in MASK_TRIALS:
        print("Trying mask", m)
        crack_with_mask(m)

    print_banner("6. FINAL RESULTS")
    cracked = show_results()
    if cracked:
        stats(cracked)

    print("\nDone!")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAborted by user")