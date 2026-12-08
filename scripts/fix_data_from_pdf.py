"""
Sửa dữ liệu web theo đúng file PDF gốc (xem bao-cao-kiem-tra-du-lieu.md).

- Trung Cấp – Từ vựng: sửa 18 mục nghĩa sai / thiếu.
- Dũng Mori – Hán tự: dựng lại toàn bộ từ PDF theo vị trí chữ trên trang
  (chỉ giữ Âm Hán Việt + từ ví dụ như sách, bỏ "nghĩa"/"Kun" tự chế).
- Dũng Mori – Từ vựng: thêm từ bị mất, bỏ chữ rác, sửa cách đọc.
- Dũng Mori – Ngữ pháp: dựng lại cấu trúc + nghĩa từ PDF, giữ câu ví dụ.

Chạy từ thư mục gốc:  python scripts/fix_data_from_pdf.py
"""
import bisect
import json
import os
import random
import re
import sys
import unicodedata

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from distractor_generator import generate_japanese_decoys, generate_vietnamese_decoys  # noqa: E402

sys.stdout.reconfigure(encoding='utf-8')

DM_PDF = os.path.join(ROOT, 'docs', 'DUNGMORI_Tổng hợp N3 (Ebook).pdf')


def is_cjk(c):
    return '一' <= c <= '鿿' or c in '々〆'


def furigana_html(word, reading):
    """<ruby> cho phần Hán tự, căn theo phần kana đi kèm."""
    if not word or not reading or word == reading or not any(is_cjk(c) for c in word):
        return word or ''
    tokens = re.findall(r'[一-鿿々〆]+|[^一-鿿々〆]+', word)
    parts, pos = [], 0
    for i, tok in enumerate(tokens):
        if not is_cjk(tok[0]):
            if reading[pos:pos + len(tok)] != tok:
                return f'<ruby>{word}<rt>{reading}</rt></ruby>'
            parts.append(tok)
            pos += len(tok)
        elif i + 1 < len(tokens):
            nxt = tokens[i + 1]
            idx = reading.find(nxt, pos + 1)
            if idx == -1:
                return f'<ruby>{word}<rt>{reading}</rt></ruby>'
            parts.append(f'<ruby>{tok}<rt>{reading[pos:idx]}</rt></ruby>')
            pos = idx
        else:
            parts.append(f'<ruby>{tok}<rt>{reading[pos:]}</rt></ruby>')
            pos = len(reading)
    if pos != len(reading):
        return f'<ruby>{word}<rt>{reading}</rt></ruby>'
    return ''.join(parts)


def flatten(days):
    return [it for _, items in sorted(days.items(), key=lambda kv: int(re.sub(r'\D', '', kv[0]) or 0)) for it in items]


def chunk(items, size):
    return {f'Ngày {i // size + 1}': items[i:i + size] for i in range(0, len(items), size)}


def nv(s):
    return re.sub(r'[^0-9a-zà-ỹđ]', '', unicodedata.normalize('NFC', (s or '').lower()))


# ════════════════════════════════════════════════════════════════════
# 1. TRUNG CẤP – TỪ VỰNG
# ════════════════════════════════════════════════════════════════════
CK_VOCAB_MEANING = {
    '一気に': 'đột biến, một lần, một hơi',
    '～市': 'thành phố ～',
    '天丼': 'cơm Tendon（cơm phủ tôm Tempura）',
    'カツ丼': 'cơm Katsudon（cơm phủ thịt lợn chiên xù）',
    '～時がある': 'có lúc ～, có khi ~',
    'リサイクル運動': 'phong trào vận động tái chế',
    'リサイクルボックス': 'thùng đựng rác tái chế',
    'あいづち': 'dùng để chỉ những phản ứng, lời nói hoặc cử chỉ nhằm thể hiện rằng bạn đang lắng nghe người khác nói trong hội thoại',
    '黙る': 'im lặng',
    'あいづちを打つ': 'nói đệm [aizuchi] (nói những từ đệm khi ai đó đang nói thể hiện sự chú ý lắng nghe của người nghe)',
    '違和感': 'cảm giác (khác thường / không ổn / lạ lạ)',
    '看護婦': 'y tá, điều dưỡng viên（nữ）',
    '〜のような形': 'hình dạng giống như ~',
    '丁寧に': 'cẩn thận, kỹ càng, lịch sự',
    '教授': 'giáo sư',
    '模範的な': 'mang tính (kiểu mẫu / gương mẫu), chuẩn mực',
}
# Từ bị mất: (chèn sau từ này, mục mới)
CK_VOCAB_MISSING = [
    ('リサイクル運動', {'word': '～のだ', 'reading': '～のだ',
                     'meaning': 'dạng thường của「～んです」(mang nghĩa giải thích)'}),
    ('教授', {'word': '通信販売', 'reading': 'つうしんはんばい',
            'meaning': 'bán hàng qua (mạng / bưu điện / điện thoại / internet), bán hàng từ xa'}),
]


def fix_ck_vocab(data):
    items = flatten(data['chukyu']['vocab'])
    for it in items:
        if it['word'] in CK_VOCAB_MEANING:
            it['meaning'] = CK_VOCAB_MEANING[it['word']]
    for after, new in CK_VOCAB_MISSING:
        if any(it['word'] == new['word'] for it in items):
            continue
        idx = next(i for i, it in enumerate(items) if it['word'] == after)
        new = {**new, 'front': new['word'],
               'furigana_html': f"<ruby>{new['word']}<rt>{new['reading']}</rt></ruby>"
               if any(is_cjk(c) for c in new['word']) else new['word']}
        items.insert(idx + 1, new)
    data['chukyu']['vocab'] = chunk(items, 20)
    print('Trung Cấp – Từ vựng:', len(items), 'mục')


