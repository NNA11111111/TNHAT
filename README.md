# 🇯🇵 Japanese N3 Flashcard & Hardcore Quiz Web App

Ứng dụng web học từ vựng, Hán tự và Ngữ pháp tiếng Nhật trình độ **JLPT N3** (theo giáo trình **Dũng Mori N3** và **Trung Cấp - 中級へ行こう**).

Giao diện hiện đại tông tối (**Dark Theme `#1a1a1a`**) phối viền vàng ánh kim (**Gold `#d4af37`**), tối ưu hóa trải nghiệm ghi nhớ qua tương tác lật thẻ và làm bài thi trắc nghiệm phản xạ với bẫy đề thi JLPT thực chiến.

---

## ✨ Tính Năng Nổi Bật

### 1. 🃏 Flashcard Học Tập Thông Minh
* **Lật thẻ 3D mượt mà:** Chuyển đổi linh hoạt giữa mặt trước và mặt sau (Phím tắt `Space`).
* **Mặt trước chỉ có chữ Hán / từ, mặt sau có đủ nghĩa và cách đọc:** Âm On/Kun và Furigana hiển thị rõ ở mặt sau, không còn lớp sọc che.
* **Chuyển chiều học:** Hỗ trợ học xuôi (*Nhật → Việt*) và học ngược (*Việt → Nhật*).
* **Đánh dấu đã thuộc:** Lọc thẻ chưa thuộc để tập trung ôn tập hiệu quả.
* **Phát âm tiếng Nhật chuẩn:** Tích hợp Speech Synthesis API đọc to từ vựng tiếng Nhật (Phím tắt `R`).

### 2. 📅 Bộ Chọn Nhiều Ngày Cùng Lúc (Multi-Day Selection)
* Thay thế dropdown đơn thuần bằng **Custom Multi-Select Dropdown với Checkbox**.
* Tùy ý chọn 1 ngày, nhiều ngày bất kỳ (ví dụ: Ngày 1 + Ngày 2 + Ngày 3) hoặc bấm **"Chọn tất cả"**.
* Hệ thống tự động **gộp (flatMap)** dữ liệu các ngày đã chọn thành một bộ thẻ duy nhất để học và thi.

### 3. 🎯 Chế Độ Ôn Tập Trắc Nghiệm (Hardcore JLPT Quiz)
* **Nhật → Việt:** Đọc từ tiếng Nhật nguyên bản (không furigana), chọn nghĩa tiếng Việt chuẩn xác trong 4 đáp án.
* **Việt → Nhật 🔥 (Bẫy đề thi JLPT):** Đọc nghĩa tiếng Việt, chọn từ tiếng Nhật đúng giữa **3 phương án gây nhiễu cực kỳ tinh vi**:
  * **Bẫy Hán tự tương tự (Visual Kanji Traps):** Tráo các chữ Kanji có nét viết và bộ thủ giống nhau (ví dụ: `持/待/特/侍`, `測/側/則/刺`, `抜/投/技`, `験/険/検/剣`, `録/緑`, `治/直`, `決/快`).
  * **Bẫy Katakana & Hiragana (Kana Vowel & Visual Traps):** Tráo nguyên âm và các chữ dễ nhầm (ví dụ: `メニュー` $\rightarrow$ `マニュー`, `ファストフード` $\rightarrow$ `ファスタフード`, `ツ/シ`, `ソ/ン`, `ア/マ`).
* **Hiệu ứng tức thì:**
  * Highlight xanh lá (`✓`) khi chọn đúng, đỏ (`✗`) khi chọn sai kèm âm thanh phản hồi.
  * Phím tắt chọn nhanh `1 - 4` hoặc `A - D`, phím `Space`/`Enter` để qua câu tiếp.
  * Bảng tổng kết kết quả (Danh hiệu *"Hoàn Hảo Tuyệt Đối!"* với vương miện 👑 nếu đạt 100%).
  * Nút **"Ôn lại câu sai"** để luyện tập lại các câu vừa làm chưa đúng.

---

## 📁 Cấu Trúc Thư Mục

