# Mã nguồn đồ án cơ sở ngành 

## Mô phỏng thuật toán Dijkstra – Khu vực Nha Trang

Ứng dụng web tìm đường đi ngắn nhất giữa hai điểm trên bản đồ khu vực Nha Trang bằng thuật toán Dijkstra tự cài đặt (không dùng hàm tìm đường có sẵn của thư viện).

Khu vực Nha Trang ở đây là hợp ranh giới 4 phường: Nha Trang, Bắc Nha Trang, Nam Nha Trang, Tây Nha Trang.

### Tính năng

- Chọn điểm xuất phát và điểm đích từ danh sách địa điểm hoặc nhấp trực tiếp lên bản đồ.
- Tự ánh xạ điểm chọn về nút đường gần nhất, cảnh báo nếu cách hơn 200 m.
- Tìm đường ngắn nhất theo chiều dài (mét) trên đồ thị đường có hướng.
- Vẽ đường kết quả màu đỏ bám theo hình dạng đường phố, hiện tổng chiều dài theo m và km.
- Báo khi không có đường đi giữa hai điểm.

Lưu ý: kết quả là tuyến **ngắn nhất**, không phải nhanh nhất hay ít ùn tắc.

Nhánh `demo` là bản thử nghiệm chỉ có kết quả là đường đi ngắn nhất giữa hai điểm đã chọn.
Các phần nút điều khiển (Play, Pause, Next, Previous, Reset) và bảng thông tin từng bước, vẽ quá trình duyệt lên bản đồ và chưa đối chiếu với giả mã sẽ làm trong bản hoàn chỉnh ở nhánh `main`.

### Công nghệ

Python, OSMnx, NetworkX, Streamlit, Folium, streamlit-folium. Thuật toán Dijkstra dùng `heapq`.

Phiên bản đã dùng để phát triển: Python 3.14.4, OSMnx 2.2.0, NetworkX 3.7, Streamlit 1.67.0, Folium 1.0.0, streamlit-folium 0.28.0.

### Cài đặt

Yêu cầu: Python 3 và Git. Chạy các lệnh sau ở thư mục gốc dự án.

```
git clone https://github.com/<tên-tài-khoản>/<tên-repo>.git
cd <tên-repo>

python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
```

### Chạy ứng dụng

```
streamlit run app.py
```

Trình duyệt sẽ mở trang ứng dụng (mặc định http://localhost:8501).

### Cách sử dụng

1. Ở cột trái, chọn **Điểm xuất phát** và **Điểm đích** từ danh sách.
2. Hoặc chọn "Điểm xuất phát" / "Điểm đích" ở mục nhấp bản đồ, rồi nhấp lên bản đồ để đặt điểm.
3. Kiểm tra cột phải: nút gần nhất và khoảng cách từ điểm chọn tới nút đó.
4. Bấm **Tìm đường**. Đường đỏ hiện trên bản đồ, cột phải hiện tổng chiều dài và số nút trên đường đi.
5. Bấm **Xóa lựa chọn** để làm lại.

#### Thêm địa điểm vào danh sách

Mở `src/places.py` và thêm vào từ điển `PLACES` theo dạng `"tên": (vĩ độ, kinh độ)`. Tọa độ có thể lấy từ Google Maps (nhấp chuột phải lên vị trí để sao chép).

### Cấu trúc thư mục

```
├── app.py                      giao diện Streamlit
├── requirements.txt
├── data/
│   ├── nhatrang.graphml        đồ thị 4 phường, chưa lọc
│   ├── nhatrang_final.graphml  đã lọc (liên thông mạnh), dùng cho Dijkstra
│   └── ranh_gioi_4_phuong.html bản đồ ranh giới 4 phường (do check_wards.py tạo)
└── src/
    ├── places.py               danh sách địa điểm
    ├── dijkstra.py             Dijkstra tự cài đặt
    ├── simulation.py           trạng thái và điều khiển mô phỏng từng bước
    ├── test_dijkstra.py        kiểm thử Dijkstra
    ├── test_simulation.py      kiểm thử mô phỏng
    ├── download_wards_graph.py tải đồ thị từ 4 phường
    ├── make_final_graph.py     lọc, giữ thành phần liên thông mạnh lớn nhất
    ├── explore_graph.py        kiểm tra cấu trúc đồ thị
    └── check_wards.py, demo_geocode.py, view_graph.py   (tiện ích thử)
```

### Dữ liệu

Dữ liệu đường lấy từ OpenStreetMap qua OSMnx, tải ngày `25/22/2026`.

Quy trình tạo dữ liệu (chỉ cần chạy lại khi muốn cập nhật, chạy từ thư mục gốc):

```
python src/download_wards_graph.py    # tạo data/nhatrang.graphml
python src/make_final_graph.py        # tạo data/nhatrang_final.graphml
```

Đồ thị đã lọc: 8.080 nút, 19.822 cạnh. Bản chưa lọc: 8.120 nút, 19.895 cạnh.

### Kiểm thử

Các file test so sánh kết quả Dijkstra tự cài với `nx.dijkstra_path_length` của NetworkX (theo tổng chiều dài). NetworkX chỉ dùng trong test, không dùng trong ứng dụng.

Chạy từ thư mục gốc dự án:

```
python src/test_dijkstra.py
python src/test_simulation.py
```

### Ghi nhận nguồn dữ liệu

Dữ liệu bản đồ © OpenStreetMap contributors, theo giấy phép ODbL.