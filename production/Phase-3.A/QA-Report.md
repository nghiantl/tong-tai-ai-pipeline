# QA Phase 3.A

- PASS: 8 character packs, 12 location groups; CRC các archive đã đọc.
- PASS: 204 ảnh được đọc, kiểm tra PNG và SHA-256; ID duy nhất.
- PASS: 94 location PNG 1080×1920, 12 MASTER đối chiếu thư viện gốc, 46 thay đổi và 48 giữ nguyên; checksum Final khớp.
- Character MASTER match: 8/8.
- WARNING: 1 phát hiện kỹ thuật nhân vật: ["CHAR-05:expressions/EXP-06-Hanh-phuc.png aspect ratio differs"].
- WARNING: QA hình ảnh không được tái nghiệm thu trực quan toàn bộ; giữ nguyên ghi chú nguồn.
- BLOCKED: nguyên văn Phase 1 và đối chiếu đầy đủ Bible; đường dẫn trên máy người dùng chưa kiểm tra.
- PASS: không sửa tài nguyên nguồn, không tạo ảnh.
- Kết luận: registry kỹ thuật sẵn sàng kiểm tra local; chưa đạt gate khóa nội dung 3.A.

## Phase 3.A.1
- GitHub Actions run 46342221713: 204/204 PASS; Phase 2 directories unchanged.
- Windows UAT: user confirmed 10/10 PASS, 204/204 assets.
- PR #1 merged. Local path blocker resolved.
- Original Phase 1 and complete Phase 2 Bible remain BLOCKED; visual warnings retained.

## Phase 3.A.3
User confirmed dab1bae UAT 10/10: 204 assets, 14 documents, 6 tests, no asset diff. CI 46352416546 success. Source sections linked; original bytes and discrepancy approval pending. New CI/UAT pending.

## Final hotfix
User confirmed 7ee57f0 UAT 10/10; CI run 46369102011 failed because test expected 14 documents rather than 16. Original source SHA-256 verified after CRLF reconstruction; WARN-01–08 approved. Final CI/UAT pending.

## Final acceptance — 2026-11-30
User confirmed UAT 12/12 at 64bdc1f856d25aee95fbdb2e9edfc78d57a55dd2. CI run 46373425295 Ubuntu and Windows completed successfully. Production Lock approved; no asset changes. Final documentation commit requires CI recheck; no automatic merge.
