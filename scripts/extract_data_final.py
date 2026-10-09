"""
Final High-Precision Data Extractor for Japanese Flashcards
- Schema strictly isolates dungmori (kanji, vocab, grammar) and chukyu (vocab, grammar)
- Full furigana extraction with <ruby> tags
- Automatic translation for grammar examples missing Vietnamese
- NEW Chunking Logic:
  - Kanji: strictly 20 items per chunk
  - Vocab: strictly 20 items per chunk
  - Grammar: 10 structures per chunk
- Hardcore JLPT visually similar Kanji/Kana distractors generation
- Outputs data.json and data.js
"""

import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
import json
import re
import random
import pymupdf
import pdfplumber
from deep_translator import GoogleTranslator

# Ensure ROOT_DIR is in sys.path to import distractor_generator
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == 'scripts' else SCRIPT_DIR
DOCS_DIR = os.path.join(ROOT_DIR, 'docs')
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from distractor_generator import generate_japanese_decoys, generate_vietnamese_decoys

# File paths
DUNGMORI_PDF = os.path.join(DOCS_DIR, "DUNGMORI_Tổng hợp N3 (Ebook).pdf") if os.path.exists(os.path.join(DOCS_DIR, "DUNGMORI_Tổng hợp N3 (Ebook).pdf")) else "DUNGMORI_Tổng hợp N3 (Ebook).pdf"
CHUKYU_VOCAB_PDF = os.path.join(DOCS_DIR, "【DUT】中級へ行こう単語リスト.pdf") if os.path.exists(os.path.join(DOCS_DIR, "【DUT】中級へ行こう単語リスト.pdf")) else "【DUT】中級へ行こう単語リスト.pdf"
CHUKYU_GRAMMAR_PDF = os.path.join(DOCS_DIR, "nguphap.pdf") if os.path.exists(os.path.join(DOCS_DIR, "nguphap.pdf")) else "nguphap.pdf"

OUTPUT_JSON = os.path.join(ROOT_DIR, "data.json")
OUTPUT_JS = os.path.join(ROOT_DIR, "data.js")

translator = GoogleTranslator(source='ja', target='vi')


# ==============================================================================
# UTILITY FUNCTIONS
# ==============================================================================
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

def chunk_by_size(items, chunk_size=20):
    """
    Chunk list strictly into sets of chunk_size items per chunk (Ngày 1, Ngày 2, ...)
    """
    chunks = {}
    day = 1
    for i in range(0, len(items), chunk_size):
        chunks[f"Ngày {day}"] = items[i:i + chunk_size]
        day += 1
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

                    if word_str:
                        if not vn_str:
                            try:
                                vn_str = translator.translate(word_str)
                            except Exception:
                                vn_str = ""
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
                except Exception:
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

        all_grammar.extend(page_items)

    print(f"  Total Dũng Mori Grammar: {len(all_grammar)}")
    return all_grammar


