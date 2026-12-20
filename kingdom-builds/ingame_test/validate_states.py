"""Check every block state Sunhaven uses against the server's own block report (generated/reports/blocks.json)."""
import json
import sys

report = json.load(open(sys.argv[1]))
states = json.load(open(sys.argv[2]))
bad = []
for s in states:
    if not s.startswith('minecraft:'):
        continue                     # blocks from the world's own mods (its terrain), not placed by the build
    base, _, props = s.partition('[')
    if base not in report:
        bad.append(f'{s}: no such block')
        continue
    known = report[base].get('properties', {})
    for kv in filter(None, props.rstrip(']').split(',')):
        k, v = kv.split('=')
        if k not in known:
            bad.append(f'{s}: {base} has no property "{k}" (it has {sorted(known)})')
        elif v not in known[k]:
            bad.append(f'{s}: "{k}" cannot be "{v}" (allowed {known[k]})')
print(f'{len(states)} block states checked, {len(bad)} problems')
for b in bad:
    print('FAIL', b)
sys.exit(1 if bad else 0)