```text
tnhat/
├── index.html                  # Ứng dụng Web hoàn chỉnh (React 18 + Tailwind CSS)
├── data.js                     # Dữ liệu tiếng Nhật dạng biến JS (hỗ trợ chạy offline)
├── data.json                   # Toàn bộ dữ liệu Kanji, Từ vựng, Ngữ pháp kèm distractors
├── kanji_similarity.json       # Bảng tương quan Hán tự tương đồng (1.400+ Kanji)
├── distractor_generator.py     # Module Python sinh bẫy JLPT Kanji & Kana
├── augment_decoys.py           # Script nạp distractors vào data.json & data.js
├── README.md                   # Hướng dẫn sử dụng & triển khai
├── .gitignore                  # Cấu hình bỏ qua file rác khi đưa lên Git
├── docs/                       # Tài liệu PDF giáo trình gốc
│   ├── DUNGMORI_Tổng hợp N3 (Ebook).pdf
│   ├── 【DUT】中級へ行こう単語リスト.pdf
│   ├── kanji chukyu.pdf        # Kanji Trung Cấp (中級漢字) – 10 bài / 169 chữ
│   └── nguphap.pdf             # Ngữ pháp Trung Cấp (中級へ行こう)
└── scripts/                    # Bộ công cụ trích xuất và kiểm tra dữ liệu
    ├── extract_data_final.py   # Trích xuất dữ liệu từ cả 3 PDF sang JSON (chunk 20 mục/ngày)
    ├── extract_kanji_chukyu.py # Trích Kanji Trung Cấp từ PDF vào data.json/data.js (chukyu.kanji)
    ├── build_similarity_db.py  # Xây dựng cơ sở dữ liệu tương quan Kanji
    └── verify_data.py          # Kiểm tra tính toàn vẹn của dữ liệu và distractors
```

---

## 🚀 Hướng Dẫn Chạy Cục Bộ (Local)

### Cách 1: Chạy trực tiếp
Nhấp đúp chuột vào file `index.html` để mở trực tiếp trên trình duyệt (Chrome, Edge, Firefox, Safari).

### Cách 2: Chạy qua Local HTTP Server (Khuyên dùng)
Nếu muốn chạy qua server nội bộ:
```bash
# Sử dụng Python có sẵn:
python -m http.server 8080
```
Sau đó truy cập: [http://localhost:8080](http://localhost:8080)

---

## 🌐 Hướng Dẫn Đưa Lên GitHub & Bật Web Miễn Phí (GitHub Pages)

Để lưu trữ mã nguồn và mở trang web học online trên điện thoại:

### Bước 1: Khởi tạo Git và Commit mã nguồn
Mở terminal tại thư mục dự án và chạy các lệnh sau:
```bash
# 1. Khởi tạo Git repository
git init

# 2. Thêm tất cả các file cần thiết
git add .

# 3. Tạo commit đầu tiên
git commit -m "feat: Japanese N3 Flashcard & Hardcore Quiz with Multi-Day Selection"
```

### Bước 2: Tạo Repository trên GitHub và Đẩy lên
1. Truy cập [github.com/new](https://github.com/new) và tạo một Repository mới (ví dụ đặt tên là `japanese-n3-quiz`).
2. Chạy lệnh liên kết và đẩy code lên:
```bash
# Đổi nhánh chính thành main
git branch -M main

# Thay <USERNAME> và <REPO_NAME> bằng thông tin repo GitHub của bạn:
git remote add origin https://github.com/<USERNAME>/<REPO_NAME>.git

# Đẩy code lên GitHub
git push -u origin main
```

### Bước 3: Bật trang web online miễn phí (GitHub Pages)
1. Trên trang Repository GitHub của bạn, bấm vào tab **Settings** (Cài đặt).
2. Ở thanh bên trái, chọn mục **Pages**.
3. Tại phần **Build and deployment** $\rightarrow$ **Branch**:
   * Chọn nhánh: `main`
   * Chọn thư mục: `/ (root)`
   * Bấm **Save**.
4. Chờ 1 - 2 phút, GitHub sẽ cấp cho bạn một đường link web miễn phí có dạng:
   `https://<USERNAME>.github.io/<REPO_NAME>/`
   *(Bạn có thể mở link này trên điện thoại hoặc chia sẻ cho mọi người học cùng).*
