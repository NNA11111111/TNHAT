"""
Final High-Precision Data Extractor for Japanese Flashcards
- Schema strictly isolates dungmori (kanji, vocab, grammar) and chukyu (vocab)
- Full furigana extraction with <ruby> tags
- Automatic translation for grammar examples missing Vietnamese
- Chunks: Dungmori Kanji (30), Vocab (30), Grammar (15); Chukyu Vocab (30)
- Outputs data.json and data.js
"""

import pymupdf
import pdfplumber
import json
import re
import sys
from deep_translator import GoogleTranslator

import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == 'scripts' else SCRIPT_DIR
DOCS_DIR = os.path.join(ROOT_DIR, 'docs')

DUNGMORI_PDF = os.path.join(DOCS_DIR, "DUNGMORI_Tổng hợp N3 (Ebook).pdf") if os.path.exists(os.path.join(DOCS_DIR, "DUNGMORI_Tổng hợp N3 (Ebook).pdf")) else "DUNGMORI_Tổng hợp N3 (Ebook).pdf"
CHUKYU_PDF = os.path.join(DOCS_DIR, "【DUT】中級へ行こう単語リスト.pdf") if os.path.exists(os.path.join(DOCS_DIR, "【DUT】中級へ行こう単語リスト.pdf")) else "【DUT】中級へ行こう単語リスト.pdf"
OUTPUT_JSON = os.path.join(ROOT_DIR, "data.json")
OUTPUT_JS = os.path.join(ROOT_DIR, "data.js")

translator = GoogleTranslator(source='ja', target='vi')

def is_kanji(ch):
    return '\u4e00' <= ch <= '\u9fff' or ch in '々〆'

def is_kana(ch):
    return '\u3040' <= ch <= '\u30ff'

def is_hiragana(ch):
    return '\u3040' <= ch <= '\u309f'

def is_katakana(ch):
    return '\u30a0' <= ch <= '\u30ff'

def is_vietnamese(text):
    return bool(re.search(
        r'[a-zA-Zàáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ'
        r'ÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ]', text))

def generate_furigana_html(word, reading):
    """
    Generate clean <ruby>Word<rt>Reading</rt></ruby> tags by aligning
    Kanji characters with the Kana reading.
    """
    if not word or not reading or word == reading or not any(is_kanji(c) for c in word):
        return word or ""

    tokens = re.findall(r'[\u4e00-\u9fff々〆]+|[^\u4e00-\u9fff々〆]+', word)
    if len(tokens) == 1 and is_kanji(tokens[0][0]):
        return f'<ruby>{word}<rt>{reading}</rt></ruby>'

    html_parts = []
    r_pos = 0
    success = True
    for i, tok in enumerate(tokens):
        if not is_kanji(tok[0]):
            if reading[r_pos:r_pos+len(tok)] == tok:
                html_parts.append(tok)
                r_pos += len(tok)
            else:
                success = False
                break
        else:
            if i + 1 < len(tokens):
                next_kana = tokens[i+1]
                idx = reading.find(next_kana, r_pos)
                if idx != -1:
                    k_reading = reading[r_pos:idx]
                    html_parts.append(f'<ruby>{tok}<rt>{k_reading}</rt></ruby>')
                    r_pos = idx
                else:
                    success = False
                    break
            else:
                k_reading = reading[r_pos:]
                html_parts.append(f'<ruby>{tok}<rt>{k_reading}</rt></ruby>')
                r_pos = len(reading)

    if success and r_pos == len(reading):
        return ''.join(html_parts)

    # Fallback prefix/suffix alignment
    p_len = 0
    while p_len < len(word) and p_len < len(reading) and word[p_len] == reading[p_len]:
        p_len += 1
    prefix = word[:p_len]
    w_rem = word[p_len:]
    r_rem = reading[p_len:]

    s_len = 0
    while s_len < len(w_rem) and s_len < len(r_rem) and w_rem[-(s_len+1)] == r_rem[-(s_len+1)]:
        s_len += 1
    
    if s_len > 0:
        suffix = w_rem[-s_len:]
        w_core = w_rem[:-s_len]
        r_core = r_rem[:-s_len]
    else:
        suffix = ''
        w_core = w_rem
        r_core = r_rem

    if w_core and r_core:
        return f'{prefix}<ruby>{w_core}<rt>{r_core}</rt></ruby>{suffix}'
    return f'<ruby>{word}<rt>{reading}</rt></ruby>'

