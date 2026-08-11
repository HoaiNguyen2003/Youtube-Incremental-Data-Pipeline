import io
import streamlit as st
import pandas as pd
import database
import pipeline
import visualization
from logger import get_logger

logger = get_logger()

# 1. Page Configuration
st.set_page_config(
    page_title="YouTube Creator Intel | Hybrid Data Pipeline",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

# 2. Premium Design System (Custom CSS Injection)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Inter:wght@300;400;600&display=swap');
    
    /* Font family overrides */
    html, body, [class*="css"], .stMarkdown, .stText {
        font-family: 'Inter', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
    }
    
    /* Header Gradient styling */
    .header-container {
        background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
        padding: 2.5rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
    }
    
    .header-title {
        font-size: 2.5rem;
        margin: 0;
        font-weight: 800;
        letter-spacing: -0.5px;
    }
    
    .header-subtitle {
        font-size: 1.1rem;
        opacity: 0.85;
        margin-top: 0.5rem;
    }
    
    /* KPI Card styling (Modern Layout & Color Themes) */
    .kpi-card {
        border-radius: 16px;
        padding: 1.5rem;
        transition: transform 0.2s, box-shadow 0.2s;
        min-height: 140px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        align-items: flex-start;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
        width: 100%;
    }
    
    .kpi-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
    }
    
    .kpi-icon-circle {
        width: 42px;
        height: 42px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.25rem;
        margin-bottom: 0.8rem;
    }
    
    .kpi-content {
        text-align: left;
        width: 100%;
    }
    
    .kpi-value {
        font-size: 1.7rem;
        font-weight: 800;
        color: var(--text-color);
        margin: 0;
        line-height: 1.1;
        font-family: 'Outfit', sans-serif;
        letter-spacing: -0.5px;
    }
    
    .kpi-label {
        font-size: 0.85rem;
        color: var(--text-color);
        opacity: 0.75;
        margin-top: 0.3rem;
        margin-bottom: 0;
        line-height: 1.2;
        font-weight: 500;
    }
    
    /* Pink Theme (Subscribers) */
    .kpi-pink {
        background: rgba(236, 72, 153, 0.08);
        border: 1px solid rgba(236, 72, 153, 0.2);
    }
    .kpi-icon-pink {
        background: rgba(236, 72, 153, 0.2);
    }
    
    /* Blue Theme (Views) */
    .kpi-blue {
        background: rgba(59, 130, 246, 0.08);
        border: 1px solid rgba(59, 130, 246, 0.2);
    }
    .kpi-icon-blue {
        background: rgba(59, 130, 246, 0.2);
    }
    
    /* Yellow/Orange Theme (Videos/Engagement) */
    .kpi-orange {
        background: rgba(245, 158, 11, 0.08);
        border: 1px solid rgba(245, 158, 11, 0.2);
    }
    .kpi-icon-orange {
        background: rgba(245, 158, 11, 0.2);
    }
    
    /* Purple Theme (Likes) */
    .kpi-purple {
        background: rgba(168, 85, 247, 0.08);
        border: 1px solid rgba(168, 85, 247, 0.2);
    }
    .kpi-icon-purple {
        background: rgba(168, 85, 247, 0.2);
    }
    
    /* Green Theme (Comments) */
    .kpi-green {
        background: rgba(34, 197, 94, 0.08);
        border: 1px solid rgba(34, 197, 94, 0.2);
    }
    .kpi-icon-green {
        background: rgba(34, 197, 94, 0.2);
    }
    
    /* Soft-fail warning message styling */
    .soft-fail-box {
        background-color: rgba(255, 165, 0, 0.1);
        border-left: 5px solid orange;
        color: #e09000;
        padding: 1rem;
        border-radius: 4px;
        margin-bottom: 1.5rem;
        font-size: 0.95rem;
    }
</style>
""", unsafe_allow_html=True)

# 3. Initialize Database
database.init_db()

# 4. Session State Management
if "channel_id" not in st.session_state:
    st.session_state.channel_id = None
if "channel_title" not in st.session_state:
    st.session_state.channel_title = ""

# 5. Page Header
# st.markdown("""
# <div class="header-container">
#     <h1 class="header-title">📊 YOUTUBE CREATOR INTEL</h1>
#     <p class="header-subtitle">Hệ thống Data Pipeline lai (Hybrid Ingestion) phân tích số liệu thống kê của nhà sáng tạo nội dung YouTube.</p>
# </div>
# """, unsafe_allow_html=True)