# ==============================================================================
# 4. EXTRACT CHUKYU VOCAB (from 【DUT】中級へ行こう単語リスト.pdf)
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
# 5. EXTRACT CHUKYU GRAMMAR (from nguphap.pdf)
# ==============================================================================
# Curated authentic reference examples for 『中級へ行こう』
CHUKYU_GRAMMAR_EXAMPLES = {
    # 第1課
    ("1", "1"): {
        "jp": "日本のファストフードといえば、おにぎりや牛丼だ。",
        "ruby": "<ruby>日本<rt>にほん</rt></ruby>のファストフードといえば、おにぎりや<ruby>牛丼<rt>ぎゅうどん</rt></ruby>だ。",
        "vn": "Nếu nói đến đồ ăn nhanh của Nhật Bản thì phải kể đến cơm nắm và cơm bò."
    },
    ("1", "2"): {
        "jp": "彼はハンバーガーを一度に5個も食べた。",
        "ruby": "<ruby>彼<rt>かれ</rt></ruby>はハンバーガーを<ruby>一度<rt>いちど</rt></ruby>に5<ruby>個<rt>こ</rt></ruby>も<ruby>食<rt>た</rt></ruby>べた。",
        "vn": "Anh ấy đã ăn một lúc những tận 5 cái bánh hamburger."
    },
    ("1", "3"): {
        "jp": "ファストフードの利点は、手軽に食べられること、値段が安いことだ。",
        "ruby": "ファストフードの<ruby>利点<rt>りてん</rt></ruby>は、<ruby>手軽<rt>てがる</rt></ruby>に<ruby>食<rt>た</rt></ruby>べられること、<ruby>値段<rt>ねだん</rt></ruby>が<ruby>安<rt>やす</rt></ruby>いことだ。",
        "vn": "Ưu điểm của thức ăn nhanh là việc có thể ăn thuận tiện và giá cả rẻ."
    },
    ("1", "4"): {
        "jp": "日本でも24時間営業のコンビニが増え始めた。",
        "ruby": "<ruby>日本<rt>にほん</rt></ruby>でも24<ruby>時間<rt>じかん</rt></ruby><ruby>営業<rt>えいぎょう</rt></ruby>のコンビニが<ruby>増<rt>ふ</rt></ruby>え<ruby>始<rt>はじ</rt></ruby>めた。",
        "vn": "Ở Nhật Bản cũng đã bắt đầu gia tăng các cửa hàng tiện lợi mở cửa 24 giờ."
    },

    # 第2課
    ("2", "1"): {
        "jp": "大地震が起きたとき、どうすればいいのでしょうか。",
        "ruby": "<ruby>大地震<rt>おおじしん</rt></ruby>が<ruby>起<rt>お</rt></ruby>きたとき、どうすればいいのでしょうか。",
        "vn": "Khi xảy ra động đất lớn, liệu chúng ta nên làm như thế nào?"
    },
    ("2", "2"): {
        "jp": "火を消そうとしたが、揺れが激しくて近づけなかった。",
        "ruby": "<ruby>火<rt>ひ</rt></ruby>を<ruby>消<rt>け</rt></ruby>そうとしたが、<ruby>揺<rt>ゆ</rt></ruby>れが<ruby>激<rt>はげ</rt></ruby>しくて<ruby>近<rt>ちか</rt></ruby>づけなかった。",
        "vn": "Tôi đã định dập lửa nhưng rung lắc dữ dội quá nên không thể lại gần."
    },
    ("2", "3"): {
        "jp": "地震のときに最も大切なのは、慌てないことだ。",
        "ruby": "<ruby>地震<rt>じしん</rt></ruby>のときに<ruby>最<rt>もっと</rt></ruby>も<ruby>大切<rt>たいせつ</rt></ruby>なのは、<ruby>慌<rt>あわ</rt></ruby>てないことだ。",
        "vn": "Điều quan trọng nhất khi có động đất chính là không được hoảng loạn."
    },
    ("2", "4"): {
        "jp": "ドアが開く（自動詞）／ ドアを開ける（他動詞）。",
        "ruby": "ドアが<ruby>開<rt>あ</rt></ruby>く（<ruby>自動詞<rt>じどうし</rt></ruby>）／ ドアを<ruby>開<rt>あ</rt></ruby>ける（<ruby>他動詞<rt>たどうし</rt></ruby>）。",
        "vn": "Cửa mở (nội động từ) / Mở cửa (ngoại động từ)."
    },
    ("2", "5"): {
        "jp": "窓が開いている／非常食が準備してある／食料を買っておく。",
        "ruby": "<ruby>窓<rt>まど</rt></ruby>が<ruby>開<rt>あ</rt></ruby>いている／<ruby>非常食<rt>ひじょうしょく</rt></ruby>が<ruby>準備<rt>じゅんび</rt></ruby>してある／<ruby>食料<rt>しょくりょう</rt></ruby>を<ruby>買<rt>か</rt></ruby>っておく。",
        "vn": "Cửa sổ đang mở / Đồ ăn khẩn cấp đã được chuẩn bị sẵn / Mua sẵn lương thực trước."
    },

    # 第3課
    ("3", "1"): {
        "jp": "子どもが一人で遊ぶようなゲームがたくさんある。",
        "ruby": "<ruby>子<rt>こ</rt></ruby>どもが<ruby>一人<rt>ひとり</rt></ruby>で<ruby>遊<rt>あそ</rt></ruby>ぶようなゲームがたくさんある。",
        "vn": "Có rất nhiều trò chơi mà trẻ con chơi một mình như vậy."
    },
    ("3", "2"): {
        "jp": "弟は勉強しないで、ゲームばかりしている。",
        "ruby": "<ruby>弟<rt>おとうと</rt></ruby>は<ruby>勉強<rt>べんきょう</rt></ruby>しないで、ゲームばかりしている。",
        "vn": "Em trai không chịu học bài mà chỉ toàn chơi game."
    },
    ("3", "3"): {
        "jp": "甘いものばかり食べる／テレビばかり見ている／日本に来たばかりだ。",
        "ruby": "<ruby>甘<rt>あま</rt></ruby>いものばかり<ruby>食<rt>た</rt></ruby>べる／テレビばかり<ruby>見<rt>み</rt></ruby>ている／<ruby>日本<rt>にほん</rt></ruby>に<ruby>来<rt>き</rt></ruby>たばかりだ。",
        "vn": "Toàn ăn đồ ngọt / Suốt ngày toàn xem TV / Vừa mới đến Nhật Bản."
    },
    ("3", "4"): {
        "jp": "最近の子どもは高価なスマホを欲しがる。",
        "ruby": "<ruby>最近<rt>さいきん</rt></ruby>の<ruby>子<rt>こ</rt></ruby>どもは<ruby>高価<rt>こうか</rt></ruby>なスマホを<ruby>欲<rt>ほ</rt></ruby>しがる。",
        "vn": "Trẻ con dạo gần đây thường muốn có điện thoại thông minh đắt tiền."
    },
    ("3", "5"): {
        "jp": "妹は新しい靴を買いたがっている。",
        "ruby": "<ruby>妹<rt>いもうと</rt></ruby>は<ruby>新<rt>あたら</rt></ruby>しい<ruby>靴<rt>くつ</rt></ruby>を<ruby>買<rt>か</rt></ruby>いたがっている。",
        "vn": "Em gái tôi đang rất muốn mua một đôi giày mới."
    },
    ("3", "6"): {
        "jp": "子どもが外で遊ばなくなったのは、塾や習い事で忙しいからだ。",
        "ruby": "<ruby>子<rt>こ</rt></ruby>どもが<ruby>外<rt>そと</rt></ruby>で<ruby>遊<rt>あそ</rt></ruby>ばなくなったのは、<ruby>塾<rt>じゅく</rt></ruby>や<ruby>習<rt>なら</rt></ruby>い<ruby>事<rt>ごと</rt></ruby>で<ruby>忙<rt>いそが</rt></ruby>しいからだ。",
        "vn": "Việc trẻ con không còn chơi ngoài trời nữa là vì bận học thêm và học năng khiếu."
    },
    ("3", "7"): {
        "jp": "彼はお相撲さんのように体が大きい。",
        "ruby": "<ruby>彼<rt>かれ</rt></ruby>はお<ruby>相撲<rt>すもう</rt></ruby>さんのように<ruby>体<rt>からだ</rt></ruby>が<ruby>大<rt>おお</rt></ruby>きい。",
        "vn": "Anh ấy có thân hình to lớn như một võ sĩ Sumo."
    },

    # 第4課
    ("4", "1"): {
        "jp": "メールやSNSのような便利な連絡方法が普及している。",
        "ruby": "メールやSNSのような<ruby>便利<rt>べんり</rt></ruby>な<ruby>連絡<rt>れんらく</rt></ruby><ruby>方法<rt>ほうほう</rt></ruby>が<ruby>普及<rt>ふきゅう</rt></ruby>している。",
        "vn": "Những phương tiện liên lạc thuận tiện như email và mạng xã hội đang phổ biến."
    },
    ("4", "2"): {
        "jp": "手紙はインターネットほど速く届かない。",
        "ruby": "<ruby>手紙<rt>てがみ</rt></ruby>はインターネットほど<ruby>速<rt>はや</rt></ruby>く<ruby>届<rt>とど</rt></ruby>かない。",
        "vn": "Thư tay không gửi đến nhanh bằng Internet."
    },
    ("4", "3"): {
        "jp": "メールより電話のほうが早い／スマホはパソコンほど重くない。",
        "ruby": "メールより<ruby>電話<rt>деんわ</rt></ruby>のほうが<ruby>早<rt>はや</rt></ruby>い／スマホはパソコンほど<ruby>重<rt>おも</rt></ruby>くない。",
        "vn": "Gọi điện thoại nhanh hơn gửi email / Smartphone không nặng bằng máy tính."
    },
    ("4", "4"): {
        "jp": "調査のグラフで見ると、インターネット利用者が年々増えていることがわかる。",
        "ruby": "<ruby>調査<rt>ちょうさ</rt></ruby>のグラフで<ruby>見<rt>み</rt></ruby>ると、インターネット<ruby>利用<rt>りよう</rt></ruby><ruby>者<rt>しゃ</rt></ruby>が<ruby>年々<rt>ねんねん</rt></ruby><ruby>増<rt>ふ</rt></ruby>えていることがわかる。",
        "vn": "Nhìn vào biểu đồ điều tra, có thể thấy số người sử dụng Internet tăng lên qua từng năm."
    },
    ("4", "5"): {
        "jp": "これからネットの利用率はますます高くなっていくだろう。",
        "ruby": "これからネットの<ruby>利用<rt>りよう</rt></ruby><ruby>率<rt>りつ</rt></ruby>はますます<ruby>高<rt>たか</rt></ruby>くなっていくだろう。",
        "vn": "Từ nay về sau có lẽ tỷ lệ sử dụng mạng sẽ ngày càng tăng cao hơn nữa."
    },

    # 第5課
    ("5", "1"): {
        "jp": "睡眠の長さだけでなく、睡眠の質の高さも重要だ。",
        "ruby": "<ruby>睡眠<rt>すいみん</rt></ruby>の<ruby>長<rt>なが</rt></ruby>さだけでなく、<ruby>睡眠<rt>すいみん</rt></ruby>の<ruby>質<rt>しつ</rt></ruby>の<ruby>高<rt>たか</rt></ruby>さも<ruby>重要<rt>じゅうよう</rt></ruby>だ。",
        "vn": "Không chỉ độ dài của giấc ngủ, mà mức độ chất lượng cao của giấc ngủ cũng rất quan trọng."
    },
    ("5", "2"): {
        "jp": "朝起きて軽く運動し、朝ご飯をしっかり食べる。",
        "ruby": "<ruby>朝<rt>あさ</rt></ruby><ruby>起<rt>お</rt></ruby>きて<ruby>軽<rt>かる</rt></ruby>く<ruby>運動<rt>うんどう</rt></ruby>し、<ruby>朝<rt>あさ</rt></ruby>ご<ruby>飯<rt>はん</rt></ruby>をしっかり<ruby>食<rt>た</rt></ruby>べる。",
        "vn": "Sáng thức dậy tập thể dục nhẹ, rồi ăn sáng đầy đủ."
    },
    ("5", "3"): {
        "jp": "ニュースによると、日本人の平均睡眠時間は短くなっているということだ。",
        "ruby": "ニュースによると、<ruby>日本人<rt>にほんじん</rt></ruby>の<ruby>平均<rt>へいきん</rt></ruby><ruby>睡眠<rt>すいみん</rt></ruby><ruby>時間<rt>じかん</rt></ruby>は<ruby>短<rt>みじか</rt></ruby>くなっているということだ。",
        "vn": "Theo tin tức, nghe nói thời gian ngủ trung bình của người Nhật đang ngày càng ngắn đi."
    },
    ("5", "4"): {
        "jp": "疲れたときは誰でも早く寝たいと思うものだ。",
        "ruby": "<ruby>疲<rt>つか</rt></ruby>れたときは<ruby>誰<rt>だれ</rt></ruby>でも<ruby>早<rt>はや</rt></ruby>く<ruby>寝<rt>ね</rt></ruby>たいと<ruby>思<rt>おも</rt></ruby>うものだ。",
        "vn": "Khi mệt mỏi thì ai cũng đều muốn đi ngủ sớm là lẽ tự nhiên."
    },
    ("5", "5"): {
        "jp": "食べるものがない（物）／ 日本へ行くことになった（事）。",
        "ruby": "<ruby>食<rt>た</rt></ruby>べるものがない（<ruby>物<rt>もの</rt></ruby>）／ <ruby>日本<rt>にほん</rt></ruby>へ<ruby>行<rt>い</rt></ruby>くことになった（<ruby>事<rt>こと</rt></ruby>）。",
        "vn": "Không có đồ ăn (vật) / Đã được quyết định là sẽ đi Nhật Bản (sự việc)."
    },
    ("5", "6"): {
        "jp": "私が昨日読んだ本はとても面白かった。",
        "ruby": "<ruby>私<rt>わたし</rt></ruby>が<ruby>昨日<rt>きのう</rt></ruby><ruby>読<rt>よ</rt></ruby>んだ<ruby>本<rt>ほん</rt></ruby>はとても<ruby>面白<rt>おもしろ</rt></ruby>かった。",
        "vn": "Cuốn sách mà hôm qua tôi đã đọc rất là thú vị."
    },

    # 第6課
    ("6", "1"): {
        "jp": "大雨が降ったために、電車が止まってしまった。",
        "ruby": "<ruby>大雨<rt>おおあめ</rt></ruby>が<ruby>降<rt>ふ</rt></ruby>ったために、<ruby>電車<rt>でんしゃ</rt></ruby>が<ruby>止<rt>と</rt></ruby>まってしまった。",
        "vn": "Vì mưa lớn nên tàu điện đã bị dừng lại."
    },
    ("6", "2"): {
        "jp": "事故のために遅れた（原因）／ 家を買うために貯金する（目的）。",
        "ruby": "<ruby>事故<rt>じこ</rt></ruby>のために<ruby>遅<rt>おく</rt></ruby>れた（<ruby>原因<rt>げんいん</rt></ruby>）／ <ruby>家<rt>いえ</rt></ruby>を<ruby>買<rt>か</rt></ruby>うために<ruby>貯金<rt>ちょきん</rt></ruby>する（<ruby>目的<rt>もくてき</rt></ruby>）。",
        "vn": "Đến muộn vì tai nạn (nguyên nhân) / Tiết kiệm tiền để mua nhà (mục đích)."
    },
    ("6", "3"): {
        "jp": "スープが温かいうちに、早く召し上がってください。",
        "ruby": "スープが<ruby>温<rt>あたた</rt></ruby>かいうちに、<ruby>早<rt>はや</rt></ruby>く<ruby>召<rt>め</rt></ruby>し<ruby>上<rt>あ</rt></ruby>がってください。",
        "vn": "Trong lúc súp còn đang ấm nóng, xin mời bạn dùng ngay đi ạ."
    },
    ("6", "4"): {
        "jp": "テレビをつけたまま寝てしまった。",
        "ruby": "テレビをつけたまま<ruby>寝<rt>ね</rt></ruby>てしまった。",
        "vn": "Tôi đã ngủ thiếp đi trong khi vẫn để nguyên tivi bật."
    },
    ("6", "5"): {
        "jp": "靴を脱いで部屋に入る／靴を履いたまま部屋に入る。",
        "ruby": "<ruby>靴<rt>くつ</rt></ruby>を<ruby>脱<rt>ぬ</rt></ruby>いで<ruby>部屋<rt>へや</rt></ruby>に<ruby>入<rt>はい</rt></ruby>る／<ruby>靴<rt>くつ</rt></ruby>を<ruby>履<rt>は</rt></ruby>いたまま<ruby>部屋<rt>へや</rt></ruby>に<ruby>入<rt>はい</rt></ruby>る。",
        "vn": "Cởi giày rồi vào phòng / Để nguyên giày mà đi vào phòng."
    },
    ("6", "6"): {
        "jp": "インスタントラーメンは安藤百福によって発明された。",
        "ruby": "インスタントラーメンは<ruby>安藤百福<rt>あんどうももふく</rt></ruby>によって<ruby>発明<rt>はつめい</rt></ruby>された。",
        "vn": "Mì ăn liền đã được phát minh bởi ông Momofuku Ando."
    },

    # 第7課
    ("7", "1"): {
        "jp": "子どものころ、よくこの公園で友達と遊んだものだ。",
        "ruby": "<ruby>子<rt>こ</rt></ruby>どものころ、よくこの<ruby>公園<rt>こうえん</rt></ruby>で<ruby>友達<rt>ともだち</rt></ruby>と<ruby>遊<rt>あそ</rt></ruby>んだものだ。",
        "vn": "Hồi còn nhỏ, tôi thường hay chơi đùa cùng bạn bè ở công viên này."
    },
    ("7", "2"): {
        "jp": "使わなくなった服を雑巾として再利用する。",
        "ruby": "<ruby>使<rt>つか</rt></ruby>わなくなった<ruby>服<rt>ふく</rt></ruby>を<ruby>雑巾<rt>ぞうきん</rt></ruby>として<ruby>再利用<rt>さいりよう</rt></ruby>する。",
        "vn": "Tái sử dụng quần áo không còn mặc nữa với tư cách là giẻ lau."
    },
    ("7", "3"): {
        "jp": "留学生として学ぶ／環境について調べる／人によって考えが違う。",
        "ruby": "<ruby>留学生<rt>りゅうがくせい</rt></ruby>として<ruby>学<rt>まな</rt></ruby>ぶ／<ruby>環境<rt>かんきょう</rt></ruby>について<ruby>調<rt>しら</rt></ruby>べる／<ruby>人<rt>ひと</rt></ruby>によって<ruby>考<rt>かんが</rt></ruby>えが<ruby>違<rt>ちが</rt></ruby>う。",
        "vn": "Học tập với tư cách là du học sinh / Tìm hiểu về môi trường / Tùy từng người mà suy nghĩ khác nhau."
    },
    ("7", "4"): {
        "jp": "フリーマーケットで買ったといっても、新品同様にきれいだ。",
        "ruby": "フリーマーケットで<ruby>買<rt>か</rt></ruby>ったといっても、<ruby>新品<rt>しんぴん</rt></ruby><ruby>同様<rt>どうよう</rt></ruby>にきれいだ。",
        "vn": "Mặc dù nói là mua ở chợ đồ cũ nhưng nó vẫn đẹp y như đồ mới tinh."
    },
    ("7", "5"): {
        "jp": "新しい物を買うより、修理して使うほうが環境にいい。",
        "ruby": "<ruby>新<rt>あたら</rt></ruby>しい<ruby>物<rt>もの</rt></ruby>を<ruby>買<rt>か</rt></ruby>うより、<ruby>修理<rt>しゅうり</rt></ruby>して<ruby>使<rt>つか</rt></ruby>うほうが<ruby>環境<rt>かんきょう</rt></ruby>にいい。",
        "vn": "So với việc mua đồ mới thì việc sửa chữa rồi dùng tốt cho môi trường hơn."
    },
    ("7", "6"): {
        "jp": "安い家具を探しているなら、リサイクルショップに行ってみたらどうですか。",
        "ruby": "<ruby>安<rt>やす</rt></ruby>い<ruby>家具<rt>かぐ</rt></ruby>を<ruby>探<rt>さが</rt></ruby>しているなら、リサイクルショップに<ruby>行<rt>い</rt></ruby>ってみたらどうですか。",
        "vn": "Nếu bạn đang tìm đồ gỗ giá rẻ thì thử đến cửa hàng đồ cũ xem sao?"
    },
    ("7", "7"): {
        "jp": "春になると花が咲く／安ければ買う／雨が降ったら行かない／東京ならここがおすすめ。",
        "ruby": "<ruby>春<rt>はる</rt></ruby>になると<ruby>花<rt>はな</rt></ruby>が<ruby>咲<rt>さ</rt></ruby>く／<ruby>安<rt>やす</rt></ruby>ければ<ruby>買<rt>か</rt></ruby>う／<ruby>雨<rt>あめ</rt></ruby>が<ruby>降<rt>ふ</rt></ruby>ったら<ruby>行<rt>い</rt></ruby>かない／<ruby>東京<rt>とうきょう</rt></ruby>ならここがお<ruby>勧<rt>すす</rt></ruby>め。",
        "vn": "Hễ mùa xuân đến thì hoa nở / Nếu rẻ thì mua / Nếu trời mưa thì không đi / Nếu là Tokyo thì khuyên bạn chỗ này."
    },
    ("7", "8"): {
        "jp": "不要になった物をごみとして捨てないで欲しい。",
        "ruby": "<ruby>不要<rt>ふよう</rt></ruby>になった<ruby>物<rt>もの</rt></ruby>をごみとして<ruby>捨<rt>す</rt></ruby>てないで<ruby>欲<rt>ほ</rt></ruby>しい。",
        "vn": "Tôi muốn mọi người đừng vứt bỏ những món đồ không cần dùng nữa như rác thải."
    },

    # 第8課
    ("8", "1"): {
        "jp": "相手が話しているあいだは、静かに聞くべきだ。",
        "ruby": "<ruby>相手<rt>あいて</rt></ruby>が<ruby>話<rt>はな</rt></ruby>しているあいだは、<ruby>静<rt>しず</rt></ruby>かに<ruby>聞<rt>き</rt></ruby>くべきだ。",
        "vn": "Trong suốt lúc đối phương đang nói thì nên chú ý lắng nghe."
    },
    ("8", "2"): {
        "jp": "若いうちにたくさん挑戦する／夏休みのあいだに旅行する。",
        "ruby": "<ruby>若<rt>わか</rt></ruby>いうちにたくさん<ruby>挑戦<rt>ちょうせん</rt></ruby>する／<ruby>夏休み<rt>なつやすみ</rt></ruby>のあいだに<ruby>旅行<rt>りょこう</rt></ruby>する。",
        "vn": "Tranh thủ lúc còn trẻ thì thử thách thật nhiều / Đi du lịch trong kỳ nghỉ hè."
    },
    ("8", "3"): {
        "jp": "面白い話を聞くと、自分も話したくなってくる。",
        "ruby": "<ruby>面白<rt>おもしろ</rt></ruby>い<ruby>話<rt>はなし</rt></ruby>を<ruby>聞<rt>き</rt></ruby>くと、<ruby>自分<rt>じぶん</rt></ruby>も<ruby>話<rt>はな</rt></ruby>したくなってくる。",
        "vn": "Hễ nghe câu chuyện thú vị thì bản thân cũng tự dưng muốn kể theo."
    },
    ("8", "4"): {
        "jp": "あいづちを打っているからといって、すべてに賛成しているわけではない。",
        "ruby": "あいづちを<ruby>打<rt>う</rt></ruby>っているからといって、すべてに<ruby>賛成<rt>さんせい</rt></ruby>しているわけではない。",
        "vn": "Dù đang gật gù phụ họa đi chăng nữa không hẳn là đồng ý với tất cả mọi điều."
    },
    ("8", "5"): {
        "jp": "忙しいときは、友達からのメールにすぐ返信できないことがある。",
        "ruby": "<ruby>忙<rt>いそが</rt></ruby>しいときは、<ruby>友達<rt>ともだち</rt></ruby>からのメールにすぐ<ruby>返信<rt>へんしん</rt></ruby>できないことがある。",
        "vn": "Những lúc bận rộn thì thỉnh thoảng có khi không thể trả lời ngay email của bạn bè."
    },
    ("8", "6"): {
        "jp": "あいづちの打ち方は、国や文化によって大きく異なる。",
        "ruby": "あいづちの<ruby>打<rt>う</rt></ruby>ち<ruby>方<rt>かた</rt></ruby>は、<ruby>国<rt>くに</rt></ruby>や<ruby>文化<rt>ぶんか</rt></ruby>によって<ruby>大<rt>おお</rt></ruby>きく<ruby>異<rt>こと</rt></ruby>なる。",
        "vn": "Cách phụ họa gật gù khác nhau đáng kể tùy theo quốc gia và văn hóa."
    },

    # 第9課
    ("9", "1"): {
        "jp": "時代の変化にともなって、女性の社会進出が進んできた。",
        "ruby": "<ruby>時代<rt>じだい</rt></ruby>の<ruby>変化<rt>へんか</rt></ruby>にともなって、<ruby>女性<rt>じょせい</rt></ruby>の<ruby>社会<rt>しゃかい</rt></ruby><ruby>進出<rt>しんしゅつ</rt></ruby>が<ruby>進<rt>すす</rt></ruby>んできた。",
        "vn": "Cùng với sự thay đổi của thời đại, việc phụ nữ tham gia vào xã hội ngày càng phát triển."
    },
    ("9", "2"): {
        "jp": "男女平等の社会を実現することが現在の課題である。",
        "ruby": "<ruby>男女平等<rt>だんじょびょうどう</rt></ruby>の<ruby>社会<rt>しゃかい</rt></ruby>を<ruby>実現<rt>じつげん</rt></ruby>することが<ruby>現在<rt>げんざい</rt></ruby>の<ruby>課題<rt>かだい</rt></ruby>である。",
        "vn": "Việc hiện thực hóa một xã hội bình đẳng nam nữ chính là bài toán của thời điểm hiện tại."
    },
    ("9", "3"): {
        "jp": "共働きが増えた。つまり、家事の分担も必要になった。一方、依然として女性の負担は大きい。",
        "ruby": "<ruby>共働<rt>ともばたら</rt></ruby>きが<ruby>増<rt>ふ</rt></ruby>えた。つまり、<ruby>家事<rt>かじ</rt></ruby>の<ruby>分担<rt>ぶんたん</rt></ruby>も<ruby>必要<rt>ひつよう</rt></ruby>になった。<ruby>一方<rt>いっぽう</rt></ruby>、<ruby>依然<rt>いぜん</rt></ruby>として<ruby>女性<rt>じょせい</rt></ruby>の<ruby>負担<rt>ふたん</rt></ruby>は<ruby>大<rt>おお</rt></ruby>きい。",
        "vn": "Gia đình cả hai vợ chồng cùng đi làm tăng lên. Tóm lại, việc chia sẻ việc nhà cũng trở nên cần thiết. Mặt khác, gánh nặng của phụ nữ nhìn chung vẫn còn lớn."
    },
    ("9", "4"): {
        "jp": "子どものころ、毎日何時間も勉強させられた。",
        "ruby": "<ruby>子<rt>こ</rt></ruby>どものころ、<ruby>毎日<rt>まいにち</rt></ruby><ruby>何時間<rt>なんじかん</rt></ruby>も<ruby>勉強<rt>べんきょう</rt></ruby>させられた。",
        "vn": "Hồi nhỏ, ngày nào tôi cũng bị bắt học bài suốt mấy tiếng đồng hồ."
    },
    ("9", "5"): {
        "jp": "本を読ませる（使役）／ 褒められる（受身）／ 走らされる（使役受身）。",
        "ruby": "<ruby>本<rt>ほん</rt></ruby>を<ruby>読<rt>よ</rt></ruby>ませる（<ruby>使役<rt>しえき</rt></ruby>）／ <ruby>褒<rt>ほ</rt></ruby>められる（<ruby>受身<rt>うけみ</rt></ruby>）／ <ruby>走<rt>はし</rt></ruby>らされる（<ruby>使役受身<rt>しえきうけみ</rt></ruby>）。",
        "vn": "Bắt đọc sách (sai khiến) / Được khen (bị động) / Bị bắt chạy (bị động sai khiến)."
    },
    ("9", "6"): {
        "jp": "男性ももっと育児や家事に積極的に参加して欲しいものだ。",
        "ruby": "<ruby>男性<rt>だんせい</rt></ruby>ももっと<ruby>育児<rt>いくじ</rt></ruby>や<ruby>家事<rt>かじ</rt></ruby>に<ruby>積極的<rt>せっきょくてき</rt></ruby>に<ruby>参加<rt>さんか</rt></ruby>して<ruby>欲<rt>ほ</rt></ruby>しいものだ。",
        "vn": "Tôi thật lòng rất mong phái nam cũng sẽ tham gia tích cực hơn nữa vào việc nhà và nuôi dạy con cái."
    },

    # 第10課
    ("10", "1"): {
        "jp": "アンケート調査によって、若者の言葉遣いの変化が明らかになった。",
        "ruby": "アンケート<ruby>調査<rt>ちょうさ</rt></ruby>によって、<ruby>若者<rt>わかもの</rt></ruby>の<ruby>言葉遣<rt>ことばづか</rt></ruby>いの<ruby>変化<rt>へんか</rt></ruby>が<ruby>明<rt>あき</rt></ruby>らかになった。",
        "vn": "Thông qua cuộc điều tra bằng bảng câu hỏi, sự thay đổi trong cách dùng từ của giới trẻ đã trở nên rõ ràng."
    },
    ("10", "2"): {
        "jp": "遠くから鳥の鳴き声が聞こえてきた。",
        "ruby": "<ruby>遠<rt>とお</rt></ruby>くから<ruby>鳥<rt>とり</rt></ruby>の<ruby>鳴<rt>な</rt></ruby>き<ruby>声<rt>ごえ</rt></ruby>が<ruby>聞<rt>き</rt></ruby>こえてきた。",
        "vn": "Từ phía xa xa đã vọng lại tiếng chim hót."
    },
    ("10", "3"): {
        "jp": "目上の人と話すときは、正しい敬語を使うべきだ。",
        "ruby": "<ruby>目上<rt>めうえ</rt></ruby>の<ruby>人<rt>ひと</rt></ruby>と<ruby>話<rt>はな</rt></ruby>すときは、<ruby>正<rt>ただ</rt></ruby>しい<ruby>敬語<rt>けいご</rt></ruby>を<ruby>使<rt>つか</rt></ruby>うべきだ。",
        "vn": "Khi nói chuyện với người bề trên thì nên sử dụng kính ngữ chuẩn mực."
    },
    ("10", "4"): {
        "jp": "いらっしゃる（尊敬語）／ 参る（謙譲語）／ ございます（丁寧語）。",
        "ruby": "いらっしゃる（<ruby>尊敬語<rt>そんけいご</rt></ruby>）／ <ruby>参<rt>まい</rt></ruby>る（<ruby>謙譲語<rt>けんじょうご</rt></ruby>）／ ございます（<ruby>丁寧語<rt>ていねいご</rt></ruby>）。",
        "vn": "Đến/ở/đi (tôn kính ngữ) / Đến/đi (khiêm nhường ngữ) / Có/là (thể lịch sự)."
    },
    ("10", "5"): {
        "jp": "直接会って話す代わりに、ビデオ通話で打ち合わせをした。",
        "ruby": "<ruby>直接<rt>ちょくせつ</rt></ruby><ruby>会<rt>あ</rt></ruby>って<ruby>話<rt>はな</rt></ruby>す<ruby>代<rt>か</rt></ruby>わりに、ビデオ<ruby>通話<rt>つうわ</rt></ruby>で<ruby>打<rt>う</rt></ruby>ち<ruby>合<rt>あ</rt></ruby>わせをした。",
        "vn": "Thay vì gặp mặt trực tiếp để nói chuyện, chúng tôi đã họp trao đổi bằng cuộc gọi video."
    },
    ("10", "6"): {
        "jp": "辞書を使わずに、日本語の新聞を読んでみた。",
        "ruby": "<ruby>辞書<rt>じしょ</rt></ruby>を<ruby>使<rt>つか</rt></ruby>わずに、<ruby>日本語<rt>にほんご</rt></ruby>の<ruby>新聞<rt>しんぶん</rt></ruby>を<ruby>読<rt>よ</rt></ruby>んでみた。",
        "vn": "Tôi đã thử đọc báo tiếng Nhật mà không hề dùng đến từ điển."
    }
}