def chunk_items(items, n_chunks):
    total = len(items)
    if total == 0:
        return {f"Ngày {i+1}": [] for i in range(n_chunks)}
    base = total // n_chunks
    remainder = total % n_chunks
    chunks = {}
    start = 0
    for i in range(n_chunks):
        size = base + (1 if i < remainder else 0)
        chunks[f"Ngày {i+1}"] = items[start:start+size]
        start += size
    return chunks


# ==============================================================================
# 1. EXTRACT DUNGMORI KANJI (Pages 4-28)
# ==============================================================================
def extract_dungmori_kanji(doc):
    print("Extracting Dũng Mori Kanji (Pages 4-28)...")
    all_kanji = []

    for pno in range(4, 29):
        raw_lines = [l.strip() for l in doc[pno - 1].get_text().split("\n") if l.strip()]
        clean_lines = [l for l in raw_lines if l not in
                       [str(pno-2), str(pno-1), str(pno), '漢字', 'まとめ', 'PART', 'PART ⓵', '⓵']]

        entries = []
        i = 0
        while i < len(clean_lines):
            line = clean_lines[i]
            m_same = re.match(
                r'^[□\s]*([\u4e00-\u9fff])\s+([A-ZÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ\s,/]+)$',
                line)
            if m_same:
                entries.append((m_same.group(1), m_same.group(2).strip(), i + 1))
                i += 1
                continue
            m_k = re.match(r'^[□\s]*([\u4e00-\u9fff])$', line)
            if m_k and i + 1 < len(clean_lines):
                next_l = clean_lines[i+1]
                if re.match(r'^[A-ZÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ\s,/]+$', next_l) and len(next_l) <= 20:
                    entries.append((m_k.group(1), next_l, i + 2))
                    i += 2
                    continue
            i += 1

        for idx, (kanji_char, hanviet, start_line) in enumerate(entries):
            end_line = entries[idx + 1][2] - 2 if idx + 1 < len(entries) else len(clean_lines)
            sub_lines = clean_lines[start_line:end_line]

            examples = []
            curr_jp = []

            for line in sub_lines:
                if is_vietnamese(line):
                    m_mixed = re.match(r'^([\u3040-\u30ff\u4e00-\u9fff\s]+?)\s{2,}(.+)$', line)
                    if m_mixed:
                        lead_jp = m_mixed.group(1).strip()
                        vn = m_mixed.group(2).strip()
                        if lead_jp:
                            curr_jp.append(lead_jp)
                    else:
                        vn = line.strip()

                    jp_word = ""
                    reading_parts = []
                    j = 0
                    while j < len(curr_jp):
                        c = curr_jp[j]
                        if any(is_kanji(ch) for ch in c):
                            jp_word += c
                            if j + 1 < len(curr_jp) and all(is_kana(ch) for ch in curr_jp[j+1]):
                                first_k = next((pos for pos, ch in enumerate(c) if is_kanji(ch)), 0)
                                leading_kana = c[:first_k]
                                reading_parts.append(leading_kana + curr_jp[j+1])
                                j += 2
                            else:
                                j += 1
                        else:
                            jp_word += c
                            reading_parts.append(c)
                            j += 1

                    reading_str = "".join(reading_parts).strip()
                    word_str = jp_word.strip()
                    vn_str = vn.strip()

                    if word_str or vn_str:
                        furi_html = generate_furigana_html(word_str, reading_str)
                        examples.append({
                            "word": word_str,
                            "reading": reading_str,
                            "meaning": vn_str,
                            "furigana_html": furi_html
                        })
                    curr_jp = []
                else:
                    curr_jp.append(line)

            on_readings = []
            kun_readings = []
            for ex in examples:
                r = ex['reading'].strip()
                if not r:
                    continue
                if is_katakana(r[0]):
                    if r not in on_readings:
                        on_readings.append(r)
                elif is_hiragana(r[0]) or is_kana(r[0]):
                    if r not in kun_readings:
                        kun_readings.append(r)

            first_vn = examples[0]['meaning'] if examples else ""
            first_vn_clean = re.sub(r'^[0-9\.\-\s]+', '', first_vn).split(',')[0].strip() if first_vn else ""

            all_kanji.append({
                "character": kanji_char,
                "front": kanji_char,
                "hanviet": hanviet,
                "meaning": first_vn_clean or hanviet,
                "on": on_readings[:3],
                "kun": kun_readings[:3],
                "examples": examples[:6]
            })

    print(f"  Total Dũng Mori Kanji: {len(all_kanji)}")
    return all_kanji


