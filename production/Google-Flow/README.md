# Pilot V2 — Cuộc gặp gỡ định mệnh
**FLOW-01 / FLOW-02 / FLOW-03 | Bắt đầu ngay — 4 clip, mục tiêu 26 giây**
 
Đây là bản cắt thử diễn xuất từ EP01-SC06–09 (50–90 giây trong kịch bản gốc), giữ nguyên 4 câu thoại. Không thay đổi timeline, ảnh, kịch bản hay pipeline đã khóa. Chưa tạo video hoặc tiêu tín dụng. Mục tiêu là kiểm chứng chuyển động người thật, không làm slideshow.

## 1. Chuẩn bị (FLOW-01)
- Giải nén ZIP, mở `references/upload/`: AN.png (Hà An Nhiên, AN-01), MP.png (Minh Phong, MP-01), LOC.png (sảnh khách sạn LOC-07). Ba ảnh gốc đã đăng ký; không tạo ảnh mới.
- Hai ảnh MASTER trong `references/identity-check-only/` chỉ để đối chiếu gương mặt sau khi tạo, KHÔNG tải cùng ba ảnh chính (tránh đổi trang phục).
- 204 ảnh vẫn bảo lưu tại kho nguồn; chọn đúng 5 ảnh trong số đó cho pilot. Không cần tải toàn bộ 204 ảnh lên Flow.
- Dùng laptop/desktop, đăng nhập tài khoản có gói tín dụng của bạn. Tạo project tên EP01-Pilot-V2 tại https://flow.google.com .
- Trước mỗi lần tạo: xem số dư, tín dụng đã dùng tháng, và giá hiển thị. Không mua thêm, không bấm nếu không biết giá hoặc hết ngân sách.

## 2. Tạo 4 video (FLOW-02)
1. Trong project, chọn chế độ Video, model Veo 3.1 Lite, Ingredients (ảnh tham chiếu), 9:16, 8 giây, 720p, số kết quả **1**. Tên nút có thể khác theo tài khoản. Nếu Lite/Ingredients không có trên tài khoản, không tự đổi model hoặc tạo lô: xem mục retry.
2. Gắn 3 ảnh AN, MP, LOC cùng thứ tự mỗi shot. Dán toàn bộ nội dung `prompts/P02-S01.txt` vào ô prompt. Nếu giao diện dùng chip ảnh, gắn đúng tên/ảnh tương ứng, không chỉ dán tên file. Google có thể không giữ nguyên diễn xuất hoặc tiếng Việt; phải xem/nghe từng clip.
3. Kiểm tra giá và bấm Generate đúng một lần. Xem clip có cả âm thanh, hành động đưa khăn, môi nói khớp, mặt đúng; không chọn clip chỉ có zoom. Ghi vào attempt-log.csv dù đạt hay bỏ, tải clip đạt về giữ nguyên file gốc, lưu tên P02-S01-t01.mp4.
4. Lặp lại bước 2–3 với P02-S02, P02-S03, P02-S04. Luôn giữ 3 ảnh và hướng nhìn như trước; so sánh khung cuối/đầu với clip trước. Không dùng hiệu ứng morph/dissolve để che lỗi. Chỉ thay ảnh tham chiếu hoặc dùng Frames nếu thật sự cần và sau khi xác nhận mô hình hỗ trợ, giá và sự nhất quán; không tạo thêm ảnh trả phí.

| Shot | Hành động chính | Lời thoại đúng nguyên văn | Mục tiêu cắt |
|---|---|---|---|
| S01 | An Nhiên đưa khăn, Minh Phong nhìn vết cà phê | Xin lỗi anh! Tôi không cố ý. | 6s |
| S02 | Minh Phong ra hiệu từ chối và chất vấn | Cô định giải quyết chuyện này thế nào? | 6s |
| S03 | An Nhiên hạ khăn, ôm hồ sơ, ngẩng cằm | Tôi sẽ chịu trách nhiệm. Nhưng anh không cần nhìn tôi như thế. | 8s |
| S04 | Góc qua vai, Minh Phong im lặng, phản ứng | Tôi đã xin lỗi. Mong anh tôn trọng tôi. | 6s |

**Âm thanh:** Ưu tiên thoại native của clip, nghe chính xác từng chữ, không giọng người khác, không phụ đề sinh tự động. S01–03 phải thấy đúng miệng của người nói và khớp âm tiết; S04 chủ ý thoại ngoài khung và môi Minh Phong đóng. Giữ cùng chất giọng nữ giữa S01/S03/S04. Nếu model không sinh âm thanh tiếng Việt phù hợp, thử lại shot đó bằng prompt nhỏ gọn hơn (giữ nguyên câu thoại và chỉ dẫn người nói) hoặc model hỗ trợ audio khác đã xác nhận trong ngân sách. Nếu vẫn lỗi, giữ clip có chuyển động tốt để xử lý bằng VieNeu/khẩu hình ở hậu kỳ, nhưng đánh dấu **chưa đạt UAT**; không gọi lồng tiếng đơn thuần là lip sync đạt.

