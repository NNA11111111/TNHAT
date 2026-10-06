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

print("Augmenting Chukyu Vocab with hardcore distractors...")
for day_name, day_items in data.get('chukyu', {}).get('vocab', {}).items():
    day_words = [v['word'] for v in day_items if v.get('word')]
    day_meanings = [v['meaning'] for v in day_items if v.get('meaning')]
    
    for v in day_items:
        w = v.get('word') or v.get('front', '')
        m = v.get('meaning', '')
        v['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3)
        v['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_ck_vocab_meanings, n=3)

print("Saving data.json...")
with open('data.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("Saving data.js...")
with open('data.js', 'w', encoding='utf-8') as f:
    f.write('window.FLASHCARD_DATA = ')
    json.dump(data, f, ensure_ascii=False)
    f.write(';\n')

print("SUCCESS: Updated data.json and data.js with Hardcore JLPT distractors!")
