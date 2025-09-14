# Cách Tạo Phiên Bản Mới Với File Windows EXE

Hướng dẫn này giải thích cách tạo phiên bản mới có file thực thi Windows tự động được tạo ra.

## Tạo Tag và Release Tự Động

Cách đơn giản nhất là tạo một tag mới:

1. Đánh tag cho phiên bản mới từ dòng lệnh:
   ```bash
   git tag v1.0.0
   ```

2. Đẩy tag lên GitHub:
   ```bash
   git push origin v1.0.0
   ```

3. GitHub Action sẽ tự động:
   - Build file thực thi Windows
   - Tạo một release mới
   - Đính kèm file .exe và .zip vào release đó

Sau khi hoàn tất, bạn có thể vào phần "Releases" trên GitHub để tải xuống file .exe.

## Các Bước Diễn Ra

Khi bạn đẩy tag lên, GitHub Action sẽ:
1. Tự động build file Windows EXE có tên `IELTS_Extractor.exe`
2. Tạo file nén ZIP của EXE
3. Tự động tạo một release mới
4. Đính kèm cả file EXE và ZIP vào release

Bạn có thể tải xuống các file này từ trang Releases sau khi workflow hoàn tất.

## Xử Lý Sự Cố

Nếu workflow bị lỗi:
1. Vào tab "Actions" trong repository GitHub của bạn
2. Kiểm tra workflow run bị lỗi
3. Xem log để biết thông báo lỗi

## Đánh Tag Cho Version Mới

Để tạo phiên bản mới:
```bash
# Tạo thay đổi và commit
git add .
git commit -m "Cập nhật tính năng XYZ"

# Đánh tag cho phiên bản mới
git tag v1.0.1

# Đẩy commit và tag lên GitHub
git push origin main
git push origin v1.0.1
```