I. Đề tài và Chức năng Chính
1. Chủ đề
Dự án Xây dựng Ứng dụng Quản lý Lịch trình Cá nhân Tích hợp Tính năng Xử lý Tiếng Việt tập trung vào việc tạo ra một trợ lý quản lý sự kiện hiệu quả, có khả năng phân tích và trích xuất thông tin lịch trình từ văn bản tiếng Việt tự nhiên (NLP).

2. Chức năng Cốt lõi
+ Xử lý Ngôn ngữ Tự nhiên (NLP): Phân tích và trích xuất Tên sự kiện, Thời gian (Bắt đầu/Kết thúc), và Địa điểm từ câu nhập vào tiếng Việt, sau đó tự động lưu trữ vào cơ sở dữ liệu.
+ Quản lý Lịch trình CRUD: Cho phép người dùng Tạo (Create), Đọc (Read), Cập nhật (Update), và Xóa (Delete) các sự kiện lịch trình cá nhân.
+ Hệ thống Nhắc nhở: Cung cấp tính năng nhắc nhở các sự kiện sắp diễn ra dựa trên thời gian thực.
+ Nhập/Xuất Dữ liệu: Hỗ trợ tính năng Import/Export dữ liệu lịch trình dưới định dạng JSON (service.py).
+ Giao diện Web: Ứng dụng được xây dựng bằng Streamlit, cung cấp giao diện trực quan và dễ sử dụng.

II. Cấu trúc Source Code
Mã nguồn được tổ chức theo kiến trúc phân tầng (ví dụ: Model, Service, UI) để dễ dàng bảo trì và phát triển:

| File Name | Chức năng |
| :--- | :--- |
| **app.py** | Khởi chạy giao diện web Streamlit và quản lý tương tác người dùng (UI), điều khiển các chức năng chính của ứng dụng. |
| **service.py** | Tầng Dịch vụ (business logic): Chứa tất cả các hàm quản lý lịch trình (CRUD, Import/Export JSON) và tích hợp các module MLP. |
| **nlp_processor.py** | Tầng NLP: Chứa logic xử lý văn bản tiếng Việt, trích xuất thực thể (tên sự kiện, thời gian, địa điểm) bằng cách sử dụng biểu thức chính quy (Regex) và các kỹ thuật NLP cơ bản. |
| **database.py** | Tầng Dữ liệu: Quản lý kết nối, tạo bảng, và thao tác với cơ sở dữ liệu SQLite. |
| **requirements.txt** | Danh sách tất cả các thư viện Python cần thiết cho dự án. |

III. Yêu cầu và Hướng dẫn Chạy
1. Yêu cầu Môi trườngPython: 
    + Phiên bản 3.8 trở lên.
    + Git: Đã được cài đặt.
2. Hướng dẫn Cài đặt 
    - Clone Repository: Tải mã nguồn về máy tính
        + git clone https://github.com/TienDat-30404/QuanLyLichTrinhCaNhan-NLP.git
        + cd vn-schedule-assistant
    - Cài đặt Thư viện (Cài đặt tất cả các thư viện cần thiết) : pip install -r requirements.txt
3. Cách Chạy Ứng dụng
Khởi chạy ứng dụng web bằng lệnh Streamlit: run app.py

* Lưu ý: Ứng dụng sẽ tự động mở trong trình duyệt web là http://localhost:8501. Database SQLite (schedule.db) sẽ được tự động tạo khi chạy lần đầu.