def extract_chukyu_grammar(pdf_path):
    print(f"Extracting Chukyu Grammar from {pdf_path}...")
    doc = pymupdf.open(pdf_path)
    grammar_text = ''
    for p in range(2, 10):
        grammar_text += doc[p].get_text() + '\n'

    lines = [l.strip() for l in grammar_text.splitlines() if l.strip()]
    filtered = []
    for l in lines:
        if any(x in l for x in ['Downloaded by', 'Scan to open', 'lOMoARcPSD', '学習項目一覧', '* Các ký hiệu', 'N: Danh từ']):
            continue
        filtered.append(l)

    items = []
    current_lesson_title = ''
    current_lesson_num = '1'
    i = 0
    while i < len(filtered):
        line = filtered[i]
        m_lesson = re.match(r'^第\s*(\d+|[０-９]+)\s*課(.*)', line)
        if m_lesson:
            current_lesson_num = str(int(m_lesson.group(1).translate(str.maketrans('０１２３４５６７８９', '0123456789'))))
            current_lesson_title = line.strip()
            i += 1
            continue
        m_num = re.match(r'^(\d+)\s+(.*)', line)
        if m_num:
            num = m_num.group(1)
            jp_lines = [m_num.group(2).strip()]
            i += 1
            while i < len(filtered) and not re.match(r'^\d+\s+', filtered[i]) and not re.match(r'^第\s*\d+\s*課', filtered[i]):
                nxt = filtered[i]
                if not is_vietnamese(nxt) and (jp_lines[-1].count('（') > jp_lines[-1].count('）') or jp_lines[-1].count('(') > jp_lines[-1].count(')')):
                    jp_lines.append(nxt)
                    i += 1
                else:
                    break
            
            vn_lines = []
            while i < len(filtered) and not re.match(r'^\d+\s+', filtered[i]) and not re.match(r'^第\s*\d+\s*課', filtered[i]):
                vn_lines.append(filtered[i])
                i += 1

            full_jp = ''.join(jp_lines).strip()
            full_vn = ' '.join(vn_lines).strip()

            m_formula = re.match(r'^(.*?)[\(（](.*?)[\)）]$', full_jp)
            if m_formula:
                structure = m_formula.group(1).strip()
            else:
                structure = full_jp

            meaning = full_vn if full_vn else full_jp

            key = (current_lesson_num, num)
            ex_data = CHUKYU_GRAMMAR_EXAMPLES.get(key)
            if ex_data:
                jp_ex = ex_data['jp']
                ruby_ex = ex_data.get('ruby', jp_ex)
                vn_ex = ex_data.get('vn', '')
                if not vn_ex:
                    try:
                        vn_ex = translator.translate(jp_ex)
                    except Exception:
                        vn_ex = ""
            else:
                jp_ex = structure
                ruby_ex = structure
                try:
                    vn_ex = translator.translate(structure)
                except Exception:
                    vn_ex = ""

            ex_full = f"{jp_ex}\n→ {vn_ex}" if jp_ex and vn_ex else (jp_ex or vn_ex)
            examples_list = []
            if jp_ex or vn_ex:
                examples_list.append({
                    "japanese": jp_ex,
                    "furigana_html": ruby_ex or jp_ex,
                    "vietnamese": vn_ex
                })

            items.append({
                "front": structure or full_jp,
                "structure": structure or full_jp,
                "lesson": current_lesson_title,
                "reading": "",
                "meaning": meaning,
                "example": ex_full,
                "examples": examples_list
            })
        else:
            i += 1

    print(f"  Total Chukyu Grammar: {len(items)}")
    return items


