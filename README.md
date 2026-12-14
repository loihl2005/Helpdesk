# Helpdesk Agent Tối Thiểu — Shop Bán Hàng (Lab Buổi 1)

Dự án xây dựng **Helpdesk Agent** hỗ trợ chăm sóc khách hàng tự động cho một **cửa hàng bán lẻ trực tuyến (Shop bán hàng)**, sử dụng Python, Pydantic và mô hình LLM qua API FIT-HCMUS (`Qwen-27B`).

## Doanh nghiệp hư cấu: NovaShop (Cửa hàng bán lẻ trực tuyến)

NovaShop là cửa hàng bán lẻ trực tuyến chuyên kinh doanh các mặt hàng thời trang, phụ kiện và đồ gia dụng tiện ích.

### 5 loại yêu cầu khách hàng thường gửi

1. **Tra cứu đơn hàng (`check_order`)**: Khách hàng hỏi tình trạng xử lý, vận chuyển hoặc chi tiết đơn hàng thông qua mã đơn hàng (`order_id`) hoặc số điện thoại (`phone`).
   - *Ví dụ*: "Kiểm tra giúp mình đơn hàng DH1024 giao tới đâu rồi ạ?", "Đơn của số 0901234567 đã ship chưa shop?"
2. **Hỏi tồn kho & đơn giá sản phẩm (`check_inventory`)**: Khách hàng hỏi sản phẩm còn hàng hay không, số lượng tồn, giá bán, màu sắc hoặc kích cỡ.
   - *Ví dụ*: "Áo thun basic màu trắng size L còn hàng không shop, giá bao nhiêu?"
3. **Hỏi voucher & chương trình khuyến mãi (`promotion_voucher`)**: Khách hàng hỏi về mã giảm giá, điều kiện áp dụng voucher, freeship hoặc ưu đãi đang diễn ra.
   - *Ví dụ*: "Shop có voucher giảm giá nào cho đơn từ 300k không?", "Chương trình sale cuối tuần áp dụng đến khi nào?"
4. **Hỗ trợ đổi trả & bảo hành (`return_warranty`)**: Khách hàng yêu cầu đổi size, đổi sản phẩm lỗi, hoàn tiền hoặc hỏi chính sách bảo hành.
   - *Ví dụ*: "Mình nhận nhầm size M muốn đổi sang size L thì thủ tục sao ạ?"
5. **Tư vấn giao hàng & thanh toán (`shipping_payment`)**: Khách hàng hỏi phí vận chuyển, thời gian giao dự kiến hoặc các phương thức thanh toán (COD, chuyển khoản, ví điện tử).
   - *Ví dụ*: "Giao nội thành TP.HCM mất mấy ngày và có hỗ trợ thanh toán khi nhận hàng không?"

## Cấu trúc tính năng (Lab Buổi 1)

- **Tính năng 1**: Schema Pydantic phân loại ý định (`intent`, `order_id`, `phone`)
- **Tính năng 2**: 2 Tool đọc dữ liệu giả JSON (tra đơn hàng, tra tồn kho)
- **Tính năng 3**: Vòng lặp agent có ngân sách bước (`step budget`) và bộ phát hiện lặp (`loop detector`)
- **Kiểm thử**: Chạy 3 câu hỏi mẫu và lưu kết quả vào `runs/buoi1.txt`

## Hướng dẫn chạy

1. Tạo môi trường ảo và cài đặt thư viện (`openai`, `pydantic`, `python-dotenv`):
   ```bash
   python -m venv .venv
   pip install openai pydantic python-dotenv
   ```
2. Tạo file `.env` ở thư mục gốc với biến môi trường:
   ```env
   FITAI_API_KEY=<your_api_key>
   ```
3. Chạy kiểm thử từng phần hoặc toàn bộ 3 câu hỏi mẫu:
   ```bash
   python -m agent.intent_classifier
   python -m agent.tools
   python run_buoi1.py
   ```
   Kết quả chạy mẫu được lưu tại [`runs/buoi1.txt`](runs/buoi1.txt).
