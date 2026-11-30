# Production Bible — Phase 3.A

Trạng thái: bản bàn giao kỹ thuật, chưa khóa nội dung Phase 1.

## Quy chuẩn
11 tập × 180 giây, kết thúc hạnh phúc, AI Hybrid, cinematic live-action, 1080 × 1920. 24 fps và 48 kHz là mặc định đề xuất, kiểm chứng ở Phase 4. Shot trung bình 6 giây, không bắt buộc.

## Nguồn và quyền ưu tiên
Kịch bản Phase 1 đã duyệt > Bible Phase 2 > MASTER > ảnh bổ trợ. Chưa truy xuất được nguyên văn Phase 1; hồ sơ Bible truy xuất được qua nội dung ảnh và README, không thay thế bản gốc đầy đủ. Không suy diễn tình tiết. Registry dùng tên tệp thực tế, không đổi tên tài nguyên.

## Quy trình
Screenplay → scene → shot → prompt → voice timing → QA. Mỗi scene ghi location, cast, wardrobe, thời gian, đạo cụ, cảm xúc. Mỗi shot ghi duration_ms, camera, action, dialogue IDs, asset IDs, state_in/out, warning review. Timeline dùng ms nguyên, không chồng lấn, tổng 180000 ms.

## Continuity
Áp dụng continuity-rules.json; kiểm tra MASTER trước mọi ảnh bổ trợ. Không dùng crop để giả định góc 3D mới. Không dùng biến thể màu như mô phỏng vật lý. Các cảnh báo nguồn được lưu trong registry; thiếu cảnh báo chi tiết không đồng nghĩa PASS.

## Gate
Không tạo ảnh, video, voice trong 3.A. Không chuyển 3.B trước khi đối chiếu nguyên văn Phase 1 và người dùng phê duyệt.
