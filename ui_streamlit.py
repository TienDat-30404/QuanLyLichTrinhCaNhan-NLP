import streamlit as st
import pandas as pd
from datetime import datetime
import os

def apply_custom_css():
    st.markdown("""
    <style>
    .main-header {
        font-size: 32px;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 10px;
    }
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        font-weight: 600;
    }
    .event-card {
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #e0e0e0;
        margin: 10px 0;
        background-color: #f9f9f9;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

def render_sidebar():
    with st.sidebar:
        st.divider()
        page = st.radio(
            "Chọn chức năng:",
            ["Thêm sự kiện", "Danh sách sự kiện", "Tìm kiếm", "Xuất/Nhập dữ liệu"],
            label_visibility="visible"
        )
        st.divider()
        with st.expander("Hướng dẫn sử dụng"):
            st.markdown("""
            **Cách nhập sự kiện:**
            Nhập câu tiếng Việt tự nhiên, hệ thống sẽ tự động nhận diện:
            **Ví dụ:**
            - Họp nhóm 10h sáng mai ở phòng 302
            - Hẹn gặp khách 14:30 chiều nay tại văn phòng
            - Du lịch Đà Lạt 25/12/2025
            - Nhắc trước 15 phút
            """)
        st.divider()
    return page

def render_header():
    col1, _ = st.columns([4, 1])
    with col1:
        st.markdown('<p class="main-header">Trợ lý Quản lý Lịch trình Cá nhân</p>', unsafe_allow_html=True)
        st.caption("Tích hợp xử lý ngôn ngữ tự nhiên tiếng Việt")

def page_add_event(service):
    st.header(" Thêm sự kiện mới")
    st.divider()
    
    col_main, col_stats = st.columns([2, 1])
    
    with col_main:
        st.subheader("Nhập liệu tự nhiên")
        user_input = st.text_area(
            "Mô tả sự kiện của bạn:",
            height=150,
            placeholder="VD: Nhắc tôi họp nhóm lúc 10 giờ sáng mai ở phòng 302, nhắc trước 15 phút",
            help="Nhập câu tiếng Việt tự nhiên, hệ thống sẽ tự động trích xuất thông tin"
        )
        
        col_btn1, col_btn2 = st.columns([3, 1])
        with col_btn1:
            submit_button = st.button("Thêm sự kiện", type="primary", use_container_width=True)
        with col_btn2:
            if st.button("Xóa", use_container_width=True):
                st.rerun()
        
        if submit_button and user_input.strip():
            with st.spinner("Đang xử lý với NLP..."):
                result = service.add_event_from_text(user_input)
                
                if result['success']:
                    st.success("✅ " + result['message'])
                    event = result['event']
                    st.markdown("---")
                    st.subheader("Thông tin đã trích xuất:")
                    
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.info(f"**Sự kiện:** {event['event']}")
                        st.info(f"**Thời gian:** {event['start_time']}")
                        st.info(f"**Kết thúc:** {event['end_time'] if event['end_time'] else 'None'}")
                    with col_b:
                        st.info(f"**Địa điểm:** {event['location']}")
                        st.info(f"**Nhắc trước:** {event['reminder_minutes']} phút")
                else:
                    st.error("❌ " + result['message'])
        elif submit_button:
            st.warning("⚠️ Vui lòng nhập mô tả sự kiện!")
    
    with col_stats:
        st.subheader("Thống kê")
        stats = service.get_statistics()
        
        st.metric("Tổng số sự kiện", stats['total'], delta=None)
        st.metric("Sắp diễn ra", stats['upcoming'], delta=None)
        st.metric("Hôm nay", stats['today'], delta=None)
        
        st.divider()
        st.subheader("Sắp diễn ra")
        upcoming = service.get_events('upcoming', limit=5)
        
        if upcoming:
            for event in upcoming:
                st.markdown(f"**{event[1]}**")
                st.caption(f"{event[2]} | {event[4]}")
                st.divider()
        else:
            st.info("Chưa có sự kiện")

def render_events_table(service, filter_type):
    events = service.get_events(filter_type)
    
    if not events:
        st.info("Chưa có sự kiện nào!")
        return
    
    df_data = []
    for event in events:
        event_id, event_name, start_time, end_time, location, reminder_minutes, _ = event
        
        try:
            dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
            date_str = dt.strftime('%d/%m/%Y')
            time_str = dt.strftime('%H:%M')
        except:
            date_str, time_str = start_time, ""
        
        end_time_str = ""
        if end_time:
            try:
                dt_end = datetime.strptime(end_time, '%Y-%m-%dT%H:%M:%S')
                end_time_str = dt_end.strftime('%H:%M')
            except:
                end_time_str = "Lỗi format"
        
        df_data.append({
            'ID': event_id,
            'Sự kiện': event_name[:50] + '...' if len(event_name) > 50 else event_name,
            'Ngày': date_str,
            'Giờ': time_str,
            'Kết thúc': end_time_str,
            'Địa điểm': location,
            'Nhắc (phút)': reminder_minutes
        })
    
    df = pd.DataFrame(df_data)
    
    st.dataframe(
        df, 
        use_container_width=True, 
        hide_index=True,
        column_config={
            'ID': st.column_config.NumberColumn('ID', width='small'),
            'Sự kiện': st.column_config.TextColumn('Sự kiện', width='large'),
            'Kết thúc': st.column_config.TextColumn('Kết thúc', width='small', help="Giờ kết thúc sự kiện"),
        }
    )
    st.caption(f"Hiển thị {len(df_data)} sự kiện")
    
    st.divider()
    st.subheader("Xóa sự kiện")
    
    col1, _, col3 = st.columns([2, 2, 1])
    
    with col1:
        event_id_to_delete = st.number_input(
            "ID sự kiện:",
            min_value=1,
            step=1,
            value=df['ID'].iloc[0] if not df.empty else 1,
            key=f"delete_input_{filter_type}"
        )
    
    with col3:
        st.write(""), st.write(""), st.write("")
        if st.button("Xóa", type="secondary", key=f"delete_btn_{filter_type}"):
            result = service.delete_event(event_id_to_delete)
            if result['success']:
                st.success(result['message'])
                st.rerun()
            else:
                st.error(result['message'])

def page_list_events(service):
    st.header("Danh sách sự kiện")
    st.divider()
    
    tab1, tab2, tab3, tab4 = st.tabs(["Tất cả", "Sắp tới", "Hôm nay", "Đã qua"])
    
    with tab1: render_events_table(service, 'all')
    with tab2: render_events_table(service, 'upcoming')
    with tab3: render_events_table(service, 'today')
    with tab4: render_events_table(service, 'past')

def page_search(service):
    st.header("Tìm kiếm sự kiện")
    st.divider()
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        keyword = st.text_input(
            "Từ khóa:",
            placeholder="VD: họp, phòng 302, gặp khách...",
            key="search_input"
        )
    
    with col2:
        st.write(""), st.write("") 
        search_btn = st.button("🔎 Tìm", type="primary", use_container_width=True)
    
    if search_btn and keyword:
        with st.spinner("Đang tìm kiếm..."):
            results = service.search_events(keyword)
            
            if results:
                st.success(f"✅ Tìm thấy **{len(results)}** kết quả cho '{keyword}'")
                st.divider()
                
                for event in results:
                    event_id, event_name, start_time, end_time, location, reminder_minutes, _ = event
                    
                    end_time_display = ""
                    if end_time:
                        try:
                            dt_end = datetime.strptime(end_time, '%Y-%m-%dT%H:%M:%S')
                            end_time_display = f" - {dt_end.strftime('%H:%M')}"
                        except:
                            pass
                        
                    with st.container():
                        col_a, col_b = st.columns([4, 1])
                        
                        with col_a:
                            st.markdown(f"### 📌 {event_name}")
                            col_info1, col_info2, col_info3 = st.columns(3)
                            with col_info1: st.write(f"**ID:** {event_id}")
                            with col_info2: st.write(f"{start_time}{end_time_display}")
                            with col_info3: st.write(f"{location}")
                        
                        with col_b:
                            if st.button("Xóa", key=f"del_{event_id}", help="Xóa sự kiện"):
                                result = service.delete_event(event_id)
                                if result['success']:
                                    st.success("Đã xóa!")
                                    st.rerun()
                                else:
                                    st.error(result['message'])
                        st.divider()
            else:
                st.warning(f"⚠️ Không tìm thấy kết quả cho '{keyword}'")

def page_export_import(service):
    st.header(" Xuất & Nhập dữ liệu")
    st.divider()
    
    st.subheader("Xuất dữ liệu")
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Xuất JSON**")
        st.caption("Định dạng JSON dễ đọc, chia sẻ")
        
        if st.button("Xuất JSON", use_container_width=True, type="primary"):
            result = service.export_json('schedule.json')
            if result['success']:
                st.success(result['message'])
                try:
                    with open('schedule.json', 'r', encoding='utf-8') as f: json_data = f.read()
                    st.download_button(
                        label="Tải xuống", data=json_data, file_name='schedule.json',
                        mime='application/json', use_container_width=True
                    )
                except: pass
            else: st.error(result['message'])
    
    with col2:
        st.write("**Xuất iCalendar (.ics)**")
        st.caption("Import vào Google Calendar, Outlook")
        
        if st.button("Xuất ICS", use_container_width=True):
            result = service.export_ics('schedule.ics')
            if result['success']:
                st.success(result['message'])
                try:
                    with open('schedule.ics', 'r', encoding='utf-8') as f: ics_data = f.read()
                    st.download_button(
                        label="Tải xuống", data=ics_data, file_name='schedule.ics',
                        mime='text/calendar', use_container_width=True
                    )
                except: pass
            else: st.error(result['message'])
    
    st.divider()
    
    st.subheader("Nhập dữ liệu")
    st.write("Upload file JSON để import dữ liệu")
    
    uploaded_file = st.file_uploader(
        "Chọn file JSON:", type=['json'], help="File JSON đã xuất từ ứng dụng"
    )
    
    if uploaded_file:
        if st.button("Import", type="primary"):
            temp_path = 'temp_import.json'
            with open(temp_path, 'wb') as f: f.write(uploaded_file.getbuffer())
            
            result = service.import_json(temp_path)
            if result['success']:
                st.success(result['message'])
                if os.path.exists(temp_path): os.remove(temp_path)
                st.rerun()
            else:
                st.error(result['message'])
                if os.path.exists(temp_path): os.remove(temp_path)

    st.divider()
    
    st.subheader("Preview dữ liệu")
    events = service.get_events('all', limit=10)
    
    if events:
        preview_data = []
        for event in events:
            event_name = event[1][:40] + '...' if len(event[1]) > 40 else event[1]
            preview_data.append({
                'ID': event[0],
                'Sự kiện': event_name,
                'Thời gian': event[2],
                'Địa điểm': event[4],
                'end time' : event[3]
            })
        
        st.dataframe(preview_data, use_container_width=True, hide_index=True)
        stats = service.get_statistics()
        st.caption(f"Hiển thị 10/{stats['total']} sự kiện")
    else:
        st.info("Chưa có dữ liệu")