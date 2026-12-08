# Báo cáo kiểm tra dữ liệu web so với file PDF gốc

Ngày kiểm tra: 08/12/2026

> **Cập nhật 08/12/2026: đã sửa toàn bộ các lỗi bên dưới** bằng `scripts/fix_data_from_pdf.py`, rồi chạy lại phần đối chiếu.
> - Kanji Dũng Mori dựng lại từ PDF: 393 chữ (có 復, 乳), 1211 từ ví dụ; bỏ "nghĩa" và "Kun" tự chế, thẻ chỉ còn Âm Hán Việt + từ ghép. Câu hỏi trắc nghiệm chữ đơn hỏi Âm Hán Việt.
> - Từ vựng Dũng Mori: 845 mục (thêm 14 từ bị mất), bỏ chữ rác, sửa cách đọc; bổ sung cách đọc cho 15 từ sách không in furigana; 望む sửa thành "Mong muốn, hy vọng".
> - Ngữ pháp Dũng Mori: viết lại cấu trúc + nghĩa của 128 mẫu theo ảnh trang sách; sửa 7 câu dịch. Hai mẫu Vていく / Vてくる sách không ghi nghĩa nên ghi chú "theo câu ví dụ".
> - Từ vựng Trung Cấp: 420 mục, sửa 16 nghĩa, thêm lại ～のだ và 通信販売.


Cách kiểm tra: đọc lại từng file PDF theo **vị trí chữ trên trang** (cột, dòng, cỡ chữ), so từng mục với `data.json`. Những chỗ nghi ngờ được mở ảnh trang PDF để xem tận mắt.

## Tổng quan

| Phần | Số mục (PDF / Web) | Tình trạng |
|---|---|---|
| Trung Cấp – Hán tự | 169 / 169 chữ, 393 từ | Đúng (mới thêm hôm nay) |
| Trung Cấp – Ngữ pháp | 59 / 59 | Cấu trúc và nghĩa đúng 100% |
| Trung Cấp – Từ vựng | 420 / 418 | **18 lỗi** (mất 2 từ, 16 nghĩa sai) |
| Dũng Mori – Hán tự | 393 / 391 | **Mất 2 chữ, ~45 lỗi từ ví dụ, 1 lỗi hệ thống** |
| Dũng Mori – Từ vựng | ~845 / 831 | **Mất 14 từ, ~45 lỗi nghĩa / cách đọc** |
| Dũng Mori – Ngữ pháp | 128 / 128 | **Cột cấu trúc và nghĩa bị trộn ở rất nhiều mục** |

---

## 1. Trung Cấp – Từ vựng (file 【DUT】中級へ行こう単語リスト.pdf)

### Mất từ (2)
| Từ | Cách đọc | Nghĩa đúng (PDF) | Chuyện gì xảy ra |
|---|---|---|---|
| ～のだ | ～のだ | dạng thường của「～んです」(mang nghĩa giải thích) | Nghĩa bị dính vào リサイクル運動 |
| 通信販売 | つうしんはんばい | bán hàng qua (mạng / bưu điện / điện thoại / internet), bán hàng từ xa | Nghĩa bị dính vào 教授 |