# ════════════════════════════════════════════════════════════════════
# 2. DŨNG MORI – HÁN TỰ (trang 4–28): dựng lại theo vị trí chữ
# ════════════════════════════════════════════════════════════════════
def page_spans(page):
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if s['text'].strip():
                    out.append({'x': s['bbox'][0], 'x1': s['bbox'][2], 'y': s['bbox'][1],
                                'size': s['size'], 'font': s['font'], 't': s['text']})
    return out


def read_with_furigana(spans, furi, row_y):
    """Ghép cách đọc: phần Hán tự lấy furigana phía trên, phần kana giữ nguyên."""
    rd = ''
    for s in spans:
        t = s['t'].strip().replace(' ', '')
        fs = sorted([f for f in furi if s['x'] - 3 <= f['x'] < s['x1'] - 1 and 0 < row_y - f['y'] < 6],
                    key=lambda f: f['x'])
        if fs and any(is_cjk(c) for c in t):
            ks = [i for i, c in enumerate(t) if is_cjk(c)]
            rd += t[:ks[0]] + ''.join(f['t'].replace(' ', '').strip() for f in fs) + t[ks[-1] + 1:]
        else:
            rd += t
    return rd


# Cách đọc của chữ Hán không có furigana trong sách
DM_KANJI_READING_FIX = {
    '腹が立つ': 'はらがたつ', '手を貸す': 'てをかす', '手編み': 'てあみ', '探し物': 'さがしもの',
    '木の板': 'きのいた', '末っ子': 'すえっこ', '月が満ちる': 'つきがみちる', '骨が折れる': 'ほねがおれる',
    '胸が苦しい': 'むねがくるしい', '飛び出し': 'とびだし', '目に留まり': 'めにとまり',
    '成長': 'せいちょう', '築～年': 'ちく～ねん',
    '恩師': 'おんし', '布団': 'ふとん', '仏教': 'ぶっきょう', '大仏': 'だいぶつ',
}
# Chữ Hán bị thiếu trong lớp chữ của PDF (chỉ còn furigana) -> sửa tay theo ảnh trang
DM_KANJI_EXAMPLE_FIX = {
    ('成', '長'): ('成長', 'せいちょう', 'trưởng thành'),
}


def extract_dm_kanji(doc):
    entries = []
    for pno in range(3, 28):
        pg = doc[pno]
        spans = page_spans(pg)
        seps_all = [(dr['rect'].x0, dr['rect'].y0) for dr in pg.get_drawings()
                    if dr['rect'].width > 100 and dr['rect'].height < 3]
        for col in (0, 1):
            inc = (lambda x: x < 285) if col == 0 else (lambda x: x >= 285)
            cs = [s for s in spans if inc(s['x'])]
            seps = sorted(set(round(y) for x, y in seps_all if inc(x)))
            kanjis = sorted([s for s in cs if s['size'] >= 13 and len(s['t'].strip()) == 1 and is_cjk(s['t'].strip())],
                            key=lambda s: s['y'])
            ents = []
            for k in kanjis:
                hv = [s for s in cs if 'Semibold' in s['font'] and abs(s['y'] - k['y'] - 6) < 6 and s['x'] > k['x']]
                ents.append({'character': k['t'].strip(), 'y': k['y'], 'hanviet': ' '.join(s['t'].strip() for s in hv),
                             'rows': []})
            big = [s for s in cs if 9 <= s['size'] <= 11 and 'Semibold' not in s['font'] and s['t'].strip() != '□']
            furi = [s for s in cs if s['size'] < 6.5 and s['t'].strip() != '□']
            mean = [s for s in cs if 8 <= s['size'] <= 9 and re.search(r'[A-Za-zÀ-ỹ0-9]', s['t'])]
            rows = []
            for s in sorted(big, key=lambda s: (s['y'], s['x'])):
                if rows and abs(rows[-1]['y'] - s['y']) < 4:
                    rows[-1]['sp'].append(s)
                else:
                    rows.append({'y': s['y'], 'sp': [s], 'm': []})
            rows = [r for r in rows if not ''.join(x['t'] for x in r['sp']).strip().isdigit()]
            for r in rows:
                r['sp'].sort(key=lambda s: s['x'])
                # Ký tự không phải tiếng Nhật (vd. "(") lọt vào cột từ -> trả về cho nghĩa
                jp = [s for s in r['sp'] if re.search(r'[぀-ヿ一-鿿々～]', s['t'])
                      or s['t'].strip().isdigit()]
                r['extra'] = ''.join(s['t'] for s in r['sp'] if s not in jp).strip()
                r['word'] = ''.join(s['t'] for s in jp).replace(' ', '').strip()
                r['reading'] = read_with_furigana(jp, furi, r['y'])
            for m in mean:
                if rows:
                    min(rows, key=lambda r: abs(r['y'] + 5 - m['y']))['m'].append(m)
            for r in rows:
                text = ' '.join(m['t'].strip() for m in sorted(r['m'], key=lambda m: (round(m['y']), m['x'])))
                r['meaning'] = re.sub(r'\s+', ' ', (r['extra'] + text).strip())
                band = bisect.bisect(seps, r['y'])
                same_band = [e for e in ents if bisect.bisect(seps, e['y']) == band] or ents
                owners = [e for e in ents if e['character'] in r['word']] or same_band
                if owners:
                    min(owners, key=lambda e: abs(e['y'] - r['y']))['rows'].append(r)
            entries.extend(ents)
    return entries


