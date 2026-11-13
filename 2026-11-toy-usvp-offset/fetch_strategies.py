#!/usr/bin/env python3
"""Download fplll's BKZ strategies file (release 5.5.0) next to this script and check its SHA-256.

Needed when fpylll was installed from PyPI, whose wheel does not include it. fplll is distributed
under the LGPL 2.1 or later; the file is fetched from its repository, not redistributed here.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

URL = 'https://raw.githubusercontent.com/fplll/fplll/5.5.0/strategies/default.json'
SHA256 = 'f516b0a6f0c580cff72e1e2c3562c44dc6f17e8f99613e9e4020e35481b27a18'
target = Path(__file__).resolve().parent / 'default.json'

data = urllib.request.urlopen(URL, timeout=60).read()
digest = hashlib.sha256(data).hexdigest()
if digest != SHA256:
    sys.exit(f'unexpected content: sha256 {digest}')
target.write_bytes(data)
print(f'{target.name}: {len(data)} bytes, sha256 verified')
