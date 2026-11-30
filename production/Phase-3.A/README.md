# Phase 3.A

GitHub main là baseline đã merge; mỗi Phase dùng branch và PR riêng, không tự merge. Từ thư mục gốc chạy:

```powershell
python production/Phase-3.A/validate-assets.py --root .
python production/Phase-3.A/validate-documents.py
```

Không sửa characters/ hoặc locations/. SHA256SUMS.txt kiểm tra byte của tài liệu Phase 3.A; khi sửa tài liệu có chủ đích, chạy validator với --write rồi kiểm tra diff. Không dùng --write để bỏ qua lỗi tài nguyên. Phase 3.B bị khóa cho đến khi đối chiếu bản gốc Phase 1 và Phase 2 và được phê duyệt.
