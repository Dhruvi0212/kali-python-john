#!/usr/bin/env python3
import subprocess, shlex, sys

target = sys.argv[1] if len(sys.argv) > 1 else "scanme.nmap.org"
cmd = shlex.split(f"nmap -sS -F {target}")
print("[+]", " ".join(cmd))
subprocess.run(cmd)