def rebuild_dm_kanji(data, doc):
    old = flatten(data['dungmori']['kanji'])
    old_ex = {}
    for k in old:
        for ex in k.get('examples', []):
            old_ex.setdefault(ex.get('word'), ex)
    items = []
    for e in extract_dm_kanji(doc):
        exs = []
        for r in sorted(e['rows'], key=lambda r: r['y']):
            word, reading, meaning = r['word'], r['reading'], r['meaning']
            if (e['character'], word) in DM_KANJI_EXAMPLE_FIX:
                word, reading, meaning = DM_KANJI_EXAMPLE_FIX[(e['character'], word)]
            if word in DM_KANJI_READING_FIX:
                reading = DM_KANJI_READING_FIX[word]
            prev = old_ex.get(word)
            if prev and nv(prev.get('meaning')) == nv(meaning):
                meaning = prev['meaning']          # giữ cách viết cũ nếu cùng nội dung
            meaning = re.sub(r'(?<=\w) (?=\w)', ' ', meaning).replace('đ iểm', 'điểm')
            exs.append({'word': word, 'reading': reading, 'meaning': meaning,
                        'furigana_html': furigana_html(word, reading)})
        items.append({'character': e['character'], 'front': e['character'], 'hanviet': e['hanviet'],
                      'meaning': '', 'on': [], 'kun': [], 'examples': exs})
    bad = [(k['character'], x['word'], x['reading']) for k in items for x in k['examples']
           if any(is_cjk(c) for c in x['reading']) or not x['meaning']]
    if bad:
        print('  !! Cần xem lại:', bad)
    data['dungmori']['kanji'] = chunk(items, 20)
    print('Dũng Mori – Hán tự:', len(items), 'chữ,', sum(len(k['examples']) for k in items), 'từ')


# ════════════════════════════════════════════════════════════════════
# 3. DŨNG MORI – TỪ VỰNG (trang 30–44)
# ════════════════════════════════════════════════════════════════════
# Mục bị vỡ / gộp sai: chữ cũ trên web -> (chữ, cách đọc, nghĩa) đúng theo PDF
DM_VOCAB_REPLACE = {
    '生む・産む': ('生む・産む', 'うむ・うむ',
                 '・産む: Sinh con, đẻ trứng ・生む: Tạo ra (kiệt tác), tạo kỷ lục/ Gây (hiểu nhầm)'),
    '思い出す': ('思い出す', 'おもいだす', 'Nhớ lại ・思い出: kỷ niệm'),
    '間に合': ('間に合わせる', 'まにあわせる', 'Làm cho kịp giờ'),
    '代わる・ 替わる・ 換わる': ('代わる・替わる・換わる', 'かわる・かわる・かわる',
                          'Thay, thay đổi ・代える: thay thế ・替える: đổi cái cũ sang mới ・換える: trao đổi A với B'),
    '間違う': ('間違う', 'まちがう', 'Sai, làm sai'),
    '交じる混じる': ('交じる・混じる', 'まじる・まじる', 'Giao vào, lẫn vào'),
    '交ざる混ざる': ('交ざる・混ざる', 'まざる・まざる', 'Được trộn lẫn'),
    '交ぜる混ぜる': ('交ぜる・混ぜる', 'まぜる・まぜる', 'Lẫn - Trộn, khuấy'),
    '解ける溶ける': ('解ける・溶ける', 'とける・とける', 'Được giải quyết - Tan chảy'),
    '解く・溶く溶かす': ('解く・溶く・溶かす', 'とく・とく・とかす', 'Giải, giải quyết - Hòa tan, làm nóng chảy'),
    '済ませる済ます': ('済ます・済ませる', 'すます・すませる', 'Hoàn thành'),
    '超える越える・超え（定員、能力、予想': ('超える・越える', 'こえる・こえる',
        '・超える（定員、能力、予想）: vượt về số lượng, vượt ngoài dự kiến,… '
        '・越える（山、権限、障害）: vượt qua (núi, quyền hạn, trở ngại)'),
    # Nghĩa bị dính câu bài tập / đáp án / nhãn từ loại
    '助ける': (None, None, 'Cứu, giúp'),
    '差す': (None, 'さす', '(Mặt trời) Chiếu sáng - Mở/ bật (ô) - Nhỏ (thuốc mắt)'),
    '理解': (None, None, 'Lý giải, hiểu'),
    '性格': (None, None, 'Tính cách'),
    '終わり': (None, None, 'Kết thúc'),
    '満足な': (None, None, 'Thỏa mãn, hài lòng'),
    '我慢強い': (None, None, 'Giỏi chịu đựng'),
    '次々に': (None, None, 'Lần lượt, liên tiếp'),
    'しばらく': (None, None, 'Chốc lát, một thời gian (dài)'),
    '直接': (None, None, 'Trực tiếp'),
    'ペンキ': (None, None, 'Sơn'),
    # Sách in nhầm nghĩa "Sức khỏe"
    '望む': (None, None, 'Mong muốn, hy vọng ・望み: hy vọng, mong muốn'),
    # Cách đọc bị thiếu chữ
    '付き合う': (None, 'つきあう', None), '間に合う': (None, 'まにあう', None),
    'すれ違う': (None, 'すれちがう', None), '繰り返す': (None, 'くりかえす', None),
    'やり取り': (None, 'やりとり', None), 'お礼': (None, 'おれい', None),
    '締め切り': (None, 'しめきり', None), '知り合い': (None, 'しりあい', None),
    '思い出': (None, 'おもいで', None), 'お詫び': (None, 'おわび', None),
    'やる気': (None, 'やるき', None), '蒸し暑い': (None, 'むしあつい', None),
    '当たり前': (None, 'あたりまえ', None), 'いつの間にか': (None, 'いつのまにか', None),
    '固い・硬い': (None, 'かたい・かたい', None),
    # Sách không in furigana -> bổ sung cách đọc
    '見かける': (None, 'みかける', None), '行う': (None, 'おこなう', None),
    '暮らす': (None, 'くらす', None), '巻く': (None, 'まく', None), '守る': (None, 'まもる', None),
    '信じる': (None, 'しんじる', None), '通じる': (None, 'つうじる', None), '飽きる': (None, 'あきる', None),
    '眠る': (None, 'ねむる', None), '祈る': (None, 'いのる', None), '祝う': (None, 'いわう', None),
    '感じる': (None, 'かんじる', None), '明ける': (None, 'あける', None), '浅い': (None, 'あさい', None),
}
# Từ bị mất: (chèn trước từ này, chữ, cách đọc, nghĩa)
DM_VOCAB_MISSING = [
    ('おごる', 'ごちそうする・ごちそう', 'ごちそうする・ごちそう', 'Chiêu đãi ・ごちそう: tiệc'),
    ('迷惑', 'おしゃべり', 'おしゃべり', 'Nói chuyện riêng'),
    ('ペコペコ', 'びしょびしょ', 'びしょびしょ', 'Ướt sũng'),
    ('がらがら', 'めちゃめちゃ', 'めちゃめちゃ', 'Bừa bộn, lộn xộn'),
    ('がらがら', 'めちゃくちゃ', 'めちゃくちゃ', 'Rối tung rối mù - Tan nát'),
    ('がらがら', 'ぐちゃぐちゃ', 'ぐちゃぐちゃ', 'Bừa bộn, bừa bãi, lộn xộn'),
    ('おとなしい', 'うらやましい', 'うらやましい', 'Ghen tỵ (mong muốn được như người ta)'),
    ('蒸し暑い', 'もったいない', 'もったいない', 'Lãng phí'),
    ('まるで', 'どうしても', 'どうしても', 'Dù thế nào'),
    ('ちっとも', '少なくとも', 'すくなくとも', 'Ít nhất, tối thiểu'),
    ('ウイルス', 'インターネット', 'インターネット', 'Internet'),
    ('ストーリー', 'スケジュール', 'スケジュール', 'Lịch trình, kế hoạch'),
    ('フルーツ', 'ファストフード', 'ファストフード', 'Đồ ăn nhanh'),
    ('チラシ', 'パンフレット', 'パンフレット', 'Pamphlet, cuốn sách nhỏ quảng cáo'),
]