# ==============================================================================
# 6. DISTRACTOR AUGMENTATION FOR ALL DECKS
# ==============================================================================
def augment_all_distractors(data):
    """
    Augment every item in the dataset with exactly 3 jap_decoys and 3 viet_decoys.
    """
    print("\nAugmenting distractors for multiple-choice quizzes...")

    # Collect global meanings for robust fallbacks
    all_dm_kanji_meanings = [
        item.get('meaning', '')
        for day in data.get('dungmori', {}).get('kanji', {}).values()
        for item in day if item.get('meaning')
    ] + [
        ex.get('meaning', '')
        for day in data.get('dungmori', {}).get('kanji', {}).values()
        for item in day
        for ex in item.get('examples', []) if ex.get('meaning')
    ]

    all_dm_vocab_meanings = [
        item.get('meaning', '')
        for day in data.get('dungmori', {}).get('vocab', {}).values()
        for item in day if item.get('meaning')
    ]

    all_ck_vocab_meanings = [
        item.get('meaning', '')
        for day in data.get('chukyu', {}).get('vocab', {}).values()
        for item in day if item.get('meaning')
    ]

    all_dm_grammar_meanings = [
        item.get('meaning', '')
        for day in data.get('dungmori', {}).get('grammar', {}).values()
        for item in day if item.get('meaning')
    ]

    all_ck_grammar_meanings = [
        item.get('meaning', '')
        for day in data.get('chukyu', {}).get('grammar', {}).values()
        for item in day if item.get('meaning')
    ]

    all_grammar_meanings = all_ck_grammar_meanings + all_dm_grammar_meanings
    all_vocab_meanings = all_dm_vocab_meanings + all_ck_vocab_meanings

    # 1. Dungmori Kanji
    print("  -> Dungmori Kanji...")
    for day_name, day_items in data.get('dungmori', {}).get('kanji', {}).items():
        day_words = [k['character'] for k in day_items] + [ex['word'] for k in day_items for ex in k.get('examples', []) if ex.get('word')]
        day_meanings = [k['meaning'] for k in day_items if k.get('meaning')] + [ex['meaning'] for k in day_items for ex in k.get('examples', []) if ex.get('meaning')]

        for k in day_items:
            k['jap_decoys'] = generate_japanese_decoys(k['character'], day_words, n=3, target_kanji=k['character'])
            k['viet_decoys'] = generate_vietnamese_decoys(k['meaning'], day_meanings, all_dm_kanji_meanings, n=3)

            for ex in k.get('examples', []):
                w = ex.get('word', '')
                m = ex.get('meaning', '')
                ex['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3, target_kanji=k['character'])
                ex['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_dm_kanji_meanings, n=3)

    # 2. Dungmori Vocab
    print("  -> Dungmori Vocab...")
    for day_name, day_items in data.get('dungmori', {}).get('vocab', {}).items():
        day_words = [v['word'] for v in day_items if v.get('word')]
        day_meanings = [v['meaning'] for v in day_items if v.get('meaning')]

        for v in day_items:
            w = v.get('word') or v.get('front', '')
            m = v.get('meaning', '')
            v['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3)
            v['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_dm_vocab_meanings, n=3)

    # 3. Dungmori Grammar
    print("  -> Dungmori Grammar...")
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

    # 4. Chukyu Vocab
    print("  -> Chukyu Vocab...")
    for day_name, day_items in data.get('chukyu', {}).get('vocab', {}).items():
        day_words = [v['word'] for v in day_items if v.get('word')]
        day_meanings = [v['meaning'] for v in day_items if v.get('meaning')]

        for v in day_items:
            w = v.get('word') or v.get('front', '')
            m = v.get('meaning', '')
            v['jap_decoys'] = generate_japanese_decoys(w, day_words, n=3)
            v['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_ck_vocab_meanings, n=3)

    # 5. Chukyu Grammar
    print("  -> Chukyu Grammar...")
    for day_name, day_items in data.get('chukyu', {}).get('grammar', {}).items():
        day_words = [g.get('front') or g.get('structure', '') for g in day_items]
        day_meanings = [g.get('meaning', '') for g in day_items if g.get('meaning')]

        for g in day_items:
            w = g.get('front') or g.get('structure', '')
            m = g.get('meaning', '')
            g['jap_decoys'] = [other for other in day_words if other != w][:3]
            if len(g['jap_decoys']) < 3:
                for gm in [item.get('front', '') for day in data['chukyu']['grammar'].values() for item in day]:
                    if gm != w and gm not in g['jap_decoys']:
                        g['jap_decoys'].append(gm)
                        if len(g['jap_decoys']) >= 3:
                            break
            if len(g['jap_decoys']) < 3:
                for gm in [item.get('front', '') for day in data.get('dungmori', {}).get('grammar', {}).values() for item in day]:
                    if gm != w and gm not in g['jap_decoys']:
                        g['jap_decoys'].append(gm)
                        if len(g['jap_decoys']) >= 3:
                            break
            g['viet_decoys'] = generate_vietnamese_decoys(m, day_meanings, all_grammar_meanings, n=3)

    # Universal safeguard to guarantee strictly 3 decoys for every entry
    all_kanji_chars = [k['character'] for day in data.get('dungmori', {}).get('kanji', {}).values() for k in day]
    all_vocab_words = [v.get('word', '') for c in ['dungmori', 'chukyu'] for day in data.get(c, {}).get('vocab', {}).values() for v in day if v.get('word')]
    all_grammar_patterns = [g.get('front', '') for c in ['dungmori', 'chukyu'] for day in data.get(c, {}).get('grammar', {}).values() for g in day if g.get('front')]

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

    print("  All distractors augmented successfully!")


# ==============================================================================
# MAIN PIPELINE
# ==============================================================================
def main():
    print("=" * 65)
    print("Advanced Japanese Flashcard & Quiz Data Extractor")
    print("Processing 3 PDFs: Dungmori, Chukyu Vocab, and Chukyu Grammar")
    print("=" * 65)

    dm_doc = pymupdf.open(DUNGMORI_PDF)

    # 1. Extract Dũng Mori
    dm_kanji = extract_dungmori_kanji(dm_doc)
    dm_vocab = extract_dungmori_vocab(dm_doc)
    dm_grammar = extract_dungmori_grammar(dm_doc)

    # 2. Extract Chukyu Vocab & Grammar
    ck_vocab = extract_chukyu_vocab(CHUKYU_VOCAB_PDF)
    ck_grammar = extract_chukyu_grammar(CHUKYU_GRAMMAR_PDF)

    print("\n--- Summary of Extracted Items ---")
    print(f"Dũng Mori Kanji  : {len(dm_kanji)} items")
    print(f"Dũng Mori Vocab  : {len(dm_vocab)} items")
    print(f"Dũng Mori Grammar: {len(dm_grammar)} items")
    print(f"Chukyu Vocab     : {len(ck_vocab)} items")
    print(f"Chukyu Grammar   : {len(ck_grammar)} items")

    # NEW CHUNKING LOGIC:
    # Strictly 20 items per chunk for Kanji and Vocab
    # 10 structures per chunk for Grammar
    dm_kanji_chunks = chunk_by_size(dm_kanji, chunk_size=20)
    dm_vocab_chunks = chunk_by_size(dm_vocab, chunk_size=20)
    dm_grammar_chunks = chunk_by_size(dm_grammar, chunk_size=10)

    ck_vocab_chunks = chunk_by_size(ck_vocab, chunk_size=20)
    ck_grammar_chunks = chunk_by_size(ck_grammar, chunk_size=10)

    print("\n--- Chunking Results ---")
    print(f"Dũng Mori Kanji  : {len(dm_kanji_chunks)} chunks (strictly 20 items/chunk)")
    print(f"Dũng Mori Vocab  : {len(dm_vocab_chunks)} chunks (strictly 20 items/chunk)")
    print(f"Dũng Mori Grammar: {len(dm_grammar_chunks)} chunks (10 items/chunk)")
    print(f"Chukyu Vocab     : {len(ck_vocab_chunks)} chunks (strictly 20 items/chunk)")
    print(f"Chukyu Grammar   : {len(ck_grammar_chunks)} chunks (10 items/chunk)")

    # STEP 2 JSON Schema:
    output = {
        "dungmori": {
            "kanji": dm_kanji_chunks,
            "vocab": dm_vocab_chunks,
            "grammar": dm_grammar_chunks
        },
        "chukyu": {
            "vocab": ck_vocab_chunks,
            "grammar": ck_grammar_chunks
        }
    }

    # Generate hardcore distractors
    augment_all_distractors(output)

    # Write data.json
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # Write data.js
    with open(OUTPUT_JS, "w", encoding="utf-8") as f:
        f.write("window.FLASHCARD_DATA = ")
        json.dump(output, f, ensure_ascii=False)
        f.write(";\n")

    print(f"\n✓ Saved {OUTPUT_JSON} ({os.path.getsize(OUTPUT_JSON) // 1024} KB)")
    print(f"✓ Saved {OUTPUT_JS} ({os.path.getsize(OUTPUT_JS) // 1024} KB)")

    print("\nDone!")

if __name__ == "__main__":
    main()
