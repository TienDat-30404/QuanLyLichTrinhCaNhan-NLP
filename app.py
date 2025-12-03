import streamlit as st
from datetime import datetime, timedelta
from service import ScheduleService
from ui_streamlit import (apply_custom_css, render_header,render_sidebar,page_add_event, page_list_events,page_search,page_export_import,)

def init_session_state():
    if "service" not in st.session_state:
        st.session_state.service = ScheduleService()
    if "page" not in st.session_state:
        st.session_state.page = "Thêm sự kiện"
    if "last_reminder_check" not in st.session_state:
        st.session_state.last_reminder_check = datetime.min

def check_for_reminders(service):
    upcoming_events = service.database.get_events(filter_type="upcoming", limit=10)
    now = datetime.now()

    for event_tuple in upcoming_events:
        event_id, event_name, start_time_str, _, _, reminder_minutes, _ = event_tuple
        try:
            start_dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:  
                start_dt = datetime.strptime(start_time_str, "%Y-%m-%dT%H:%M:%S")
            except ValueError:
                continue
        reminder_time = start_dt - timedelta(minutes=reminder_minutes)
        if reminder_time <= now < start_dt:
            st.toast(f"NHẮC NHỞ: Sự kiện **{event_name}** sắp bắt đầu!")

def main():
    st.set_page_config(
        page_title="Trợ lý Lịch trình - NLP Tiếng Việt",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={
            "Get Help": None,
            "Report a bug": None,
            "About": """
            **Tích hợp NLP tiếng Việt**
            Ứng dụng sử dụng 5 components xử lý ngôn ngữ:
            1. Tiền xử lý tiếng Việt
            2. Trích xuất thực thể (NER)
            3. Rule-based extraction
            4. Phân tích thời gian
            5. Hợp nhất & validate
            """,
        },
    )
    init_session_state()
    apply_custom_css()
    render_header()
    st.divider()
    page = render_sidebar()
    service = st.session_state.service
    now = datetime.now()
    time_since_last_check = now - st.session_state.last_reminder_check
    if time_since_last_check >= timedelta(seconds=60):
        check_for_reminders(service)
        st.session_state.last_reminder_check = now

    if page == "Thêm sự kiện":
        page_add_event(service)
    elif page == "Danh sách sự kiện":
        page_list_events(service)
    elif page == "Tìm kiếm":
        page_search(service)
    elif page == "Xuất/Nhập dữ liệu":
        page_export_import(service)

if __name__ == "__main__":
    main()