def fix_dm_vocab(data):
    items = flatten(data['dungmori']['vocab'])
    for it in items:
        fix = DM_VOCAB_REPLACE.get(it['word'])
        if not fix:
            continue
        word, reading, meaning = fix
        if word:
            it['word'] = it['front'] = word
        if reading:
            it['reading'] = reading
        if meaning:
            it['meaning'] = meaning
        it['furigana_html'] = furigana_html(it['word'], it['reading'])
    for before, word, reading, meaning in DM_VOCAB_MISSING:
        if any(it['word'] == word for it in items):
            continue
        idx = next(i for i, it in enumerate(items) if it['word'] == before)
        items.insert(idx, {'word': word, 'front': word, 'reading': reading, 'meaning': meaning,
                           'furigana_html': furigana_html(word, reading)})
    bad = [it['word'] for it in items if any(is_cjk(c) for c in it['reading'])
           or re.search(r'[１-４]．|（p\.|　|動詞|名詞|形容詞|副詞', it['meaning'])]
    if bad:
        print('  !! Cần xem lại:', bad)
    data['dungmori']['vocab'] = chunk(items, 20)
    print('Dũng Mori – Từ vựng:', len(items), 'mục')


# ════════════════════════════════════════════════════════════════════
# 4. DŨNG MORI – NGỮ PHÁP (trang 46–58): dựng lại cấu trúc + nghĩa
# ════════════════════════════════════════════════════════════════════
JP_RE = re.compile(r'[぀-ヿ一-鿿々～ＶＮＡ]')
VN_RE = re.compile(r'[à-ỹÀ-ỸđĐ]|[a-zA-Z]{3,}')


def _lines(spans, sep=' '):
    lines = []
    for s in sorted(spans, key=lambda s: (s['y'], s['x'])):
        if lines and abs(lines[-1]['y'] - s['y']) < 3.5:
            lines[-1]['sp'].append(s)
        else:
            lines.append({'y': s['y'], 'sp': [s]})
    out = []
    for l in lines:
        t = ''.join(x['t'] for x in sorted(l['sp'], key=lambda x: x['x']))
        t = re.sub(r'\s+', ' ', t).strip()
        if t:
            out.append(t)
    return out


def extract_dm_grammar_rows(doc):
    rows = []
    for pno in range(45, 58):
        pg = doc[pno]
        seps = sorted(set(round(dr['rect'].y0) for dr in pg.get_drawings()
                          if dr['rect'].width > 150 and dr['rect'].height < 3))
        if not seps:
            continue
        bands = {}
        for s in page_spans(pg):
            if s['size'] < 6 or s['y'] < seps[0] - 2 or s['y'] > seps[-1] + 2:
                continue
            bands.setdefault(bisect.bisect(seps, s['y'] + 4), []).append(s)
        for bi in sorted(bands):
            sp = bands[bi]
            left = [s for s in sp if s['size'] >= 8.5]   # ví dụ in cỡ 8, cấu trúc + nghĩa cỡ 9
            struct = [s for s in left if not VN_RE.search(s['t'])]
            mean = [s for s in left if VN_RE.search(s['t'])]
            rows.append({'page': pno + 1, 'structure': _lines(struct), 'meaning': _lines(mean)})
    return rows


