import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

def plot_top_long_videos(df):
    """Renders a horizontal bar chart of the top 10 most viewed long videos (> 60s)."""
    if df.empty:
        return None
    long_df = df[df['duration'] > 60].nlargest(10, 'views').copy()
    if long_df.empty:
        return None
    
    long_df['display_title'] = long_df['title'].apply(lambda x: x[:35] + "..." if len(x) > 35 else x)
    fig = px.bar(
        long_df,
        x='views',
        y='display_title',
        orientation='h',
        title='📹 Top 10 Video Dài Nhiều Lượt Xem Nhất',
        labels={'views': 'Lượt xem (Views)', 'display_title': 'Video Dài'},
        color='views',
        color_continuous_scale='Blues'
    )
    fig.update_layout(
        template='plotly_dark',
        yaxis={'categoryorder': 'total ascending'},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_top_shorts(df):
    """Renders a horizontal bar chart of the top 10 most viewed Shorts (<= 60s)."""
    if df.empty:
        return None
    shorts_df = df[df['duration'] <= 60].nlargest(10, 'views').copy()
    if shorts_df.empty:
        return None
    
    shorts_df['display_title'] = shorts_df['title'].apply(lambda x: x[:35] + "..." if len(x) > 35 else x)
    fig = px.bar(
        shorts_df,
        x='views',
        y='display_title',
        orientation='h',
        title='⚡ Top 10 Shorts Nhiều Lượt Xem Nhất',
        labels={'views': 'Lượt xem (Views)', 'display_title': 'Shorts'},
        color='views',
        color_continuous_scale='Reds'
    )
    fig.update_layout(
        template='plotly_dark',
        yaxis={'categoryorder': 'total ascending'},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_views_by_type(df):
    """Renders a donut chart comparing total views of Long Videos vs Shorts."""
    if df.empty:
        return None
    
    df_copy = df.copy()
    df_copy['Loại Video'] = df_copy['duration'].apply(lambda x: "Shorts ⚡" if not pd.isna(x) and x <= 60 else "Video Dài 📹")
    
    views_by_type = df_copy.groupby('Loại Video')['views'].sum().reset_index()
    if views_by_type['views'].sum() == 0:
        return None
        
    fig = px.pie(
        views_by_type,
        names='Loại Video',
        values='views',
        hole=0.4,
        title='📊 Tỉ Lệ Lượt Xem Theo Phân Loại Video',
        color_discrete_sequence=['#ec4899', '#3b82f6']
    )
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_day_of_week_performance(df):
    """Plots the average views per video by day of the week it was published."""
    if df.empty:
        return None
    
    df_copy = df.copy()
    df_copy['published_at'] = pd.to_datetime(df_copy['published_at'])
    df_copy['day_of_week'] = df_copy['published_at'].dt.dayofweek
    
    days_vi = {
        0: 'Thứ 2',
        1: 'Thứ 3',
        2: 'Thứ 4',
        3: 'Thứ 5',
        4: 'Thứ 6',
        5: 'Thứ 7',
        6: 'Chủ Nhật'
    }
    df_copy['Thứ Đăng'] = df_copy['day_of_week'].map(days_vi)
    
    avg_views_by_day = df_copy.groupby(['day_of_week', 'Thứ Đăng'])['views'].mean().reset_index()
    avg_views_by_day = avg_views_by_day.sort_values('day_of_week')
    
    fig = px.bar(
        avg_views_by_day,
        x='Thứ Đăng',
        y='views',
        title='📅 Hiệu Suất Lượt Xem Trung Bình Theo Ngày Đăng',
        labels={'views': 'Lượt xem trung bình', 'Thứ Đăng': 'Ngày Đăng Trong Tuần'},
        color='views',
        color_continuous_scale='Viridis'
    )
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_views_trend(df):
    """Renders a line chart showing view counts over time."""
    if df.empty:
        return None
    
    # Sort by published date
    trend_df = df.sort_values('published_at').copy()
    
    fig = px.line(
        trend_df,
        x='published_at',
        y='views',
        title='📈 Xu Hướng Lượt Xem Theo Thời Gian Đăng',
        labels={'views': 'Lượt xem (Views)', 'published_at': 'Ngày đăng'},
        hover_data=['title']
    )
    
    # Customize line appearance
    fig.update_traces(
        line=dict(color='#FF4B4B', width=3),
        marker=dict(size=6, color='#31333F')
    )
    
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_likes_dislikes(df):
    """Renders a donut chart comparing total likes and dislikes."""
    if df.empty:
        return None
    
    total_likes = df['likes'].sum()
    # Exclude null values for dislikes
    total_dislikes = df['dislikes'].dropna().sum()
    
    if total_likes == 0 and total_dislikes == 0:
        return None
        
    labels = ['Thích (Likes)', 'Không thích (Dislikes)']
    values = [total_likes, total_dislikes]
    colors = ['#00CC96', '#EF553B']
    
    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=.5,
        marker=dict(colors=colors),
        hoverinfo='label+percent+value',
        textinfo='label+percent'
    )])
    
    fig.update_layout(
        title_text='👍 Tỉ Lệ Thích vs Không Thích (Ước Tính)',
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_top_tags(df):
    """Renders a horizontal bar chart of the top 10 most used tags/keywords."""
    if df.empty or 'tags' not in df.columns:
        return None
    
    # Flatten all tags and clean them
    all_tags = []
    for tags_str in df['tags'].dropna():
        if isinstance(tags_str, str) and tags_str.strip():
            # Split by comma and strip whitespace
            video_tags = [t.strip().lower() for t in tags_str.split(',') if t.strip()]
            all_tags.extend(video_tags)
            
    if not all_tags:
        return None
        
    # Count frequencies
    tag_counts = pd.Series(all_tags).value_counts().head(10).reset_index()
    tag_counts.columns = ['Tag', 'Tần suất']
    
    fig = px.bar(
        tag_counts,
        x='Tần suất',
        y='Tag',
        orientation='h',
        title='🏷️ Top 10 Từ Khóa/Tag Được Sử Dụng Nhiều Nhất',
        labels={'Tần suất': 'Số lần sử dụng', 'Tag': 'Từ khóa'},
        color='Tần suất',
        color_continuous_scale='Sunsetdark'
    )
    fig.update_layout(
        template='plotly_dark',
        yaxis={'categoryorder': 'total ascending'},
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig

def plot_duration_performance(df):
    """Plots the average views per video by video duration ranges."""
    if df.empty or 'duration' not in df.columns:
        return None
        
    def categorize_duration(seconds):
        if pd.isna(seconds):
            return "Không rõ"
        elif seconds <= 60:
            return "⚡ Shorts (<= 1p)"
        elif seconds <= 300:
            return "⏱️ Ngắn (1p - 5p)"
        elif seconds <= 900:
            return "⏱️ Trung bình (5p - 15p)"
        elif seconds <= 1800:
            return "⏱️ Dài (15p - 30p)"
        else:
            return "🎥 Rất dài (> 30p)"
            
    df_copy = df.copy()
    df_copy['Thời Lượng Phân Loại'] = df_copy['duration'].apply(categorize_duration)
    
    perf = df_copy.groupby('Thời Lượng Phân Loại')['views'].mean().reset_index()
    
    # Define sorting order
    order = ["⚡ Shorts (<= 1p)", "⏱️ Ngắn (1p - 5p)", "⏱️ Trung bình (5p - 15p)", "⏱️ Dài (15p - 30p)", "🎥 Rất dài (> 30p)"]
    perf['sort_idx'] = perf['Thời Lượng Phân Loại'].apply(lambda x: order.index(x) if x in order else 99)
    perf = perf.sort_values('sort_idx')
    
    fig = px.bar(
        perf,
        x='Thời Lượng Phân Loại',
        y='views',
        title='⏱️ Hiệu Suất Lượt Xem Trung Bình Theo Thời Lượng',
        labels={'views': 'Lượt xem trung bình', 'Thời Lượng Phân Loại': 'Thời lượng'},
        color='views',
        color_continuous_scale='Tealgrn'
    )
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family="Inter, sans-serif")
    )
    return fig
