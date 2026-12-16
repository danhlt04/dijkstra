# Mã nguồn đồ án cơ sở ngành 

## Mô phỏng thuật toán Dijkstra – Khu vực Nha Trang

Ứng dụng web tìm đường đi ngắn nhất giữa hai điểm trên bản đồ khu vực Nha Trang bằng thuật toán Dijkstra tự cài đặt (không dùng hàm tìm đường có sẵn của thư viện).

Khu vực Nha Trang ở đây là hợp ranh giới 4 phường: Nha Trang, Bắc Nha Trang, Nam Nha Trang, Tây Nha Trang.

**Chạy thử trực tuyến:** https://dijkstra-nhatrang.streamlit.app/

(Ứng dụng có thể "ngủ" khi lâu không có người dùng; bấm nút để chạy và chờ một lúc.)

### Tính năng

- Chọn điểm xuất phát và điểm đích bằng ô tìm kiếm địa điểm (gợi ý từ Photon API) hoặc nhấp trực tiếp lên bản đồ.
- Tự ánh xạ điểm chọn về nút đường gần nhất, cảnh báo nếu cách hơn khoảng 87 m.
- Tìm đường ngắn nhất theo chiều dài (mét) trên đồ thị đường có hướng.
- Vẽ đường kết quả màu đỏ bám theo hình dạng đường phố, hiện tổng chiều dài theo m và km.
- Báo khi không có đường đi giữa hai điểm.
- Mô phỏng từng bước thuật toán trên bản đồ: các nút **Reset**, **Previous**, **Play**, **Next**, chọn tốc độ x1, x2, x3, x5, x10, đồng thời làm nổi bật dòng mã giả đang thực hiện.

Lưu ý: kết quả là tuyến **ngắn nhất**, không phải nhanh nhất hay ít ùn tắc.

### Công nghệ

Python, OSMnx, NetworkX, Streamlit, Folium, streamlit-folium, streamlit-searchbox, Leaflet (phần mô phỏng). Thuật toán Dijkstra dùng `heapq`.

Phiên bản đã dùng để phát triển: Python 3.14.4, OSMnx 2.2.0, NetworkX 3.7, Streamlit 1.67.0, Folium 1.0.0, streamlit-folium 0.28.0, streamlit-searchbox 0.1.24.

### Cài đặt

Yêu cầu: Python 3 và Git. Ô tìm kiếm địa điểm và bản đồ nền cần kết nối Internet.

Mã nguồn nằm trong thư mục `source/`.

```
git clone https://github.com/danhlt04/dijkstra.git
cd dijkstra/source

python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
```

### Chạy ứng dụng

Chạy trong thư mục `source/`:

```
streamlit run app.py
```

Trình duyệt sẽ mở trang ứng dụng (mặc định http://localhost:8501).

### Cách sử dụng

1. Ở cột trái, gõ tên địa điểm vào ô **Điểm xuất phát** và **Điểm đích**, rồi chọn một gợi ý.
2. Hoặc chọn "Điểm xuất phát" / "Điểm đích" ở mục nhấp bản đồ, rồi nhấp lên bản đồ để đặt điểm.
3. Kiểm tra cột phải: nút gần nhất và khoảng cách từ điểm chọn tới nút đó.
4. Bấm **Tìm đường**. Đường đỏ hiện trên bản đồ, cột phải hiện tổng chiều dài và số nút trên đường đi.
5. Dùng bộ điều khiển mô phỏng (Reset, Previous, Play, Next, tốc độ) để xem thuật toán chạy từng bước.
6. Bấm **Xóa lựa chọn** để làm lại.


### Cấu trúc thư mục

```
source/
├── app.py                      giao diện Streamlit
├── requirements.txt
├── data/
│   ├── nhatrang.graphml        đồ thị 4 phường, chưa lọc
│   ├── nhatrang_final.graphml  đã lọc (liên thông mạnh), dùng cho Dijkstra
│   └── ranh_gioi_4_phuong.html bản đồ ranh giới 4 phường (do check_wards.py tạo)
└── src/
    ├── dijkstra.py             Dijkstra tự cài đặt, ghi lại từng bước
    ├── sim_view.html           trình phát mô phỏng trên bản đồ (JavaScript + Leaflet)
    ├── test_dijkstra.py        kiểm thử Dijkstra
    ├── download_wards_graph.py tải đồ thị từ 4 phường
    ├── make_final_graph.py     lọc, giữ thành phần liên thông mạnh lớn nhất
    ├── explore_graph.py        kiểm tra cấu trúc đồ thị
    └── check_wards.py, view_graph.py   (tiện ích kiểm tra)
```

### Dữ liệu

Dữ liệu đường lấy từ OpenStreetMap qua OSMnx, tải ngày `25/11/2026`.

Quy trình tạo dữ liệu (chỉ cần chạy lại khi muốn cập nhật, chạy trong thư mục `source/`):

```
python src/download_wards_graph.py    # tạo data/nhatrang.graphml
python src/make_final_graph.py        # tạo data/nhatrang_final.graphml
```

Đồ thị đã lọc: 8.080 nút, 19.822 cạnh. Bản chưa lọc: 8.120 nút, 19.895 cạnh.

### Kiểm thử

File test so sánh kết quả Dijkstra tự cài với `nx.dijkstra_path_length` của NetworkX (theo tổng chiều dài). NetworkX chỉ dùng trong test, không dùng trong ứng dụng.

Chạy trong thư mục `source/`:

```
python src/test_dijkstra.py
```

### Ghi nhận nguồn dữ liệu

Dữ liệu bản đồ © OpenStreetMap contributors, theo giấy phép ODbL.