# Cấu trúc + nghĩa của 128 mẫu, viết lại theo đúng ảnh trang PDF (theo thứ tự trong sách).
# Lớp chữ của PDF xếp công thức thành nhiều cột/ngoặc nên không đọc tự động được chính xác.
DM_GRAMMAR = [
    ('Vます ＋ 始める', 'Bắt đầu ~'),
    ('Vます ＋ 終わる', 'Kết thúc, xong ~'),
    ('Vます ＋ 続ける', 'Duy trì, liên tục, tiếp tục ~'),
    ('Vます ＋ きる', '~ Hết toàn bộ / ~ vô cùng, rất'),
    ('Vます ＋ たて / たてのN', 'Vừa mới ~'),
    ('Vます ＋ あげる', 'Hoàn thành xong ~'),
    ('Vます ＋ かけだ / かける / かけの ＋ N', 'Đang ... dở'),
    ('Vます / Vません ＋ ように', 'Cầu cho / Mong cho ~'),
    ('(1) Vた・Vない / Aい・Aな / Nの ＋ まま（で・だ）　(2) Vる ＋ まま（に）～する',
     '(1) Cứ để nguyên… / Vẫn… như vậy　(2) Làm... theo đúng như (động từ thường chia ở thể bị động)'),
    ('Vます ＋ っぱなし（だ / で） / っぱなしに ＋ する / なる / っぱなしの ＋ N',
     '(1) Cứ để nguyên ... (để nguyên trạng thái – thường là do vô ý, mà làm gì khác)　(2) ... suốt (miêu tả việc cứ làm gì đó suốt)'),
    ('普通形 ＋ といっても', 'Dù nói là ~'),
    ('Vば ＋ よかった（のに）', 'Biết thế ~'),
    ('Vる ＋ といい / Vば ＋ いい / Vた ＋ らいい', 'Ước gì / Giá mà ~'),
    ('(1) ～によると / によれば、普通形 ＋ そうだ　(2.1) Aい・Aな ＋ そうだ / そうな ＋ N / そうに ＋ V（Aくなさそうだ / Aじゃなさそうだ）　'
     '(2.2) Vます ＋ そうだ　(2.3) Vます ＋ そうだ / そうに（も）ない',
     '(1) Nghe nói (伝聞)　(2.1) Trông có vẻ ~　(2.2) Trông sắp xảy ra / rơi vào trạng thái gì đó ~　(2.3) Có lẽ sẽ, có khả năng sẽ ~'),
    ('N ＋ らしい', 'Ra dáng, đậm chất, chuẩn ~'),
    ('普通形（N・Aな bỏ だ） ＋ らしい', 'Hình như, nghe nói ~'),
    ('(1) 普通形 / Aな / Nの ＋ ようだ　(2) (V・Aい) 普通形 / N / Aな ＋ みたい（だ）', 'Có vẻ như, hình như'),
    ('(1) N ＋ のように / のような ＋ N　(2) N ＋ みたい', 'Chẳng hạn như ~'),
    ('(1) Nの / Vる・Vた / Vている ＋ ようだ / ように / ような ＋ N　(2) N / Vる・Vた / Vている ＋ みたい（だ） / みたいに / みたいな ＋ N',
     'Giống như ~ / Cứ như thể là ~'),
    ('(1) Vて / Aくて / Nで / Aなで ＋ もいい / もかまわない　(2) Vな(い) / Aく(ない) / N・Aな じゃ(ない) ＋ なくてもいい / なくてもかまわない',
     '…cũng được / …cũng không sao ~'),
    ('Vて / Aくて / Nで / Aなで ＋ はいけない / はだめだ / はならない', 'Không được ~'),
    ('V(ない) / Aく / Nで / Aなで ＋ なければならない / なければいけない / なくてはならない / なくてはいけない', 'Phải, buộc phải'),
    ('Nに ＋ Vて ＋ ほしい / ほしくない　Nに ＋ Vないで ＋ ほしい', 'Muốn N làm gì / không làm gì ~'),
    ('～させてほしい / ～させていただく / ～させてくださる',
     'Muốn, cho phép tôi... / (Tôi) xin phép là sẽ ~ (Thể sai khiến: はなす → はなさせる, たべる → たべさせる, '
     'みる → みさせる, する → させる, くる → こさせる)'),
    ('～せられる / ～させられる', 'Bị bắt / Bị khiến cho…'),
    ('Vる ＋ しかない', 'Chỉ còn cách ~'),
    ('Nの / V・Aい 普通形 / Aな ＋ ためだ / ため（に） / ための', 'Vì / Do ~'),
    ('N ＋ なんか / なんて', '1: Ví dụ như, chẳng hạn như…　2: Những thứ như…'),
    ('Vる / Vない ＋ ところだった', 'Suýt nữa thì...'),
    ('Số lượng ＋ おきに', 'Cứ cách, cứ mỗi...'),
    ('(1) N ＋ ごとに　(2) Vる ＋ ごとに', '(1) Cứ mỗi ... (thì 1 lần), theo đơn vị ...　(2) Cứ mỗi lần ... lại'),
    ('N ＋ ぬき', 'Mà không / bỏ...'),
    ('N ＋ だらけ', 'Chỉ toàn là…'),
    ('N / Vて ＋ ばかり / ばかりだ / ばかりいる', 'Chỉ toàn…'),
    ('N ＋ 向き', 'Phù hợp với…'),
    ('N ＋ 向けの ＋ N / 向けに', 'Dành cho, hướng tới / Phục vụ cho...'),
    ('N / Vます ＋ がち', 'Thường, hay…'),
    ('Vた(い) / A(い) / A(な) ＋ がる', '1: Muốn, thích...　2: Cảm thấy, cảm giác…'),
    ('Thời gian / Địa điểm ＋ から ～ にかけて', 'Từ… đến…'),
    ('N / Vて ＋ 以来', 'Kể từ khi...'),
    ('Nの / Aな / Aい / V普通形 ＋ 間（は）', 'Trong suốt, xuyên suốt ~ (=> lúc)'),
    ('Nの / Aな / Aい / V普通形 ＋ 間に', 'Trong khoảng khi...'),
    ('Nの / Aな / Aい / Vる・Vている・Vない ＋ うちに', '1: Trong lúc, trước khi　2: Trong lúc còn'),
    ('Nの / Vている ＋ 最中（に） / 最中だ', 'Đang trong lúc'),
    ('Vる / Vている / Vた ＋ ところに（へ／を／で）',
     '1: ところに: Vào thời điểm...　2: ところへ: Tới...　3: ところを: Vào lúc...　4: ところで: Sau khi...'),
    ('N ＋ とは / というの ＋ ～ことだ / のことだ / という意味だ / の略だ', 'Có nghĩa là…'),
    ('N / Vる / A普 ＋ とか～とか', 'Nào là…'),
    ('N / 普通形 (V・A) ＋ というより', 'Nói đúng hơn là…'),
    ('Vる（の） / N / A(な) / Aい ＋ なら', 'Nếu như…'),
    ('N ＋ というと / といえば / といったら', 'Nếu nói tới…'),
    ('Vる ＋ には', 'Để cho...'),
    ('Nの / Vる / Vた ＋ ついでに', 'Nhân tiện…'),
    ('Nの・である / Aな・である / Vた・Vる・Aい ＋ うえ（に）', 'Hơn nữa, thêm vào đó...'),
    ('Nの / Aな / Aい / V普通形 ＋ くせに', 'Vậy mà, thế mà…'),
    ('Vる / Nの ＋ たびに', 'Cứ mỗi lần…'),
    ('Vた ＋ とたん（に）', 'Ngay khi vừa mới...'),
    ('Nの（である） / Aな（である） / Aい・V（普） ＋ かわりに', '1: Đổi lại, bù lại　2: Thay vì, thay cho…'),
    ('普通形 / Aな・である / Nの・である ＋ おかげだ / おかげで / おかげか', 'Nhờ có…'),
    ('普通形 / Aな・である / Nの ＋ せいだ / せいで / せいか', 'Chỉ tại, tại vì...'),
    ('普通形 ＋ ということだ', 'Nghe nói là...'),
    ('N ＋ はもちろん', 'Là đương nhiên…'),
    ('普通形 (Aな・である) (N・Nである) ＋ ばかりで（は）なく', 'Không chỉ… mà còn…'),
    ('V・Aい（普） / Nである / Aな・Aなである ＋ 反面', 'Mặt khác, trái lại thì…'),
    ('Vて ＋ からでなければ / からでないと', 'Nếu không làm… trước thì…'),
    ('普通形 / Aな・N ＋ である / N ＋ かのような / かのように / かのよう', 'Cứ như thể là…'),
    ('N / Vる・Vないこと ＋ にする', 'Chọn / quyết định…　※ Vるようにしている: đang cố gắng thực hiện V thành thói quen;'
     ' Vるようにする ＝ Vることにする'),
    ('Vよう ＋ とする（phủ định: Vようとしない）',
     '1: Cố gắng / nỗ lực thực hiện điều gì đó　2: Sắp xảy ra / diễn ra việc gì đó hoặc thay đổi gì đó'),
    ('Vて ＋ いく', '(Sách không ghi nghĩa, theo câu ví dụ) (1) … dần, ngày càng … (từ nay trở đi)　(2) Làm … rồi đi'),
    ('Vて ＋ くる', '(Sách không ghi nghĩa, theo câu ví dụ) (1) … dần (từ trước đến nay)　(2) Đã làm … suốt (cho đến bây giờ)'),
    ('Vて / Vたくて / Aくて / Aなで ＋ しかたがない / しょうがない', 'Rất, vô cùng…'),
    ('普通形（Aな・N bỏ だ） ＋ かと思った', 'Cứ tưởng là…'),
    ('N ＋ について（は / も / の N）', 'Về…'),
    ('N / Vること ＋ によって', 'Bằng, thông qua...'),
    ('N ＋ によって', 'Vì, lý do…'),
    ('N ＋ によって', 'Tùy vào, tùy theo…'),
    ('N ＋ によっては', 'Tùy vào…'),
    ('N ＋ に関して（は / の ＋ N）、～ / に関する ＋ N ～', 'Về, liên quan đến…'),
    ('N ＋ に対して / に対し（は / も / の N）、～ / に対する ＋ N ～', 'Đối với, với / Cho đối tượng nào đó…'),
    ('普 / N / Aな・である / Nな・である ＋（の）に対して', 'Trái với, so với… thì…'),
    ('N ＋ に比べて、～ / に比べ、～', 'So với…'),
    ('N ＋ において（は / も）、～ / においての ＋ N ～ / における ＋ N ～', 'Ở, tại, trong, trên…'),
    ('N ＋ にとって（は / も / の N）', 'Đối với…'),
    ('N ＋ にわたって / にわたり、～ / にわたる ＋ N ～ / にわたった ＋ N ～', 'Trên toàn / Trong suốt ~'),
    ('N ＋ を中心に / と（して） / を中心にした / 中心とした ＋ N / を中心に / とする ＋ N', 'Chủ yếu là, trọng tâm là…'),
    ('N ＋ を通して / ～を通じて / を通しての N', '1: Thông qua…　2: Trong suốt…'),
    ('N ＋ として / としては / としても / としての N', '1: Với tư cách, vai trò　2: Như là…'),
    ('N ＋ ほどの N ではない / ほどではない / ほど ... ない', 'Không… bằng N'),
    ('普通形 / N / Aな（だ→な） ＋ くらい / ほど', 'Tới mức… / Ở mức độ…'),
    ('Vる / N ＋ くらい～はない / ほど～はない', 'Chẳng có… bằng'),
    ('N / Aな / Aい / V（普） ＋ くらい', 'Ít nhất là, tối thiểu là, chỉ cần, mới chỉ...'),
    ('Vる ＋ くらいなら', 'Nếu ~, thì thà ~ còn hơn'),
    ('Vて・Vる / N / N ＋ trợ từ ＋ まで / までして', 'Đến mức / Ngay cả…'),
    ('N って', 'Thường dùng thay cho は'),
    ('N1 ＋ という / って ＋ N2', 'Mà gọi là ~ (って dùng thay という)'),
    ('Mệnh đề ngắn ＋ って', 'Là…'),
    ('普通形 ＋ って', 'Nghe nói là… / Thấy bảo là…'),
    ('N / 疑問詞 ＋ だって　V過去形 ＋ たって / だって　N ＋ だって ～ N ＋ だって', 'Dù có, Cho dù…'),
    ('Vた / N・Aな ＋ だ / だった / Aかった ＋ っけ', '…ấy nhỉ? / … à? (Lịch sự hơn: ました / でした… ＋ っけ)'),
    ('Vます ＋ っこない', 'Không thể nào mà ~'),
    ('Thể quá khứ (V/A/N) ＋ たりして', 'Có lẽ, không chừng…'),
    ('Vて ＋ ちょうだい', 'Hãy....'),
    ('(V・Aい) 普通形 / (Aな・N) だ ＋ からといって', 'Dẫu nói là …'),
    ('Vて ＋ ごらん', 'Hãy thử …'),
    ('Vない ＝ ず、～ / Vないで、～ ＝ Vず（に）～（＊します → せず、＊来る → 来ずに）',
     'Làm ..., mà không làm... / Không làm..., mà thay vào đó làm...'),
    ('V(ない) ＋ ずにはいられない（ないではいられない）', 'Buộc phải, đành phải …'),
    ('(V・Aい) 普通形 / Aな / Nの ＋ ふりをする', 'Giả vờ như là / Vờ như …'),
    ('普通形 ＋ とは限らない', 'Không phải, chưa chắc đã là …'),
    ('(V・Aい) 普通形 / Nな・の・である / Aな・である ＋ わけではない', 'Không có nghĩa là ...'),
    ('(V・Aい) 普通形 / Nの・Nである / Aな・Aである ＋ はずだ', 'Chắc chắn là / đương nhiên là …'),
    ('(V・Aい) 普通形 / (N・Aな) である ＋ に過ぎない', 'Chỉ là ...'),
    ('(V・Aい) 普通形 / (N・Aな) である ＋ に違いない', 'Chắc chắn là / Nhất định là ...'),
    ('(V・Aい) 普通形 / Nの・Nである / Aな・Aなである ＋ わけだ', 'Thế nên là ...'),
    ('(V・Aい) 普通形 / Nの・Nである / Aな・Aなである ＋ はずがない / わけがない',
     'Làm sao có thể / Chắc chắn là không / Không lẽ nào mà ...'),
    ('Vる ＋ ばかりだ', 'Đang ngày càng...'),
    ('Vて / N (trợ từ) ＋ さえ', 'Ngay cả …'),
    ('Vます ＋ さえすれば / しなければ　Vて ＋ さえいれば　A(い)く / A(な)で ＋ さえあれば / なければ　'
     'Nさえ ＋ Vば / Aければ / Aなら / Nなら', 'Chỉ cần …'),
    ('Vた ＋ ものだ', 'Đã từng hay / thường xuyên ...'),
    ('Vる / Aい / N ＋ な / Aな ＋ ものか / もん', 'Không đời nào / Nhất định không ...'),
    ('普通形 (Aな / N ＋ な) ＋ ものだから / もので', 'Vì lí do là ...'),
    ('Vる / A(な)である ＋ べきだ / べきN / べきではない', 'Nên, cần, phải …'),
    ('V khả năng / V mong muốn / Aな / Aい ＋ だけ / だけの N', 'Trong khả năng, trong phạm vi …'),
    ('めったに ＋ Vない　Nは ＋ めったにない', 'Hiếm khi ...'),
    ('Vる / Vない ＋ ことがある / こともある', 'Thỉnh thoảng …'),
    ('Vます ＋ かねる / かねない', 'Khó có thể / Có thể ....'),
    ('Vた ＋ つもりで', 'Coi như, vờ như, làm như …'),
    ('Vます / N ＋ ぎみ', 'Có cảm giác hơi / Cảm thấy hơi …'),
    ('普通形 ＋ からこそ', 'Chính vì ...'),
    ('N / Vます / Aい ＋ っぽい', '(1) Cứ như / Có vẻ như...　(2) Thường hay / dễ...　(3) Nhiều / Thiên về...'),
]

