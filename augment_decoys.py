"""
Add Hardcore JLPT distractors to data.json and update data.js
"""

import json
import sys
from distractor_generator import generate_japanese_decoys, generate_vietnamese_decoys

sys.stdout.reconfigure(encoding='utf-8')

with open('data.json', encoding='utf-8') as f:
    data = json.load(f)

# Global meanings for fallback
all_dm_kanji_meanings = [
    item.get('meaning', '')
    for day in data.get('dungmori', {}).get('kanji', {}).values()
    for item in day
] + [
    ex.get('meaning', '')
    for day in data.get('dungmori', {}).get('kanji', {}).values()
    for item in day
    for ex in item.get('examples', [])
]

all_dm_vocab_meanings = [
    item.get('meaning', '')
    for day in data.get('dungmori', {}).get('vocab', {}).values()
    for item in day
]

all_ck_vocab_meanings = [
    item.get('meaning', '')
    for day in data.get('chukyu', {}).get('vocab', {}).values()
    for item in day
]

all_dm_grammar_meanings = [
    item.get('meaning', '')
    for day in data.get('dungmori', {}).get('grammar', {}).values()
    for item in day
]

print("Augmenting Dũng Mori Kanji with hardcore distractors...")
for day_name, day_items in data.get('dungmori', {}).get('kanji', {}).items():
    day_words = [k['character'] for k in day_items] + [ex['word'] for k in day_items for ex in k.get('examples', []) if ex.get('word')]
    day_meanings = [k['meaning'] for k in day_items if k.get('meaning')] + [ex['meaning'] for k in day_items for ex in k.get('examples', []) if ex.get('meaning')]
    
    for k in day_items:
        # Kanji character distractors
        k['jap_decoys'] = generate_japanese_decoys(k['character'], day_words, n=3, target_kanji=k['character'])
        k['viet_decoys'] = generate_vietnamese_decoys(k['meaning'], day_meanings, all_dm_kanji_meanings, n=3)
        
        # Examples distractors
        for ex in k.get('examples', []):
            w = ex.get('word', '')
            m = ex.get('meaning', '')
            ex['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3, target_kanji=k['character'])
            ex['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_dm_kanji_meanings, n=3)

print("Augmenting Dũng Mori Vocab with hardcore distractors...")
for day_name, day_items in data.get('dungmori', {}).get('vocab', {}).items():
    day_words = [v['word'] for v in day_items if v.get('word')]
    day_meanings = [v['meaning'] for v in day_items if v.get('meaning')]
    
    for v in day_items:
        w = v.get('word') or v.get('front', '')
        m = v.get('meaning', '')
        v['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3)
        v['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_dm_vocab_meanings, n=3)

print("Augmenting Dũng Mori Grammar with distractors...")
for day_name, day_items in data.get('dungmori', {}).get('grammar', {}).items():
    day_words = [g.get('front') or g.get('structure', '') for g in day_items]
    day_meanings = [g.get('meaning', '') for g in day_items if g.get('meaning')]
    
    for g in day_items:
        w = g.get('front') or g.get('structure', '')
        m = g.get('meaning', '')
        g['jap_decoys'] = [other for other in day_words if other != w][:3]
        if len(g['jap_decoys']) < 3:
            for gm in [item.get('front', '') for day in data['dungmori']['grammar'].values() for item in day]:
                if gm != w and gm not in g['jap_decoys']:
                    g['jap_decoys'].append(gm)
                    if len(g['jap_decoys']) >= 3:
                        break
        g['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_dm_grammar_meanings, n=3)

all_ck_grammar_meanings = [
    item.get('meaning', '')
    for day in data.get('chukyu', {}).get('grammar', {}).values()
    for item in day
]
all_grammar_meanings = all_dm_grammar_meanings + all_ck_grammar_meanings

print("Augmenting Chukyu Vocab with hardcore distractors...")
for day_name, day_items in data.get('chukyu', {}).get('vocab', {}).items():
    day_words = [v['word'] for v in day_items if v.get('word')]
    day_meanings = [v['meaning'] for v in day_items if v.get('meaning')]
    
    for v in day_items:
        w = v.get('word') or v.get('front', '')
        m = v.get('meaning', '')
        v['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3)
        v['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_ck_vocab_meanings, n=3)

print("Augmenting Chukyu Grammar with distractors...")
for day_name, day_items in data.get('chukyu', {}).get('grammar', {}).items():
    day_words = [g.get('front') or g.get('structure', '') for g in day_items]
    day_meanings = [g.get('meaning', '') for g in day_items if g.get('meaning')]
    
    for g in day_items:
        w = g.get('front') or g.get('structure', '')
        m = g.get('meaning', '')
        g['jap_decoys'] = [other for other in day_words if other != w][:3]
        if len(g['jap_decoys']) < 3:
            for gm in [item.get('front', '') or item.get('structure', '') for day in data['chukyu']['grammar'].values() for item in day]:
                if gm != w and gm not in g['jap_decoys']:
                    g['jap_decoys'].append(gm)
                    if len(g['jap_decoys']) >= 3:
                        break
        if len(g['jap_decoys']) < 3:
            for gm in [item.get('front', '') or item.get('structure', '') for day in data.get('dungmori', {}).get('grammar', {}).values() for item in day]:
                if gm != w and gm not in g['jap_decoys']:
                    g['jap_decoys'].append(gm)
                    if len(g['jap_decoys']) >= 3:
                        break
        g['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_grammar_meanings, n=3)

# Universal safeguard to guarantee strictly 3 decoys for every entry
all_kanji_chars = [k['character'] for day in data.get('dungmori', {}).get('kanji', {}).values() for k in day]
all_vocab_words = [v.get('word', '') for c in ['dungmori', 'chukyu'] for day in data.get(c, {}).get('vocab', {}).values() for v in day if v.get('word')]
all_grammar_patterns = [g.get('front', '') for c in ['dungmori', 'chukyu'] for day in data.get(c, {}).get('grammar', {}).values() for g in day if g.get('front')]
all_vocab_meanings = all_dm_vocab_meanings + all_ck_vocab_meanings

def pad_decoys(entry, target_val, decoys_key, pool):
    decs = entry.get(decoys_key, [])
    if len(decs) < 3:
        for p in pool:
            if p and p != target_val and p not in decs:
                decs.append(p)
                if len(decs) == 3:
                    break
    entry[decoys_key] = decs[:3]

for day in data.get('dungmori', {}).get('kanji', {}).values():
    for k in day:
        pad_decoys(k, k['character'], 'jap_decoys', all_kanji_chars)
        pad_decoys(k, k['meaning'], 'viet_decoys', all_dm_kanji_meanings)
        for ex in k.get('examples', []):
            pad_decoys(ex, ex.get('word', ''), 'jap_decoys', all_vocab_words + all_kanji_chars)
            pad_decoys(ex, ex.get('meaning', ''), 'viet_decoys', all_dm_kanji_meanings)

for c in ['dungmori', 'chukyu']:
    for day in data.get(c, {}).get('vocab', {}).values():
        for v in day:
            pad_decoys(v, v.get('word', ''), 'jap_decoys', all_vocab_words)
            pad_decoys(v, v.get('meaning', ''), 'viet_decoys', all_vocab_meanings)

    for day in data.get(c, {}).get('grammar', {}).values():
        for g in day:
            pad_decoys(g, g.get('front', ''), 'jap_decoys', all_grammar_patterns)
            pad_decoys(g, g.get('meaning', ''), 'viet_decoys', all_grammar_meanings)

print("Saving data.json...")
with open('data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Saving data.js...")
with open('data.js', 'w', encoding='utf-8') as f:
    f.write('window.FLASHCARD_DATA = ')
    json.dump(data, f, ensure_ascii=False)
    f.write(';\n')

print("SUCCESS: Updated data.json and data.js with Hardcore JLPT distractors!")
