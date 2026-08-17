# TTDT - Thanh toán điện tử

Bài tập môn Thanh toán điện tử.

**Đề bài:** Tìm hiểu và so sánh hệ thống thanh toán của một trong các doanh nghiệp lớn hiện tại của Việt Nam (Vietjet, Thegioididong, CoopMart, An Phước, Go...). Gợi ý: thu thập thông tin, đánh giá lợi ích (cho khách hàng và doanh nghiệp), nhận diện các rủi ro.

## Nội dung thư mục

| File | Mô tả |
| --- | --- |
| `thanh-toan-dien-tu-so-sanh.pdf` | Bài nộp bản PDF, 25 trang, khổ A4 |
| `thanh-toan-dien-tu-so-sanh.docx` | Bài nộp bản Word, cùng nội dung với bản PDF |
| `thanh-toan-dien-tu-so-sanh.md` | File nguồn Markdown của bài nộp |
| `build_pdf.py` | Script sinh PDF từ file Markdown |
| `build_docx.py` | Script sinh file Word từ file Markdown |

File Markdown là nguồn duy nhất. Khi cần sửa nội dung thì sửa file `.md` rồi chạy lại hai script để bản PDF và bản Word luôn khớp nhau.

## Phạm vi bài làm

Bài chọn so sánh ba doanh nghiệp đại diện cho ba mô hình kinh doanh khác nhau:

- **Vietjet Air**: gần như thuần trực tuyến, có yếu tố quốc tế và đa tiền tệ
- **Thế Giới Di Động**: đa kênh, giá trị đơn hàng cao, mạnh về trả góp
- **Saigon Co.op (Co.opmart)**: chủ yếu tại điểm bán, tần suất cao, giá trị đơn hàng nhỏ

Bố cục gồm 10 phần: mở đầu, bối cảnh thanh toán điện tử Việt Nam, ba phần mô tả từng doanh nghiệp, phần so sánh, đánh giá lợi ích, nhận diện rủi ro kèm ma trận đánh giá và biện pháp kiểm soát, kết luận, tài liệu tham khảo.

## Tạo lại file nộp

```bash
pip install reportlab python-docx
python3 build_pdf.py
python3 build_docx.py
```

Định dạng chung của cả hai bản: khổ A4, lề trái 3cm, lề phải 2cm, lề trên và lề dưới 2,5cm, thân bài cỡ 13pt, tiêu đề in đậm, có đánh số trang.

Bản Word dùng trực tiếp font Times New Roman. Bản PDF dùng font Liberation Serif vì máy dựng file không cài sẵn Times New Roman, trong khi Liberation Serif tương thích chỉ số với Times New Roman và có đủ dấu tiếng Việt nên bố cục hai bản giống nhau.