# Câu dịch ví dụ bị lẫn chữ Nhật (bắt đầu câu Nhật -> câu dịch đúng theo PDF)
DM_GRAMMAR_EX_VN = {
    '夏休みの間に': 'Trong khoảng thời gian nghỉ hè, tôi đã nhớ hết toàn bộ từ vựng cho đến tận N2.',
    'それはN1': 'Đó là ngữ pháp của N1 thế nên bây giờ chưa biết cũng không sao cả.',
    'N5 の問題': 'Những câu hỏi của N5 cần phải dễ hơn.',
    '(1) A：もうすぐ': '(1) A: Sắp sửa đến sinh nhật anh người yêu rồi, nên tặng cái gì đây? '
                     'B: Ừm, ví dụ như cà vạt thì chắc cũng được đó. '
                     '(2) Thời còn đi học tôi đã nghĩ mấy chuyện như là học hành không làm cũng được.',
    '12 月に行われる': 'Tôi đang tra cứu thông tin liên quan đến kì thi JLPT được tổ chức vào tháng 12.',
    'A: 先生結婚': 'A: Nghe nói cô giáo mới kết hôn đúng không. B: À, thảo nào gần đây thấy cô ấy cười suốt thôi.',
    '全然勉強': 'Anh ấy chẳng chịu học hành gì cả, chắc chắn không thể đỗ được N3.',
}


