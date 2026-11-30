# Production Bible — Phase 3.A

Trạng thái: LOCKED — nguồn và sai khác đã phê duyệt; CI Ubuntu/Windows PASS; UAT 12/12 tại 64bdc1f.

## Quy chuẩn
11 tập × 180 giây, kết thúc hạnh phúc, AI Hybrid, cinematic live-action, 1080 × 1920. 24 FPS theo Phase 2; 48 kHz đề xuất. 198 cảnh dự kiến theo Phase 1; shot chi tiết ở Phase 3.D.

## Nguồn và quyền ưu tiên
Kịch bản Phase 1 đã duyệt > Bible Phase 2 > MASTER > ảnh bổ trợ. Đã xác minh SHA-256 nguồn gốc và khôi phục bản CRLF chính xác; kiểm tra bằng tests/test_source_integrity.py. Episode Registry, Prop Registry và các trường approved_source_text liên kết nội dung nguồn. Sai khác đã duyệt: 30 mã trang phục thay vì 32; GH-03, VK-02, VK-03; LOC-04, LOC-11, LOC-12; ảnh đạo cụ chưa xác minh. Không tự sửa ảnh hoặc cốt truyện. Không suy diễn tình tiết. Registry dùng tên tệp thực tế, không đổi tên tài nguyên.

## Quy trình
Screenplay → scene → shot → prompt → voice timing → QA. Mỗi scene ghi location, cast, wardrobe, thời gian, đạo cụ, cảm xúc. Mỗi shot ghi duration_ms, camera, action, dialogue IDs, asset IDs, state_in/out, warning review. Timeline dùng ms nguyên, không chồng lấn, tổng 180000 ms.

## Continuity
Áp dụng continuity-rules.json; kiểm tra MASTER trước mọi ảnh bổ trợ. Không dùng crop để giả định góc 3D mới. Không dùng biến thể màu như mô phỏng vật lý. Các cảnh báo nguồn được lưu trong registry; thiếu cảnh báo chi tiết không đồng nghĩa PASS.

## Gate
Không tạo ảnh, video, voice trong 3.A. Không chuyển 3.B trước khi PR #3 được merge và người dùng phê duyệt phạm vi Phase 3.B.

## Quyết định đã phê duyệt ngày 2026-11-30
- WARN-01: Dùng 30 mã trang phục được liệt kê.
- WARN-02: GH-03 ưu tiên ảnh đã duyệt.
- WARN-03: VK-02 ưu tiên ảnh đã duyệt.
- WARN-04: VK-03 ưu tiên ảnh đã duyệt.
- WARN-05: LOC-04 phân biệt hai phòng bằng bố cục và continuity.
- WARN-06: LOC-11 sử dụng lễ đường trong nhà đã duyệt.
- WARN-07: LOC-12 giữ MASTER, hạn chế chi tiết không phù hợp studio nội thất.
- WARN-08: Giữ 10 hồ sơ đạo cụ; hoàn thiện ảnh tham chiếu khi cần ở phase sau.
