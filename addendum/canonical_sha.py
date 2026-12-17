"""canonical_sha.py - reproducible per-case digests for cases.json (added in v4).
The stored case_sha was computed while each record still held the local output path ('_dir') and before
'dt_s' was added, so it cannot be recomputed from cases.json. This script hashes each record without
case_sha and dt_s, with sorted keys, and writes one digest per case plus a digest of the digests.
Usage: python3 canonical_sha.py <cases.json> <out.json>"""
import sys, json, hashlib
cs = json.load(open(sys.argv[1]))
out = []
for r in cs:
    b = {k: v for k, v in r.items() if k not in ('case_sha', 'dt_s')}
    out.append(hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest())
json.dump(dict(n=len(out), all=hashlib.sha256(''.join(out).encode()).hexdigest(), per_case=out), open(sys.argv[2], 'w'), indent=0)
print(len(out), hashlib.sha256(''.join(out).encode()).hexdigest())