def rebuild_dm_grammar(data, doc):
    items = flatten(data['dungmori']['grammar'])
    rows = extract_dm_grammar_rows(doc)
    assert len(items) == len(rows) == len(DM_GRAMMAR), (len(items), len(rows), len(DM_GRAMMAR))
    for it, row, (structure, meaning) in zip(items, rows, DM_GRAMMAR):
        # Kiểm tra mẫu viết tay khớp đúng hàng trong PDF (phần chữ Nhật đặc trưng phải có mặt)
        pdf_jp = re.sub(r'[\s／/＋+（）()・、～~]', '', ''.join(row['structure']))
        key = re.sub(r'[\s／/＋+（）()・、～~]|[A-Za-zÀ-ỹđĐ0-9.:]', '', structure)
        tail = re.findall(r'[぀-ヿ一-鿿]{2,}', key)
        assert not tail or any(t[-2:] in pdf_jp for t in tail), (row['page'], structure, row['structure'])
        it['front'] = it['structure'] = structure
        it['meaning'] = meaning
        for ex in it.get('examples', []):
            for prefix, vn in DM_GRAMMAR_EX_VN.items():
                if ex.get('japanese', '').startswith(prefix):
                    ex['vietnamese'] = vn
        ex0 = (it.get('examples') or [{}])[0]
        if ex0.get('japanese'):
            it['example'] = f"{ex0['japanese']}\n→ {ex0.get('vietnamese', '')}"
    data['dungmori']['grammar'] = chunk(items, 10)
    print('Dũng Mori – Ngữ pháp:', len(items), 'mẫu')