# 6. Sidebar Controls
st.sidebar.image("https://images.unsplash.com/photo-1611162617213-7d7a39e9b1d7?q=80&w=256&auto=format&fit=crop", use_container_width=True)
st.sidebar.header("🛠️ THIẾT LẬP PIPELINE")

channel_input = st.sidebar.text_input(
    "Đường dẫn Kênh / Handle / ID",
    placeholder="ví dụ: @NguyenHai-96 hoặc UCuAXFkgsw1L7xaCfnd5JJOw",
    help="Bạn có thể điền link kênh, ID kênh (bắt đầu bằng UC) hoặc tên Handle (bắt đầu bằng @)."
)

video_limit = st.sidebar.selectbox(
    "Giới hạn số lượng video cào",
    options=["10", "50", "100", "150", "All"],
    index=2,
    help="Chọn số lượng video mới nhất để cào dữ liệu nhằm tối ưu hóa API Quota."
)

ingest_mode = st.sidebar.radio(
    "Chế độ cào dữ liệu",
    options=["Tiêu chuẩn (Cache 24h)", "Cập nhật video mới (Incremental)", "Đồng bộ lại từ đầu (Force Refresh)"],
    index=0,
    help="Chọn chế độ vận hành của pipeline cào dữ liệu."
)

run_pipeline = st.sidebar.button("🚀 Chạy Pipeline Ingestion", use_container_width=True)

# 7. Execute Ingestion Pipeline
if run_pipeline:
    if not channel_input:
        st.sidebar.error("Vui lòng nhập đường dẫn hoặc ID kênh!")
    else:
        # Create Streamlit progress bar and status text
        progress_bar = st.sidebar.progress(0.0)
        status_text = st.sidebar.empty()
        
        def update_progress(percent, message):
            progress_bar.progress(percent)
            status_text.text(message)
            
        try:
            status_text.text("⏳ Đang khởi tạo kết nối YouTube API...")
            
            # Map ingest mode selection to pipeline params
            force_refresh_param = (ingest_mode == "Đồng bộ lại từ đầu (Force Refresh)")
            incremental_param = (ingest_mode == "Cập nhật video mới (Incremental)")
            
            channel_id, title, is_cached = pipeline.ingest_channel(
                channel_input,
                video_limit=video_limit,
                force_refresh=force_refresh_param,
                incremental=incremental_param,
                progress_callback=update_progress
            )
            st.session_state.channel_id = channel_id
            st.session_state.channel_title = title
            
            # Clear progress controls after success
            progress_bar.empty()
            status_text.empty()
            
            if is_cached:
                st.success(f"✨ Lấy dữ liệu thành công từ Bộ nhớ đệm (Cache) của kênh: **{title}**")
            else:
                st.success(f"🎉 Pipeline hoàn tất! Đã cập nhật dữ liệu cho kênh: **{title}**")
        except Exception as e:
            progress_bar.empty()
            status_text.empty()
            st.error(f"❌ Pipeline Ingestion thất bại: {e}")
            logger.error(f"Ingestion failed: {e}", exc_info=True)