## 3. Ngân sách cứng
Mức tham khảo được kiểm tra ngày 06/12/2026: Veo 3.1 Lite 10 credit/clip đối với gói không Ultra; Omni Flash 1.2 720p 3 credit/giây tới 10s (8s = 24). Giá hiển thị tài khoản là căn cứ cuối cùng và có thể thay đổi. Google đang thay đổi model; không dựa vào Fast/Quality cũ. Không mặc định mọi model có đầy đủ audio/Ingredients tại mọi khu vực.
- Vòng 1: 4 × 10 = 40 (nếu 10/clip). Nếu đổi giá, tính lại trước khi tạo.
- Chỉ retry shot lỗi: thêm tối đa 8 lượt Lite nếu chỉ dùng Lite (120 tổng), hoặc ví dụ 3 Lite + 2 Omni 8s 720p = thêm 78, tổng 118.
- Không cộng hai phương án retry, không dùng hết tín dụng chỉ vì còn dư. Không Generate x2/x4. Tính cả clip bỏ, lỗi bị tính phí, thao tác tạo mới khác (nếu có).
- Trần tuyệt đối: giá lượt kế tiếp ≤ min(120 − đã tiêu cho Pilot, 1000 − đã tiêu trong tháng hiện tại, số dư khả dụng). Nếu giá không biết hoặc điều kiện sai, DỪNG. Không top-up. Lưu số phí thực sau mỗi lượt; nếu khác giá dự kiến, cập nhật sổ trước lượt sau.
- Nếu tài khoản không có Lite hoặc có lỗi audio, ưu tiên một lần thử Omni Flash 1.2 (Video, Ingredients, 9:16, 8s, 720p, 1 output) nếu tính năng khả dụng. 4 lượt Omni theo giá tham khảo = 96; chỉ còn 24 cho phát sinh nếu ngân sách tháng cho phép.

## 4. Dựng và kiểm thử (FLOW-03)
- Chỉ dùng 4 clip đã kiểm tra. Đưa chúng theo S01→S02→S03→S04 vào Scene Builder/timeline nếu có; trim bằng kéo đầu/cuối từng clip. Nếu Scene Builder không xuất được bản nối, tải cả bốn file về để dựng bằng editor ngoài hoặc gửi chúng để ghép, không cần tạo lại.
- Dự kiến S01 6s, S02 6s, S03 8s, S04 6s = 26s. Trim theo thoại thật, giữ trọn từ đầu tới cuối; bỏ khoảng trống thừa, giữ nhịp phản ứng. Không cắt theo mốc cứng nếu làm mất chữ. Kết quả 20–30s; nếu 4 câu không vừa, đánh dấu fail và chọn take khác.
- Hard cut khi nhân vật ngẩng mắt/chuyển chú ý hoặc hết câu; không dùng transition ảo. Duy trì âm sảnh nền nhẹ, nối audio bằng fade rất ngắn ở khoảng im lặng (không đè lời); nhạc tiết chế optional ở hậu kỳ từ tài nguyên đã có quyền. Không bật nhạc lấn thoại.
- Export MP4 dọc 9:16, tối thiểu 720p từ nguồn nếu khả dụng, đặt tên EP01-Pilot-V2.mp4. Giữ nguyên 4 clip nguồn, attempt-log.csv và edit-list.csv.

**Checklist đạt để nghiệm thu**
- [ ] 20–30s, bốn câu thoại đúng nguyên văn, rõ ràng, không thêm câu lạ.
- [ ] S01–03 thấy người nói với khẩu hình khớp; S04 người nghe không mấp máy môi; cùng chất giọng nữ.
- [ ] Nhân vật thực sự diễn: đưa khăn, từ chối, hạ tay/ôm hồ sơ, nâng cằm, phản ứng ánh mắt; không chỉ zoom ảnh.
- [ ] Không méo mặt/tay, không đổi tính danh, áo, đạo cụ, vị trí vết cà phê; cùng hướng nhìn và bối cảnh.
- [ ] Chuyển cảnh không giật, âm lượng thoại nhất quán, không mất chữ, không lỗi âm thanh.
- [ ] Tổng tín dụng Pilot ≤120, tháng ≤1000, không top-up. Log đầy đủ, video xem được.
 
Nếu chưa đạt, retry shot lỗi trong phần ngân sách còn lại hoặc dừng gửi clip tốt cùng log để quyết định hậu kỳ. Không merge PR hay triển khai toàn bộ series trước UAT Pilot.

## Tái tạo ZIP từ repo (không gọi API trả phí)
`python production/Google-Flow/prepare_pilot.py --out EP01-Pilot-V2-Google-Flow.zip`
Nếu ảnh gốc ở thư mục khác: thêm `--reference-dir /path/to/five-original-pngs` (tên AN.png, MP.png, LOC.png, AN-MASTER.png, MP-MASTER.png).
Kiểm tra trước lượt tạo: `python production/Google-Flow/prepare_pilot.py --budget 40 40 960 24` (pilot đã dùng, tháng đã dùng gồm pilot trong tháng, số dư, giá lượt kế tiếp).
Mở các prompt .txt trong ZIP để copy, không cần chạy Python nếu đã nhận ZIP.

## Tài liệu Google chính thức
- Tạo video: https://support.google.com/flow/answer/16353334
- Khả năng từng model: https://support.google.com/flow/answer/16352836
- Tín dụng: https://support.google.com/flow/answer/16526234
- Scene Builder: https://support.google.com/labs/answer/16935718?co=GENIE.Platform%3DDesktop
