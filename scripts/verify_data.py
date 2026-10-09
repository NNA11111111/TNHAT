import json, os
DATA_PATH = os.path.join(os.path.dirname(__file__), '..', 'data.json') if not os.path.exists('data.json') else 'data.json'
with open(DATA_PATH, encoding='utf-8') as f:
    d = json.load(f)

checks = []

# 1. Kanji
for day, items in d['dungmori']['kanji'].items():
    for k in items:
        if len(k.get('jap_decoys', [])) != 3 or len(k.get('viet_decoys', [])) != 3:
            checks.append(f"Kanji {k['character']} bad decoy count")
        for ex in k.get('examples', []):
            if len(ex.get('jap_decoys', [])) != 3 or len(ex.get('viet_decoys', [])) != 3:
                checks.append(f"Kanji Ex {ex.get('word')} bad decoy count")

# 2. Vocab DM
for day, items in d['dungmori']['vocab'].items():
    for v in items:
        if len(v.get('jap_decoys', [])) != 3 or len(v.get('viet_decoys', [])) != 3:
            checks.append(f"DM Vocab {v.get('word')} bad decoy count")

# 3. Grammar
for day, items in d['dungmori']['grammar'].items():
    for g in items:
        if len(g.get('jap_decoys', [])) != 3 or len(g.get('viet_decoys', [])) != 3:
            checks.append(f"Grammar {g.get('front')} bad decoy count")

# 4. Vocab CK
for day, items in d.get('chukyu', {}).get('vocab', {}).items():
    for v in items:
        if len(v.get('jap_decoys', [])) != 3 or len(v.get('viet_decoys', [])) != 3:
            checks.append(f"CK Vocab {v.get('word')} bad decoy count")

# 5. Grammar CK
for day, items in d.get('chukyu', {}).get('grammar', {}).items():
    for g in items:
        if len(g.get('jap_decoys', [])) != 3 or len(g.get('viet_decoys', [])) != 3:
            checks.append(f"CK Grammar {g.get('front')} bad decoy count")

print(f"Total issues found: {len(checks)}")
if checks:
    print("First 5 issues:", checks[:5])
else:
    print("VERIFICATION PASSED: ALL items across Kanji, Vocab, Grammar, and Chukyu have exactly 3 jap_decoys and 3 viet_decoys!")