# 8. Render Main Dashboard Content
if st.session_state.channel_id:
    # Read channel info and videos from database
    channel_info = database.get_channel(st.session_state.channel_id)
    videos = database.get_channel_videos(st.session_state.channel_id)
    
    if channel_info and videos:
        df = pd.DataFrame(videos)
        
        # Calculate derived metrics for the selected dataset
        avg_views = int(df['views'].mean())
        avg_likes = int(df['likes'].mean())
        
        # Exclude null values for dislike statistics
        dislike_col = df['dislikes'].dropna()
        avg_dislikes = int(dislike_col.mean()) if not dislike_col.empty else 0
        total_valid_dislikes = dislike_col.sum()
        
        # Engagement rate = (Total Likes + Total Dislikes) / Total Views
        total_views = df['views'].sum()
        total_likes = df['likes'].sum()
        total_comments = int(df['comment_count'].sum()) if 'comment_count' in df.columns else 0
        
        # Check if likes are hidden by the channel owner
        likes_hidden = (total_likes == 0 and total_views > 0)
        
        if likes_hidden:
            avg_likes_str = "Ẩn (Hidden)"
            total_likes_str = "Ẩn (Hidden)"
            engagement_rate_str = "Ẩn (Likes Hidden)"
        else:
            avg_likes_str = f"{avg_likes:,}"
            total_likes_str = f"{total_likes:,}"
            engagement_rate = ((total_likes + total_valid_dislikes) / total_views * 100) if total_views > 0 else 0.0
            engagement_rate_str = f"{engagement_rate:.2f}%"
            
        # Fetch overall totals stored in local database
        db_totals = database.get_channel_db_totals(st.session_state.channel_id)
        db_total_likes_str = "Ẩn (Hidden)" if db_totals['total_likes'] == 0 else f"{db_totals['total_likes']:,}"
        
        # --- SECTION A: Channel Overall Stats ---
        st.markdown(f"### 📊 Thống kê Kênh: {channel_info['title']} (Toàn bộ kênh)")
        kpi_chan_cols = st.columns(5)
        with kpi_chan_cols[0]:
            st.markdown(f"""
            <div class="kpi-card kpi-pink">
                <div class="kpi-icon-circle kpi-icon-pink">👥</div>
                <div class="kpi-content">
                    <p class="kpi-value">{channel_info['subscribers']:,}</p>
                    <p class="kpi-label">Người Đăng Ký</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_chan_cols[1]:
            st.markdown(f"""
            <div class="kpi-card kpi-blue">
                <div class="kpi-icon-circle kpi-icon-blue">👁️</div>
                <div class="kpi-content">
                    <p class="kpi-value">{channel_info['views']:,}</p>
                    <p class="kpi-label">Tổng Lượt Xem</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_chan_cols[2]:
            st.markdown(f"""
            <div class="kpi-card kpi-orange">
                <div class="kpi-icon-circle kpi-icon-orange">📹</div>
                <div class="kpi-content">
                    <p class="kpi-value">{channel_info['video_count']:,}</p>
                    <p class="kpi-label">Tổng Số Video</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_chan_cols[3]:
            st.markdown(f"""
            <div class="kpi-card kpi-purple">
                <div class="kpi-icon-circle kpi-icon-purple">👍</div>
                <div class="kpi-content">
                    <p class="kpi-value">{db_total_likes_str}</p>
                    <p class="kpi-label">Tổng Lượt Thích (DB)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_chan_cols[4]:
            st.markdown(f"""
            <div class="kpi-card kpi-green">
                <div class="kpi-icon-circle kpi-icon-green">💬</div>
                <div class="kpi-content">
                    <p class="kpi-value">{db_totals['total_comments']:,}</p>
                    <p class="kpi-label">Tổng Bình Luận (DB)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        st.write("") # Spacer between sections
        
        # --- SECTION B: Selected Dataset Stats ---
        st.markdown(f"### 📈 Thống kê Kênh: {channel_info['title']} - (Theo {len(df)} video được chọn)")
        
        # Row 1: Selected Totals
        kpi_row1 = st.columns(3)
        with kpi_row1[0]:
            st.markdown(f"""
            <div class="kpi-card kpi-blue">
                <div class="kpi-icon-circle kpi-icon-blue">👁️</div>
                <div class="kpi-content">
                    <p class="kpi-value">{total_views:,}</p>
                    <p class="kpi-label">Tổng Lượt Xem (Dataset)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_row1[1]:
            st.markdown(f"""
            <div class="kpi-card kpi-purple">
                <div class="kpi-icon-circle kpi-icon-purple">👍</div>
                <div class="kpi-content">
                    <p class="kpi-value">{total_likes_str}</p>
                    <p class="kpi-label">Tổng Lượt Thích (Dataset)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_row1[2]:
            st.markdown(f"""
            <div class="kpi-card kpi-green">
                <div class="kpi-icon-circle kpi-icon-green">💬</div>
                <div class="kpi-content">
                    <p class="kpi-value">{total_comments:,}</p>
                    <p class="kpi-label">Tổng Bình Luận (Dataset)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        st.write("") # Small spacer between rows
        
        # Row 2: Selected Averages & Engagement
        kpi_row2 = st.columns(3)
        with kpi_row2[0]:
            st.markdown(f"""
            <div class="kpi-card kpi-blue">
                <div class="kpi-icon-circle kpi-icon-blue">👁️</div>
                <div class="kpi-content">
                    <p class="kpi-value">{avg_views:,}</p>
                    <p class="kpi-label">Trung Bình Lượt Xem (Dataset)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_row2[1]:
            st.markdown(f"""
            <div class="kpi-card kpi-purple">
                <div class="kpi-icon-circle kpi-icon-purple">👍</div>
                <div class="kpi-content">
                    <p class="kpi-value">{avg_likes_str}</p>
                    <p class="kpi-label">Trung Bình Lượt Thích (Dataset)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with kpi_row2[2]:
            st.markdown(f"""
            <div class="kpi-card kpi-orange">
                <div class="kpi-icon-circle kpi-icon-orange">🔥</div>
                <div class="kpi-content">
                    <p class="kpi-value">{engagement_rate_str}</p>
                    <p class="kpi-label">Tỉ Lệ Tương Tác (Engagement)</p>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        st.write("") # Spacer
        
        # Soft-Fail Alert check (If dislikes are null in the dataset)
        num_null_dislikes = df['dislikes'].isnull().sum()
        if num_null_dislikes > 0:
            st.markdown(f"""
            <div class="soft-fail-box">
                ⚠️ <strong>Cơ chế Soft-Fail được kích hoạt:</strong> Phát hiện {num_null_dislikes}/{len(df)} video chưa cào được lượt dislike hoặc phụ đề 
                (do rào cản Rate Limit hoặc Proxy của YouTube). Hệ thống đã tự động gán giá trị mặc định (N/A) để đảm bảo ứng dụng không bị sập.
            </div>
            """, unsafe_allow_html=True)
            
        # 9. Charts Section (Tabs)
        chart_tab1, chart_tab2, chart_tab3, chart_tab4 = st.tabs([
            "🏆 Bảng Xếp Hạng Top 10", 
            "📊 Phân Tích Định Dạng & Hiệu Suất", 
            "📅 Thời Gian & Xu Hướng",
            "🏷️ Tương Tác & Từ Khóa SEO"
        ])
        
        with chart_tab1:
            col_chart_left, col_chart_right = st.columns(2)
            with col_chart_left:
                fig_top_long = visualization.plot_top_long_videos(df)
                if fig_top_long:
                    st.plotly_chart(fig_top_long, use_container_width=True)
                else:
                    st.info("Không có dữ liệu Video Dài (> 60 giây).")
            with col_chart_right:
                fig_top_shorts = visualization.plot_top_shorts(df)
                if fig_top_shorts:
                    st.plotly_chart(fig_top_shorts, use_container_width=True)
                else:
                    st.info("Không có dữ liệu Shorts (<= 60 giây).")
                    
        with chart_tab2:
            col_chart_left, col_chart_right = st.columns(2)
            with col_chart_left:
                fig_views_type = visualization.plot_views_by_type(df)
                if fig_views_type:
                    st.plotly_chart(fig_views_type, use_container_width=True)
            with col_chart_right:
                fig_duration_perf = visualization.plot_duration_performance(df)
                if fig_duration_perf:
                    st.plotly_chart(fig_duration_perf, use_container_width=True)
                    
        with chart_tab3:
            col_chart_left, col_chart_right = st.columns(2)
            with col_chart_left:
                fig_day_perf = visualization.plot_day_of_week_performance(df)
                if fig_day_perf:
                    st.plotly_chart(fig_day_perf, use_container_width=True)
            with col_chart_right:
                fig_trend = visualization.plot_views_trend(df)
                if fig_trend:
                    st.plotly_chart(fig_trend, use_container_width=True)
                    
        with chart_tab4:
            col_chart_left, col_chart_right = st.columns(2)
            with col_chart_left:
                fig_top_tags = visualization.plot_top_tags(df)
                if fig_top_tags:
                    st.plotly_chart(fig_top_tags, use_container_width=True)
                else:
                    st.info("Không tìm thấy từ khóa/tag nào.")
            with col_chart_right:
                fig_pie = visualization.plot_likes_dislikes(df)
                if fig_pie:
                    st.plotly_chart(fig_pie, use_container_width=True)
                
        # 10. Data Table Section
        st.markdown("### 📋 Danh Sách Dữ Liệu Video Chi Tiết")
        
        # Create user-friendly dataframe for display
        display_df = df.copy()
        
        # Convert duration to human-readable format (MM:SS)
        def format_duration(seconds):
            if pd.isna(seconds):
                return "N/A"
            mins = int(seconds) // 60
            secs = int(seconds) % 60
            return f"{mins:02d}:{secs:02d}"
            
        display_df['published_at'] = pd.to_datetime(display_df['published_at']).dt.strftime('%d-%m-%Y %H:%M')
        display_df['duration'] = display_df['duration'].apply(format_duration)
        display_df['dislikes'] = display_df['dislikes'].apply(lambda x: f"{int(x):,}" if not pd.isna(x) else "N/A (Scrape Fail)")
        display_df['likes'] = display_df['likes'].apply(lambda x: f"{int(x):,}" if not pd.isna(x) else "0")
        display_df['views'] = display_df['views'].apply(lambda x: f"{int(x):,}" if not pd.isna(x) else "0")
        
        # Format description (truncate for UI) and comment count
        display_df['description'] = display_df['description'].apply(lambda x: x[:100] + "..." if isinstance(x, str) and len(x) > 100 else (x if pd.notna(x) else ""))
        display_df['comment_count'] = display_df['comment_count'].apply(lambda x: f"{int(x):,}" if pd.notna(x) else "0")
        
        # Categorize between Long Videos and Shorts (Shorts are <= 60 seconds)
        display_df['Loại Video'] = df['duration'].apply(lambda x: "Shorts ⚡" if not pd.isna(x) and x <= 60 else "Video Dài 📹")
        
        # Select and rename columns (Removing transcript metadata)
        display_df = display_df[[
            'video_id', 'title', 'views', 'likes', 'dislikes', 'comment_count', 'duration', 'Loại Video', 'published_at', 'description'
        ]].rename(columns={
            'video_id': 'Video ID',
            'title': 'Tiêu Đề Video',
            'views': 'Lượt Xem (Views)',
            'likes': 'Lượt Thích (Likes)',
            'dislikes': 'Lượt Dislike',
            'comment_count': 'Số Lượng Comment',
            'duration': 'Thời Lượng',
            'Loại Video': 'Phân Loại',
            'published_at': 'Thời Gian Đăng',
            'description': 'Mô Tả Video'
        })
        
        # Render table with search/filtering capabilities
        st.dataframe(display_df, use_container_width=True)
        
        # Download Excel option (Matching displayed fields but keeping numeric values for analysis)
        def to_excel(data_df):
            excel_df = data_df.copy()
            excel_df['published_at'] = pd.to_datetime(excel_df['published_at']).dt.strftime('%d-%m-%Y %H:%M')
            excel_df['duration'] = excel_df['duration'].apply(format_duration)
            excel_df['Loại Video'] = data_df['duration'].apply(lambda x: "Shorts ⚡" if not pd.isna(x) and x <= 60 else "Video Dài 📹")
            
            # Select and rename columns matching the UI
            excel_df = excel_df[[
                'video_id', 'title', 'views', 'likes', 'dislikes', 'comment_count', 'duration', 'Loại Video', 'published_at', 'description'
            ]].rename(columns={
                'video_id': 'Video ID',
                'title': 'Tiêu Đề Video',
                'views': 'Lượt Xem (Views)',
                'likes': 'Lượt Thích (Likes)',
                'dislikes': 'Lượt Dislike',
                'comment_count': 'Số Lượng Comment',
                'duration': 'Thời Lượng',
                'Loại Video': 'Phân Loại',
                'published_at': 'Thời Gian Đăng',
                'description': 'Mô Tả Video'
            })
            
            output_buffer = io.BytesIO()
            with pd.ExcelWriter(output_buffer, engine='openpyxl') as writer:
                excel_df.to_excel(writer, index=False, sheet_name='YouTube Ingest')
            return output_buffer.getvalue()
            
        excel_data = to_excel(df)
        st.download_button(
            label="📥 Tải xuống dữ liệu Excel (.xlsx)",
            data=excel_data,
            file_name=f"youtube_data_{st.session_state.channel_id}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
else:
    # Welcome message if no channel has been ingested
    st.info("👈 Hãy điền thông tin kênh YouTube và bấm nút 'Chạy Pipeline Ingestion' ở thanh bên để bắt đầu cào và phân tích dữ liệu!")
    
    # Showcase features
    st.markdown("""
    #### ⚙️ Các Tính Năng Nổi Bật Của Hệ Thống:
    *   **Official Google YouTube API v3**: Đảm bảo lấy thông tin Core (tiêu đề, views, likes) ổn định 100%.
    *   **Enrichment Scrapers (yt-dlp & Return Youtube Dislike)**: Cào thêm thông tin phụ đề & dislike.
    *   **Cơ chế Cache 24h & Force Refresh**: Tránh lãng phí quota API, hạn chế việc bị chặn IP.
    *   **Cơ chế Lỗi mềm (Soft-Fail)**: Nếu việc cào dislike/phụ đề thất bại, hệ thống vẫn tiếp tục hoạt động mà không bị sập.
    *   **DuckDB Database**: Lưu trữ dữ liệu dạng cột hiệu năng cao trực tiếp trong thư mục dự án.
    """)