# ==============================================================================
# 2. EXTRACT DUNGMORI VOCAB (Pages 30-44)
# ==============================================================================
def extract_dungmori_vocab(doc):
    print("Extracting Dũng Mori Vocab (Pages 30-44)...")
    all_vocab = []

    for pno in range(30, 45):
        raw_lines = [l.strip() for l in doc[pno - 1].get_text().split("\n") if l.strip()]
        clean_lines = [l for l in raw_lines if l not in
                       [str(pno-2), str(pno-1), str(pno), '語彙', 'ごい', 'まとめ', 'PART', 'PART ⓶', '⓶']
                       and not l.startswith('＊')]

        entries = []
        i = 0
        while i < len(clean_lines):
            line = clean_lines[i]
            m = re.match(r'^[□\s]+(.+)$', line)
            if m:
                entries.append((m.group(1).strip(), i))
            i += 1

        for idx, (first_tok, start_i) in enumerate(entries):
            end_i = entries[idx + 1][1] if idx + 1 < len(entries) else len(clean_lines)
            chunk = clean_lines[start_i:end_i]
            chunk[0] = first_tok

            vn_idx = next((j for j, l in enumerate(chunk) if is_vietnamese(l)), None)
            if vn_idx is None:
                continue

            jp_tokens = chunk[:vn_idx]
            vn_tokens = chunk[vn_idx:]

            word_parts = []
            reading_parts = []
            j = 0
            while j < len(jp_tokens):
                tok = jp_tokens[j]
                if any(is_kanji(c) for c in tok):
                    word_parts.append(tok)
                    if j + 1 < len(jp_tokens) and all(is_kana(c) for c in jp_tokens[j+1]):
                        reading_parts.append(jp_tokens[j+1])
                        j += 2
                    else:
                        reading_parts.append(tok)
                        j += 1
                else:
                    word_parts.append(tok)
                    reading_parts.append(tok)
                    j += 1

            full_word = "".join(word_parts).strip()
            full_reading = "".join(reading_parts).strip()
            full_vn = " ".join(vn_tokens).strip()
            full_vn = re.sub(r'^[-\s]+', '', full_vn)

            if full_word:
                furi_html = generate_furigana_html(full_word, full_reading)
                all_vocab.append({
                    "word": full_word,
                    "front": full_word,
                    "reading": full_reading or full_word,
                    "meaning": full_vn,
                    "furigana_html": furi_html
                })

    print(f"  Total Dũng Mori Vocab: {len(all_vocab)}")
    return all_vocab


# ==============================================================================
# 3. EXTRACT DUNGMORI GRAMMAR (Pages 46-58) via Table Grid Lines
# ==============================================================================
def build_sentence_ruby(jp_spans):
    base_spans = [s for s in jp_spans if s['size'] >= 7.5]
    furi_spans = [s for s in jp_spans if s['size'] <= 5.5]
    
    base_spans.sort(key=lambda s: (round(s['y0'] / 8) * 8, s['x0']))
    furi_spans.sort(key=lambda s: (round(s['y0'] / 8) * 8, s['x0']))
    
    html_out = []
    plain_out = []
    
    for bs in base_spans:
        t = bs['text']
        matched_furi = [f for f in furi_spans if f['x0'] >= bs['x0'] - 2 and f['x1'] <= bs['x1'] + 3 and -10 <= bs['y0'] - f['y0'] <= 10]
        
        if not matched_furi:
            html_out.append(t)
            plain_out.append(t)
        else:
            f = matched_furi[0]
            f_txt = f['text']
            if len(t) == 1:
                html_out.append('<ruby>' + t + '<rt>' + f_txt + '</rt></ruby>')
                plain_out.append(t)
            else:
                if f['x0'] > bs['x0'] + 5:
                    prefix = t[:-1]
                    kanji = t[-1]
                    html_out.append(prefix + '<ruby>' + kanji + '<rt>' + f_txt + '</rt></ruby>')
                    plain_out.append(t)
                else:
                    html_out.append('<ruby>' + t + '<rt>' + f_txt + '</rt></ruby>')
                    plain_out.append(t)

    return ''.join(plain_out).strip(), ''.join(html_out).strip()

