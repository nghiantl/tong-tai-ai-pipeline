# EP01 — Cuộc Gặp Gỡ Định Mệnh | FLOW-04
## Sản xuất đúng 180s
- 18 cảnh khóa, 16 câu thoại, 36 shot (32 mới + 4 clip Pilot đã cung cấp).
- Tất cả shot có diễn xuất thật; không dùng pan/zoom ảnh tĩnh.
- production-plan.json: lịch dựng và ảnh cần gắn, mốc 10s/cảnh; mỗi shot tạo 8s, chỉ giữ đúng khoảng thời gian dự kiến. Mốc câu thoại gốc được lưu để đối chiếu; mốc phát âm thực tế phải nghiệm thu. Không cắt mất chữ để ép thời lượng. Điều chỉnh trim/retake nếu không vừa.
- references/: 12 PNG gốc đúng SHA-256; không đổi bộ 204 ảnh. clips-reuse/: 4 take Pilot, đang ở trạng thái PROVISIONAL do khẩu hình/chuyển cảnh tạm ổn.
- prompts/: 32 prompt; mở shot tương ứng và gắn đúng ảnh liệt kê trong JSON. SC14 tách hai góc để không quá 3 ingredients.
- Tạo theo từng nhóm cảnh: SC01–03 bệnh viện, SC04–09 khách sạn, SC10–13 biệt thự, SC14–15 bệnh viện, SC16–18 văn phòng. S01–03 là hook; cảnh cuối giữ đúng lời đề nghị và cắt đen ngay sau câu.
## Google Flow
Mở https://flow.google.com ; chọn Video / Ingredients / Veo 3.1 Lite / 8s / 9:16 / 720p / 1 output nếu tài khoản vẫn hỗ trợ. Giá hiển thị trước Generate là căn cứ. Tải đúng ảnh từ references cho từng shot. Khung cuối shot trước làm tham chiếu bổ trợ khi mô hình/chế độ cho phép, không thay đổi trang phục hay vượt số ingredients. Không tạo ảnh mới. 
1. Tạo shot theo thứ tự trong plan, hoặc theo nhóm bối cảnh. Không tạo lại 4 clip Pilot trừ trường hợp cần.
2. Xem/nghe trước khi chọn take: thoại đúng, giọng nhất quán, khẩu hình, mặt tay, đạo cụ, chuyển động và ánh mắt; shot không thoại phải im lặng.
3. Tải clip được chọn vào clips/ theo ID trong edit-list.csv. Ghi qua thử lại, số tín dụng trước/sau vào attempt-log.csv. Không đổi model, giá hoặc tạo nhiều kết quả tự động. Nếu thoại không đủ thời gian, retake ở ngân sách cho phép. Không hy sinh thoại.
4. Đánh dấu owner_qa=PASS chỉ sau kiểm tra; điều chỉnh trim_in và gain_db. 4 clip Pilot cần xác nhận lần nữa trong mạch tập đầy đủ.
5. Sau khi có tất cả 36 take, chạy python assemble.py để xuất EP01-Final.mp4 hoặc gửi các clip cùng bảng edit-list để dựng. Bản dựng kiểm thử không phải master phát hành khi chưa có UAT.
## Ngân sách
32 × 10 = 320 tín dụng nếu giá Lite vẫn là 10; dự phòng tối đa 320 thêm, 640 dự kiến mới. Trừ mọi lượt Pilot và lượt khác; nếu số dư hoặc phần tháng còn lại ít hơn dự kiến thì kế hoạch giảm theo. Không mua thêm. Tạm dừng nếu giá lượt tiếp vượt min(số dư, 1000 - chi tháng, 640 - chi FLOW-04); 640 là trần kế hoạch mới, không phải ủy quyền vượt ngân sách tháng. Không giả định Pilot đã dùng 40 nếu chưa đối chiếu.
## Hậu kỳ
Lời thoại gốc Flow được giữ; không ép đồng bộ giả. Hai nhân vật Pilot có chất giọng đã được chủ dự án xác nhận. Các giọng mới cần nghe và xác nhận. Có thể dùng VieNeu đã khóa cho xử lý thủ công khi thất bại, nhưng không tự coi lồng tiếng là lip sync đạt.
Không đưa nhạc chưa xác minh quyền sử dụng. Bản dựng mặc định giữ room tone; có thể phối nhạc/âm hiệu từ nguồn được xác nhận quyền và phụ đề theo mốc thoại thực khi đã có UAT.

