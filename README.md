# 📊 YouTube Creator Intel Pipeline & API (youtube-infor)

Hệ thống Data Ingestion Pipeline thu thập và phân tích số liệu hiệu năng của các kênh và video YouTube. Dự án tích hợp luồng cào dữ liệu từ YouTube Data API v3, lưu trữ phân tích trên DuckDB, cung cấp cổng truy cập dữ liệu RESTful API bằng FastAPI và trực quan hóa báo cáo qua Streamlit Dashboard.

---

## 🏗️ 1. Kiến trúc hệ thống (Data Flow & Architecture)

Luồng đi của dữ liệu từ nguồn cấp đến giao diện người dùng:

```mermaid
graph TD
    %% Tầng Nguồn dữ liệu
    subgraph Data_Source [1. Data Source]
        YT[YouTube Data API v3]
        YTDL[yt-dlp - Secondary Metadata]
    end

    %% Tầng Lưu trữ & Xử lý
    subgraph Storage_Layer [2. Storage & Processing]
        Pipeline[Python Ingestion Pipeline]
        DuckDB[(DuckDB Database)]
    end

    %% Tầng Dịch vụ API & Giao diện
    subgraph Delivery_Layer [3. Delivery & Presentation]
        FastAPI[FastAPI Backend - REST API]
        Streamlit[Streamlit UI Dashboard]
        Plotly[Plotly - Interactive Charts]
    end

    %% Mối liên kết dòng chảy dữ liệu
    YT -->|Fetch metadata| Pipeline
    YTDL -->|Fetch transcripts & dislikes| Pipeline
    Pipeline -->|Upsert dữ liệu quan hệ| DuckDB
    
    DuckDB -->|Đọc số liệu phân tích| FastAPI
    DuckDB -->|Query SQL trực tiếp| Streamlit
    FastAPI -->|Expose Endpoints| Streamlit
    Streamlit -->|Render biểu đồ| Plotly
```

---

## 🛠️ 2. Công nghệ sử dụng & Vai trò

*   **YouTube Data API v3:** API chính thức để lấy thông tin tổng quan của kênh (subscribers, views, video count) và metadata của video.
*   **yt-dlp:** Thư viện bổ trợ dùng để trích xuất phụ đề (transcripts) và số lượt dislike của video.
*   **DuckDB:** Cơ sở dữ liệu phân tích dạng cột (Columnar DB) lưu trữ toàn bộ dữ liệu kênh và video. Hỗ trợ truy vấn SQL tốc độ cao và tối ưu bộ nhớ lưu trữ.
*   **FastAPI:** Cung cấp RESTful API dịch vụ lấy thông số tổng hợp từ cơ sở dữ liệu để phục vụ cho các ứng dụng hoặc bên thứ ba.
*   **Streamlit & Plotly:** Giao diện Dashboard hiển thị biểu đồ trực quan tương tác về xu hướng lượt xem, phân bổ thời lượng video và phân loại thẻ (tags).

---

## ⚡ 3. Điểm nhấn kỹ thuật (Technical Highlights)

*   **Cào dữ liệu gia tăng (Incremental Ingestion):** Tích hợp chế độ cào gia tăng (Incremental Mode). Khi chạy update, pipeline quét danh sách video mới nhất, đối chiếu khóa chính trong DuckDB và tự động dừng quét (`break`) ngay khi gặp video đã tồn tại. Điều này giúp tối ưu 95% thời gian chạy và tiết kiệm tối đa hạn mức gọi API (Quota API).
*   **Xử lý phụ đề thông minh:** Tự động tải, làm sạch phụ đề video phục vụ cho các bài toán phân tích từ khóa hoặc nạp dữ liệu cho chatbot RAG.
*   **RESTful API tích hợp sẵn:** Cổng API viết bằng FastAPI tự động sinh tài liệu Swagger UI trực quan tại `/docs`, hỗ trợ chia sẻ dữ liệu dễ dàng.

---

## 🚀 4. Hướng dẫn chạy dự án (Local Setup)

### Bước 1: Thiết lập môi trường ảo & Cài đặt thư viện
```bash
python -m venv venv

# Windows:
.\venv\Scripts\activate

# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### Bước 2: Cấu hình API Key
Tạo file `.env` ở thư mục gốc của dự án và điền YouTube API Key:
```env
YOUTUBE_API_KEY=your_youtube_api_key_here
```

### Bước 3: Chạy giao diện Streamlit Dashboard
```bash
streamlit run app.py
```

### Bước 4: Chạy FastAPI Backend Server
```bash
python main.py
```
Truy cập tài liệu API Swagger tại địa chỉ: `http://localhost:8000/docs`

---

## 🌐 5. Phương án triển khai Production

*   **Front-end Dashboard:** Deploy trực tiếp lên **Streamlit Community Cloud** (miễn phí), đọc database DuckDB tĩnh (`youtube_data.db`) được đẩy kèm lên repo.
*   **Backend API:** Host miễn phí service FastAPI trên **Render.com** (Free tier Web Service) hoặc **Hugging Face Spaces** để cung cấp URL API trực tuyến.