def extract_dungmori_grammar(doc):
    print("Extracting Dũng Mori Grammar (Pages 46-58)...")
    all_grammar = []

    for pno in range(46, 59):
        page = doc[pno-1]
        drawings = page.get_drawings()
        h_lines = []
        for d in drawings:
            for item in d['items']:
                if item[0] == 'l':
                    p1, p2 = item[1], item[2]
                    if abs(p1.y - p2.y) < 1.0 and abs(p1.x - p2.x) > 100 and 100 < p1.y < 690:
                        h_lines.append(round(p1.y, 1))
                elif item[0] == 're':
                    r = item[1]
                    if r.height < 2.0 and r.width > 100 and 100 < r.y0 < 690:
                        h_lines.append(round(r.y0, 1))
        h_lines = sorted(list(set(h_lines)))

        d = page.get_text('dict')
        spans = []
        for b in d['blocks']:
            if 'lines' in b:
                for l in b['lines']:
                    for s in l['spans']:
                        t = s['text'].strip()
                        if t and t not in ['文法', 'ぶん', 'ぽう', 'まとめ', str(pno), str(pno-2), str(pno-1)]:
                            spans.append({
                                'text': t, 'size': round(s['size'], 1), 'font': s['font'],
                                'x0': round(s['bbox'][0], 1), 'y0': round(s['bbox'][1], 1),
                                'x1': round(s['bbox'][2], 1), 'y1': round(s['bbox'][3], 1)
                            })

        page_items = []
        for i in range(len(h_lines)-1):
            y_top, y_bot = h_lines[i], h_lines[i+1]
            row_spans = [s for s in spans if y_top - 2 <= s['y0'] < y_bot - 1]

            # Col 1: Grammar pattern formula
            patt_spans = [s['text'] for s in row_spans
                          if s['x0'] < 145 and s['size'] >= 8.5
                          and not is_vietnamese(s['text'])
                          and not s['text'].startswith(('(', '（'))
                          and not s['font'].startswith('Myriad')]

            # Col 2: Meaning
            mean_spans = [s['text'] for s in row_spans
                          if ((140 <= s['x0'] < 225) or
                              (s['x0'] < 145 and (is_vietnamese(s['text']) or s['text'].startswith(('(', '（')) or s['font'].startswith('Myriad'))))
                          and s['size'] >= 8.5]

            # Col 3: Example sentences
            jp_spans = [s for s in row_spans if s['x0'] >= 215 and not s['font'].startswith('Myriad')]
            vn_spans = [s['text'] for s in row_spans if s['x0'] >= 215 and (s['font'].startswith('Myriad') or is_vietnamese(s['text'])) and s['size'] <= 8.5]

            patt = re.sub(r'\s+', ' ', ' '.join(patt_spans).strip())
            meaning = re.sub(r'\s+', ' ', ' '.join(mean_spans).strip())
            
            jp_plain, jp_ruby = build_sentence_ruby(jp_spans)
            vn_ex = ' '.join(vn_spans).strip()

            # Automatic translation fallback if Vietnamese translation is missing
            if jp_plain and not vn_ex:
                try:
                    vn_ex = translator.translate(jp_plain)
                except Exception as e:
                    vn_ex = ""

            ex_full = f"{jp_plain}\n→ {vn_ex}" if jp_plain and vn_ex else (jp_plain or vn_ex)

            examples_list = []
            if jp_plain or vn_ex:
                examples_list.append({
                    "japanese": jp_plain,
                    "furigana_html": jp_ruby or jp_plain,
                    "vietnamese": vn_ex
                })

            if patt or meaning:
                page_items.append({
                    "front": patt if patt else meaning,
                    "structure": patt if patt else meaning,
                    "reading": "",
                    "meaning": meaning if patt else "",
                    "example": ex_full,
                    "examples": examples_list
                })

        print(f"  Page {pno:2d}: extracted {len(page_items)} grammar points")
        all_grammar.extend(page_items)

    print(f"  Total Dũng Mori Grammar: {len(all_grammar)}")
    return all_grammar