### Nghĩa bị dính sang từ khác (6)
| Từ | Web đang ghi | Đúng (PDF) |
|---|---|---|
| リサイクル運動 | phong trào vận động tái chế của「～んです」(mang dạng thường nghĩa giải thích) | phong trào vận động tái chế |
| 教授 | giáo sư bán hàng qua (mạng / … | giáo sư |
| リサイクルボックス | thùng đựng rác tái chế những phản ứng, lời nói hoặc cử chỉ dùng để chỉ | thùng đựng rác tái chế |
| あいづち | nhằm thể hiện rằng bạn đang lắng nghe… (mất phần đầu) | dùng để chỉ những phản ứng, lời nói hoặc cử chỉ nhằm thể hiện rằng bạn đang lắng nghe người khác nói trong hội thoại |
| 黙る | im lặng nói đệm [aizuchi] (nói những từ đệm khi ai đó | im lặng |
| あいづちを打つ | đang nói thể hiện sự chú ý… (mất phần đầu) | nói đệm [aizuchi] (nói những từ đệm khi ai đó đang nói thể hiện sự chú ý lắng nghe của người nghe) |

### Nghĩa bị đảo thứ tự chữ (10)
| Từ | Web đang ghi | Đúng (PDF) |
|---|---|---|
| 一気に | hơi đột biến, một lần, một | đột biến, một lần, một hơi |
| ～市 | ～ thành phố | thành phố ～ |
| 天丼 | Tendon（cơm Tempura） cơm phủ tôm | cơm Tendon（cơm phủ tôm Tempura） |
| カツ丼 | Katsudon（cơm xù） cơm phủ thịt lợn chiên | cơm Katsudon（cơm phủ thịt lợn chiên xù） |
| ～時がある | ～, có lúc có khi ~ | có lúc ～, có khi ~ |
| 違和感 | thường / không ổn / lạ lạ) cảm giác (khác | cảm giác (khác thường / không ổn / lạ lạ) |
| 看護婦 | viên（nữ） y tá, điều dưỡng | y tá, điều dưỡng viên（nữ） |
| 〜のような形 | như ~ hình dạng giống | hình dạng giống như ~ |
| 丁寧に | sự cẩn thận, kỹ càng, lịch | cẩn thận, kỹ càng, lịch sự |
| 模範的な | gương mẫu), chuẩn mực mang tính (kiểu mẫu / | mang tính (kiểu mẫu / gương mẫu), chuẩn mực |

Cách đọc: tất cả đều đúng.

---

## 2. Trung Cấp – Ngữ pháp (file nguphap.pdf)

- 59/59 cấu trúc và nghĩa **khớp hoàn toàn** với PDF.
- Lưu ý: PDF này **không có câu ví dụ**. Câu ví dụ trên web là do script cũ tự viết thêm, không phải từ sách. Phần lớn ổn; có câu dịch hơi lủng củng (vd. 「5個も食べた」→ "ăn một lúc những tận 5 cái").

---

## 3. Trung Cấp – Hán tự (file kanji chukyu.pdf)

169 chữ, 393 từ, nghĩa, cách đọc, âm On/Kun đều khớp PDF. 7 mục có nghĩa dài 2 dòng đã được nối lại đúng.

---

## 4. Dũng Mori – Hán tự (trang 4–28 file DUNGMORI)

### 4.1 Lỗi hệ thống (ảnh hưởng gần như mọi thẻ)
PDF Dũng Mori **chỉ có chữ Hán + âm Hán Việt + từ ví dụ**, không có "nghĩa của chữ" và không có âm On/Kun. Script cũ đã tự chế:
- **"Ý nghĩa" của chữ = nghĩa của từ ví dụ đầu tiên** (368/391 chữ). Ví dụ: 意 → "chú ý", 億 → "100 triệu yên".
- **"Kun" = cách đọc của các từ ví dụ** (390/391 chữ). Ví dụ: 意 có Kun "ちゅうい, いみ, けつい" (thật ra là cách đọc của 注意, 意味, 決意).
- Bản giao diện mình sửa sáng nay có ghi nhãn "Kun" rõ ràng nên lỗi này càng dễ gây hiểu nhầm.

### 4.2 Mất chữ Hán (2)
| Chữ | Chuyện gì xảy ra |
|---|---|
| 復 (PHỤC) | 3 từ 往復, 回復, 復習 bị gộp vào chữ 均 |
| 乳 (NHŨ) | 2 từ 乳歯, 乳しぼり bị gộp vào chữ 板 |

### 4.3 Mất từ ví dụ (2)
- 求: thiếu 追求する (ついきゅうする) – mưu cầu
- 河: thiếu 河口 (かこう) – cửa sông

### 4.4 Nghĩa từ ví dụ bị cắt cụt, mất dòng thứ 2 (24)
| Chữ | Từ | Web | Đúng (PDF) |
|---|---|---|---|
| 球 | 球技 | các môn thể thao | các môn thể thao liên quan đến bóng |
| 仕 | 仕方がない | không còn cách | không còn cách nào khác |
| 横 | 横断歩道 | đường cho người | đường cho người đi bộ |
| 平 | 平社員 | nhân viên bình | nhân viên bình thường |
| 回 | 回る | đi quanh, | đi quanh, xoay quanh |
| 常 | 常識 | kiến thức thông | kiến thức thông thường |
| 営 | 営業所 | văn phòng | văn phòng kinh doanh |
| 芸 | 伝統芸能 | nghệ thuật | nghệ thuật truyền thống |
| 賞 | 受賞者 | người được nhận | người được nhận phần thưởng |
| 貸 | 貸し借り | việc cho vay | việc cho vay nhận tiền |
| 路 | 進路 | định hướng nghề | định hướng nghề nghiệp |
| 神 | 神経質な | nhạy cảm, | nhạy cảm, dễ tổn thương |
| 深 | 深まる | sâu sắc hơn, | sâu sắc hơn, tăng thêm |
| 差 | 時差がある | chênh lệch | chênh lệch múi giờ |
| 断 | 横断歩道 | vạch đi bộ cho | vạch đi bộ cho người qua đường |
| 未 | 未成年 | chưa đủ tuổi | chưa đủ tuổi thành niên |
| 末 | 年末年始 | cuối năm cũ | cuối năm cũ đầu năm mới |
| 者 | 人気者 | những người | những người được yêu thích |
| 含 | 含む | bao gồm, | bao gồm, chứa đựng |
| 卒 | 脳卒中 | tai biến mạch | tai biến mạch máu não |
| 等 | 平等 | bình đẳng, | bình đẳng, đồng đều |
| 飛 | 飛ばす | phi, nhảy qua, | phi, nhảy qua, bỏ qua |
| 厳 | 厳重な | nghiêm ngặt, | nghiêm ngặt, gắt gao |
| 在 | 大学在学中 | đang học | đang học Đại học |

### 4.5 Từ ví dụ bị hỏng vì dính furigana (8)
| Web đang ghi (từ / cách đọc / nghĩa) | Đúng |
|---|---|
| 恩おん し師 / おん し | 恩師 / おんし / ân sư |
| 布ふ とん団 / ふ とん | 布団 / ふとん / chăn |
| 仏ぶっ きょう教 / ぶっ きょう | 仏教 / ぶっきょう / Phật giáo |
| 大だい ぶつ仏 / だい ぶつ | 大仏 / だいぶつ / bức tượng Phật lớn |
| 成せい長 / 成せいちょう | 成長 / せいちょう / trưởng thành |
| 例年通 / れいねんどお / "り như mọi năm" | 例年通り / れいねんどおり / như mọi năm |
| 評 / ひょうか | 評価 / ひょうか / đánh giá |
| 築 / ちく / "～年 xây được ~ năm" | 築～年 / ちく～ねん / xây được ~ năm |

### 4.6 Cách đọc thiếu chữ (11)
| Từ | Web | Đúng |
|---|---|---|
| 腹が立つ | はら | はらがたつ |
| 手を貸す | かす | てをかす |
| 手編み | あみ | てあみ |
| 探し物 | さが | さがしもの |
| 木の板 | いた | きのいた |
| 末っ子 | すえ | すえっこ |
| 月が満ちる | みちる | つきがみちる |
| 骨が折れる | おれる | ほねがおれる |
| 胸が苦しい | くるしい | むねがくるしい |
| 飛び出し | と | とびだし |
| 目に留まり | とまり | めにとまり |

Âm Hán Việt: cả 391 chữ đều đúng.

---

## 5. Dũng Mori – Từ vựng (trang 30–44)

### 5.1 Mất từ (14)
| Từ | Nghĩa (PDF) |
|---|---|
| ごちそうする・ごちそう | Chiêu đãi / tiệc |
| おしゃべり | Nói chuyện riêng |
| びしょびしょ | Ướt sũng |
| めちゃめちゃ | Bừa bộn, lộn xộn |
| めちゃくちゃ | Rối tung rối mù, tan nát |
| ぐちゃぐちゃ | Bừa bộn, bừa bãi, lộn xộn |
| うらやましい | Ghen tỵ (mong muốn được như người ta) |
| もったいない | Lãng phí |
| どうしても | Dù thế nào |
| 少なくとも | Ít nhất, tối thiểu |
| インターネット | Internet |
| スケジュール | Lịch trình, kế hoạch |
| ファストフード | Đồ ăn nhanh |
| パンフレット | Pamphlet, cuốn sách nhỏ quảng cáo |

### 5.2 Nghĩa dính rác (câu bài tập, đáp án 1–4, nhãn từ loại) (13)
助ける ("…動詞"), 間違う (dính giải thích 代える/替える/換える của mục khác), 差す (dính đáp án "1．飛ばさず 2．散らさず…"), 理解 ("…動名詞"), 性格 (dính câu "Hãy làm việc mà không bị phân tâm nào! 名詞"), 終わり (dính cả câu bài tập + 4 đáp án), 満足な ("…擬音語 - 擬態語 な形容詞"), 我慢強い (dính 4 đáp án), 次々に (dính câu dịch bài tập), しばらく (dính đáp án), 直接 (dính đáp án + câu dịch), ペンキ (dính đáp án + câu dịch), 思い出す (dính furigana rác "・思 おも い出 で").

### 5.3 Mục bị vỡ hoặc gộp sai
- 間に合わせる: chữ thành "間に合", nghĩa thành "わせるLàm cho kịp giờ".
- 超える・越える: chữ thành "超える越える・超え（定員、能力、予想", nghĩa lẫn furigana.
- 生む・産む: cách đọc "ううむ", nghĩa có "・産む … ・生む …" lộn xộn.
- 交じる/混じる, 交ざる/混ざる, 交ぜる/混ぜる, 解ける/溶ける, 解く・溶く/溶かす, 済ます/済ませる: hai chữ dính liền không có dấu ngăn (vd. "交じる混じる"), cách đọc bị lặp ("まじるまじる").
- 変わる・代える và 返す・換える: mất phần ": thay thế" và ": trao đổi A với B" (phần này lại chạy sang 間違う).

### 5.4 Cách đọc thiếu chữ (17)
| Từ | Web | Đúng |
|---|---|---|
| 付き合う | つあう | つきあう |
| 間に合う | まあう | まにあう |
| すれ違う | ちがう | すれちがう |
| 繰り返す | くかえす | くりかえす |
| やり取り | とり | やりとり |
| お礼 | れい | おれい |
| 締め切り | しきり | しめきり |
| 知り合い | しあい | しりあい |
| 思い出 | おもで | おもいで |
| 思い出す | おもだす | おもいだす |
| お詫び | わび | おわび |
| やる気 | き | やるき |
| 蒸し暑い | むあつい | むしあつい |
| 当たり前 | あまえ | あたりまえ |
| いつの間にか | まにか | いつのまにか |
| 固い・硬い | かたかたい | かたい |
| 代わる・替わる・換わる | かかかわる | かわる |

### 5.5 Không có cách đọc (15) – do PDF không in furigana
見かける, 行う, 暮らす, 巻く, 守る, 信じる, 通じる, 飽きる, 眠る, 祈る, 祝う, 感じる, 明ける, 差す, 浅い → web đang để cách đọc = chính chữ Hán. Có thể bổ sung tay.

### 5.6 Lỗi có sẵn trong PDF gốc
- 望む: PDF in nghĩa là "Sức khỏe" (sai). Đúng phải là "mong muốn, hy vọng".

---

## 6. Dũng Mori – Ngữ pháp (trang 46–58)

- Đủ 128 mục, đúng thứ tự. **Câu ví dụ tiếng Nhật và câu dịch đều lấy đúng từ PDF.**
- Lỗi chính: PDF trình bày công thức nhiều dòng, nhiều cột. Script cũ cắt rời nên:
  - **Tiêu đề cấu trúc bị vỡ (~33 mục)**: chỉ còn "＋", "＋ ＋", "＋ ）", "いく", "くる"… Ví dụ: Ngày 2 #10 "＋ ＋" (thật ra là ～てもいい / ～なくてもいい), Ngày 6 #3 "＋" (うえ(に)), Ngày 6 #7 "＋" (かわりに), Ngày 8 #1 "＋" (かと思った), Ngày 8 #9 "＋" (のに対して), Ngày 10 #2 "＋ ＋" (まで/までして), Ngày 12 #1 "＋" (に違いない), Ngày 12 #3 "＋" (はずがない), Ngày 7 #8 "いく" / #9 "くる" (Vていく / Vてくる).
  - **Phần công thức chạy sang ô "Nghĩa" (~80 mục)**: vd. "がち" có nghĩa "N / Ｖます ＋ Thường, hay…".
  - **Dính chữ của mục bên cạnh**: "Ｖます＋あげる **かけだ**", "しかない **ためだ**", "だらけ **ばかり**", "**というと** ＋ なら", và mục ものだから bị đặt tên là "**べきだ**" (Ngày 12).
  - **Câu dịch lẫn chữ Nhật (7 mục)**: ～きる ("みの間に、N2 までの単 Trong khoảng…"), ～てもいい, なければならない, なんか/なんて, に関して, わけだ, はずがない.

---

## Hướng sửa đề xuất

1. Viết lại script trích dữ liệu cho cả 3 phần Dũng Mori và phần Từ vựng Trung Cấp theo kiểu đọc **vị trí chữ trên trang** (giống cách đã làm cho Kanji Trung Cấp), thay cho kiểu đọc từng dòng chữ như script cũ.
2. Kanji Dũng Mori: bỏ "Ý nghĩa" và "Kun" tự chế; mặt sau chỉ hiện **Âm Hán Việt + các từ ví dụ** (đúng như sách).
3. Ngữ pháp Dũng Mori: viết lại tiêu đề cấu trúc cho gọn (vd. "Vます ＋ がち"), tách phần công thức khỏi nghĩa.
4. Bổ sung tay cách đọc cho 15 từ PDF không có furigana, và sửa 望む thành "mong muốn, hy vọng".
5. Chạy lại phần so sánh này để xác nhận còn 0 lỗi rồi mới commit.