# ════════════════════════════════════════════════════════════════════
# 5. BẪY TRẮC NGHIỆM + GHI FILE
# ════════════════════════════════════════════════════════════════════
def add_decoys(data):
    random.seed(42)
    # Hán tự Dũng Mori: không có "nghĩa chữ" -> câu hỏi chữ đơn hỏi Âm Hán Việt
    all_hv = [k['hanviet'] for k in flatten(data['dungmori']['kanji']) if k['hanviet']]
    all_km = [ex['meaning'] for k in flatten(data['dungmori']['kanji']) for ex in k['examples'] if ex['meaning']]
    for items in data['dungmori']['kanji'].values():
        day_words = [k['character'] for k in items] + [ex['word'] for k in items for ex in k['examples']]
        day_hv = list(dict.fromkeys(k['hanviet'] for k in items if k['hanviet']))
        day_m = [ex['meaning'] for k in items for ex in k['examples'] if ex['meaning']]
        for k in items:
            k['jap_decoys'] = generate_japanese_decoys(k['character'], day_words, n=3, target_kanji=k['character'])
            pool = [h for h in day_hv if h != k['hanviet']] or [h for h in all_hv if h != k['hanviet']]
            k['viet_decoys'] = random.sample(pool, 3) if len(pool) >= 3 else (pool + random.sample(all_hv, 3))[:3]
            for ex in k['examples']:
                ex['jap_decoys'] = generate_japanese_decoys(ex['word'], day_words, n=3, target_kanji=k['character'])
                ex['viet_decoys'] = generate_vietnamese_decoys(ex['meaning'], day_m, all_km, n=3)

    def simple(section, all_list):
        for items in section.values():
            words = [x.get('word') or x.get('front') for x in items]
            means = [x['meaning'] for x in items if x.get('meaning')]
            for x in items:
                w = x.get('word') or x.get('front')
                x['jap_decoys'] = generate_japanese_decoys(w, words, n=3)
                x['viet_decoys'] = generate_vietnamese_decoys(x['meaning'], means, all_list, n=3)

    simple(data['dungmori']['vocab'], [x['meaning'] for x in flatten(data['dungmori']['vocab'])])
    simple(data['chukyu']['vocab'], [x['meaning'] for x in flatten(data['chukyu']['vocab'])])
    for items in data['dungmori']['grammar'].values():
        fronts = [g['front'] for g in items]
        means = [g['meaning'] for g in items]
        all_g = [g['meaning'] for g in flatten(data['dungmori']['grammar'])]
        for g in items:
            others = [f for f in fronts if f != g['front']]
            g['jap_decoys'] = random.sample(others, 3) if len(others) >= 3 else others
            g['viet_decoys'] = generate_vietnamese_decoys(g['meaning'], means, all_g, n=3)


def clean_spaces(obj):
    """Gộp khoảng trắng thừa trong nghĩa / câu dịch (do PDF căn lề bằng dấu cách)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('meaning', 'vietnamese') and isinstance(v, str):
                obj[k] = re.sub(r' {2,}', ' ', v).strip()
            else:
                clean_spaces(v)
    elif isinstance(obj, list):
        for x in obj:
            clean_spaces(x)


def main():
    path = os.path.join(ROOT, 'data.json')
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    doc = pymupdf.open(DM_PDF)
    fix_ck_vocab(data)
    rebuild_dm_kanji(data, doc)
    fix_dm_vocab(data)
    rebuild_dm_grammar(data, doc)
    clean_spaces(data)
    add_decoys(data)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ROOT, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('window.FLASHCARD_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    print('Đã ghi data.json và data.js')


if __name__ == '__main__':
    main()