# ==============================================================================
# 4. EXTRACT CHUKYU VOCAB
# ==============================================================================
def extract_chukyu_vocab(pdf_path):
    print(f"Extracting Chukyu Vocab from {pdf_path}...")
    all_vocab = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_idx, page in enumerate(pdf.pages):
            words = page.extract_words()
            clean_words = []
            for w in words:
                text = w['text'].strip()
                if not text or re.match(r'^[_＿\-–—]+$', text):
                    continue
                if ('「中級へ行こう' in text or '日本語（漢字込み）' in text
                        or 'ひらがな' in text or 'ベトナム語' in text):
                    continue
                clean_words.append(w)

            clean_words.sort(key=lambda w: (w['top'], w['x0']))

            rows = []
            curr_row = []
            curr_y = None
            for w in clean_words:
                if curr_y is None or abs(w['top'] - curr_y) < 6:
                    curr_row.append(w)
                    if curr_y is None:
                        curr_y = w['top']
                else:
                    rows.append(curr_row)
                    curr_row = [w]
                    curr_y = w['top']
            if curr_row:
                rows.append(curr_row)

            for row in rows:
                row_text = " ".join(w['text'] for w in row)
                if re.search(r'第\s*[0-9０-９]+\s*課', row_text):
                    continue

                front_parts = [w['text'] for w in row if w['x0'] < 160]
                reading_parts = [w['text'] for w in row if 160 <= w['x0'] < 300]
                meaning_parts = [w['text'] for w in row if w['x0'] >= 300]

                front = "".join(front_parts).strip()
                reading = "".join(reading_parts).strip()
                meaning = " ".join(meaning_parts).strip()

                reading = re.sub(r'[_＿]+', '', reading).strip()
                front = re.sub(r'[_＿]+', '', front).strip()
                meaning = re.sub(r'[_＿]+', '', meaning).strip()

                if front and meaning:
                    if not reading:
                        reading = front
                    furi_html = generate_furigana_html(front, reading)
                    all_vocab.append({
                        "word": front,
                        "front": front,
                        "reading": reading,
                        "meaning": meaning,
                        "furigana_html": furi_html
                    })
                elif not front and meaning and all_vocab:
                    all_vocab[-1]['meaning'] += " " + meaning

    print(f"  Total Chukyu Vocab: {len(all_vocab)}")
    return all_vocab


# ==============================================================================
# MAIN
# ==============================================================================
def main():
    print("=" * 60)
    print("Advanced Japanese Flashcard Extractor (Strict Isolated Schema)")
    print("=" * 60)

    dm_doc = pymupdf.open(DUNGMORI_PDF)

    # 1. Dũng Mori
    dm_kanji = extract_dungmori_kanji(dm_doc)
    dm_vocab = extract_dungmori_vocab(dm_doc)
    dm_grammar = extract_dungmori_grammar(dm_doc)

    # 2. Chukyu
    ck_vocab = extract_chukyu_vocab(CHUKYU_PDF)

    print("\n--- Summary of Extracted Items ---")
    print(f"Dũng Mori Kanji  : {len(dm_kanji)} items -> 30 chunks")
    print(f"Dũng Mori Vocab  : {len(dm_vocab)} items -> 30 chunks")
    print(f"Dũng Mori Grammar: {len(dm_grammar)} items -> 15 chunks")
    print(f"Chukyu Vocab     : {len(ck_vocab)} items -> 30 chunks")

    # Chunking
    dm_kanji_chunks = chunk_items(dm_kanji, 30)
    dm_vocab_chunks = chunk_items(dm_vocab, 30)
    dm_grammar_chunks = chunk_items(dm_grammar, 15)
    ck_vocab_chunks = chunk_items(ck_vocab, 30)

    # Strict Schema requested by user in STEP 2:
    output = {
        "dungmori": {
            "kanji": dm_kanji_chunks,
            "vocab": dm_vocab_chunks,
            "grammar": dm_grammar_chunks
        },
        "chukyu": {
            "vocab": ck_vocab_chunks
        }
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    with open(OUTPUT_JS, "w", encoding="utf-8") as f:
        f.write("window.FLASHCARD_DATA = ")
        json.dump(output, f, ensure_ascii=False)
        f.write(";\n")

    print(f"\n✓ Saved {OUTPUT_JSON} ({len(json.dumps(output, ensure_ascii=False)) // 1024} KB)")
    print(f"✓ Saved {OUTPUT_JS}")

    # Inspect sample items
    print("\n[Sample Kanji item]")
    print(json.dumps(output['dungmori']['kanji']['Ngày 1'][0], ensure_ascii=False, indent=2))

    print("\n[Sample Grammar item with Furigana HTML]")
    print(json.dumps(output['dungmori']['grammar']['Ngày 1'][0], ensure_ascii=False, indent=2))

    print("\n[Sample Chukyu Vocab item]")
    print(json.dumps(output['chukyu']['vocab']['Ngày 1'][0], ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
