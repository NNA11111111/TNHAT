"""
Trích xuất Kanji Trung Cấp (中級漢字) từ docs/kanji chukyu.pdf
và ghi vào data.json -> chukyu.kanji (theo từng "Bài 1".."Bài 10"),
kèm bẫy trắc nghiệm, rồi cập nhật data.js.

Chạy từ thư mục gốc dự án:  python scripts/extract_kanji_chukyu.py
"""
import json
import os
import re
import sys

import pdfplumber

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from distractor_generator import generate_japanese_decoys, generate_vietnamese_decoys  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')

PDF = os.path.join(ROOT, 'docs', 'kanji chukyu.pdf')

# Vị trí cột (x0) trong PDF
X_KANJI = 34      # chữ Kanji lớn (size ~26) ; nghĩa kanji ở x≈69 cùng dòng
X_LABEL = 35      # nhãn "On" / "Kun"
X_READ = 58       # giá trị âm On / Kun
X_WORD = 181      # từ / cụm từ
X_WREAD = 306     # cách đọc của từ
X_WMEAN = 424     # nghĩa tiếng Việt của từ


def near(x, target, tol=6):
    return abs(x - target) <= tol


def parse():
    pdf = pdfplumber.open(PDF)
    lessons = {}          # "Bài N" -> [kanji entries]
    lesson = None
    cur = None            # kanji entry đang đọc
    last_ex = None        # ví dụ cuối cùng (để nối dòng nghĩa bị xuống hàng)
    last_label = None     # 'on' | 'kun'

    for page in pdf.pages[1:]:
        words = page.extract_words(keep_blank_chars=True, x_tolerance=2, extra_attrs=['size'])
        # Gom theo dòng (top xấp xỉ)
        words.sort(key=lambda w: (round(w['top']), w['x0']))
        # Nhãn On/Kun và giá trị có thể lệch 1-2pt theo chiều dọc -> ghép theo khoảng cách
        labels = [(w['top'], w['text'].strip().lower()) for w in words
                  if near(w['x0'], X_LABEL, 3) and w['text'].strip() in ('On', 'Kun')]
        for w in words:
            x, top, size, text = w['x0'], w['top'], w['size'], w['text'].strip()
            if not text:
                continue
            # Tiêu đề bài: "Bài 01" (size 27)
            m = re.match(r'^Bài\s+0*(\d+)$', text)
            if m and size > 20:
                lesson = f'Bài {int(m.group(1))}'
                lessons.setdefault(lesson, [])
                continue
            if top < 120 or top > 800:      # header / footer / tiêu đề bảng
                continue
            if re.match(r'^\(Bài\s*\d+\)$', text):   # ghi chú "(Bài 10)" tham chiếu theo sách
                continue

            if near(x, X_KANJI, 3) and size > 20:
                cur = {'character': text, 'front': text, 'hanviet': '', 'meaning': '',
                       'on': [], 'kun': [], 'examples': []}
                lessons[lesson].append(cur)
                last_ex = None
                last_label = None
            elif cur is None:
                continue
            elif near(x, 69) and not cur['meaning']:
                cur['meaning'] = text
            elif near(x, X_LABEL, 3) and text in ('On', 'Kun'):
                last_label = text.lower()
            elif near(x, X_READ):
                lab = min(labels, key=lambda l: abs(l[0] - top), default=None)
                if lab and abs(lab[0] - top) < 6:
                    last_label = lab[1]
                if last_label:
                    cur[last_label].extend(text.split())
            elif near(x, X_WORD):
                last_ex = {'word': text, 'reading': '', 'meaning': ''}
                cur['examples'].append(last_ex)
            elif near(x, X_WREAD):
                if last_ex is not None and not last_ex['reading']:
                    last_ex['reading'] = text
                elif last_ex is not None:
                    last_ex['reading'] += text
            elif near(x, X_WMEAN):
                if last_ex is None:
                    continue
                if last_ex['meaning']:
                    last_ex['meaning'] += ' ' + text
                else:
                    last_ex['meaning'] = text
            else:
                print('?? bỏ qua', lesson, cur['character'], round(x), round(top), text)
    return lessons


def finalize(lessons):
    for items in lessons.values():
        for k in items:
            for ex in k['examples']:
                word = ex['word'].lstrip('*').strip()
                ex['word'] = word
                ex['furigana_html'] = f"<ruby>{word}<rt>{ex['reading']}</rt></ruby>" if ex['reading'] else word
    return lessons


def add_decoys(lessons, all_meanings):
    for items in lessons.values():
        day_words = [k['character'] for k in items] + [ex['word'] for k in items for ex in k['examples']]
        day_meanings = [k['meaning'] for k in items if k['meaning']] + \
                       [ex['meaning'] for k in items for ex in k['examples'] if ex['meaning']]
        for k in items:
            k['jap_decoys'] = generate_japanese_decoys(k['character'], day_words, n=3, target_kanji=k['character'])
            k['viet_decoys'] = generate_vietnamese_decoys(k['meaning'], day_meanings, all_meanings, n=3)
            for ex in k['examples']:
                ex['jap_decoys'] = generate_japanese_decoys(ex['word'], day_words, n=3, target_kanji=k['character'])
                ex['viet_decoys'] = generate_vietnamese_decoys(ex['meaning'], day_meanings, all_meanings, n=3)


def main():
    lessons = finalize(parse())
    n_k = sum(len(v) for v in lessons.values())
    n_ex = sum(len(k['examples']) for v in lessons.values() for k in v)
    print(f'Đã đọc {len(lessons)} bài, {n_k} kanji, {n_ex} từ/cụm từ')

    # Kiểm tra dữ liệu thiếu
    for name, items in lessons.items():
        for k in items:
            if not k['meaning'] or not k['examples']:
                print('THIẾU', name, k['character'], k['meaning'], len(k['examples']))
            for ex in k['examples']:
                if not ex['reading'] or not ex['meaning']:
                    print('THIẾU VD', name, k['character'], ex)

    with open(os.path.join(ROOT, 'data.json'), encoding='utf-8') as f:
        data = json.load(f)

    all_meanings = [k['meaning'] for v in lessons.values() for k in v] + \
                   [ex['meaning'] for v in lessons.values() for k in v for ex in k['examples']]
    add_decoys(lessons, all_meanings)

    ck = data.setdefault('chukyu', {})
    # Đặt kanji lên đầu cho thống nhất với dungmori (kanji, vocab, grammar)
    data['chukyu'] = {'kanji': lessons, **{k: v for k, v in ck.items() if k != 'kanji'}}

    with open(os.path.join(ROOT, 'data.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ROOT, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('window.FLASHCARD_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    print('Đã ghi data.json và data.js')


if __name__ == '__main__':
    main()
