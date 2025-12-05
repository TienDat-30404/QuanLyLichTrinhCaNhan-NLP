import sqlite3
import json
from datetime import datetime
import os

class EventDatabase:
    def __init__(self, db_path='schedule.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Khởi tạo bảng events nếu chưa tồn tại"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                location TEXT,
                reminder_minutes INTEGER DEFAULT 15,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_event(self, event_dict):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO events (event, start_time, end_time, location, reminder_minutes)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            event_dict['event'],
            event_dict['start_time'],
            event_dict.get('end_time'),
            event_dict['location'],
            event_dict['reminder_minutes']
        ))
        
        event_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return event_id
    
    def get_events(self, filter_type='all', limit=50):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        today = datetime.now().strftime('%Y-%m-%d')
        
        if filter_type == 'today':
            query = '''
                SELECT * FROM events 
                WHERE date(start_time) = ? 
                ORDER BY start_time
            '''
            cursor.execute(query, (today,))
        elif filter_type == 'upcoming':
            query = '''
                SELECT * FROM events 
                WHERE start_time >= ? 
                ORDER BY start_time 
                LIMIT ?
            '''
            cursor.execute(query, (now, limit))
        
        elif filter_type == 'past':
            query = '''
                SELECT * FROM events 
                WHERE start_time < ? 
                ORDER BY start_time DESC 
                LIMIT ?
            '''
            cursor.execute(query, (now, limit))
        
        else: 
            query = '''
                SELECT * FROM events 
                ORDER BY start_time DESC 
                LIMIT ?
            '''
            cursor.execute(query, (limit,))
        
        events = cursor.fetchall()
        conn.close()
        
        return events
    
    def get_event_by_id(self, event_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM events WHERE id = ?', (event_id,))
        event = cursor.fetchone()
        
        conn.close()
        return event
    
    def update_event(self, event_id, event_dict):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE events 
            SET event=?, start_time=?, end_time=?, location=?, reminder_minutes=?
            WHERE id=?
        ''', (
            event_dict['event'],
            event_dict['start_time'],
            event_dict.get('end_time'),
            event_dict['location'],
            event_dict['reminder_minutes'],
            event_id
        ))
        
        conn.commit()
        conn.close()
    
    def delete_event(self, event_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM events WHERE id = ?', (event_id,))
        conn.commit()
        conn.close()
    
    def search_events(self, keyword):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = '''
            SELECT * FROM events 
            WHERE LOWER(event) LIKE ? OR LOWER(location) LIKE ?
            ORDER BY start_time DESC
        '''
        
        pattern = f'%{keyword.lower()}%'
        cursor.execute(query, (pattern, pattern))
        
        events = cursor.fetchall()
        conn.close()
        
        return events
    
    def get_statistics(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute('SELECT COUNT(*) FROM events')
        total = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM events WHERE start_time >= ?', (now,))
        upcoming = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM events WHERE date(start_time) = ?', (today,))
        today_count = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM events WHERE start_time < ?', (now,))
        past = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'total': total,
            'upcoming': upcoming,
            'today': today_count,
            'past': past
        }


class DataExporter:
    def __init__(self, database):
        self.database = database
    
    def export_to_json(self, filename='schedule.json'):
        events = self.database.get_events('all', limit=1000)
        events_list = []
        for event in events:
            events_list.append({
                'id': event[0],
                'event': event[1],
                'start_time': event[2],
                'end_time': event[3],
                'location': event[4],
                'reminder_minutes': event[5],
                'created_at': event[6]
            })
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(events_list, f, ensure_ascii=False, indent=2)
        
        return len(events_list)
    
    def export_to_ics(self, filename='schedule.ics'):
        """Xuất dữ liệu ra file iCalendar (.ics)"""
        events = self.database.get_events('all')
        
        ics_content = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Schedule Assistant//EN",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH"
        ]
        
        event_count = 0
        for event in events:
            event_id, event_name, start_time, end_time, location, reminder_minutes, created_at = event
            
            try:
                # Chuyển đổi start_time
                if 'T' in start_time:
                    dt_start = datetime.strptime(start_time, '%Y-%m-%dT%H:%M:%S')
                else:
                    dt_start = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
                
                # Chuyển đổi end_time
                if end_time:
                    if 'T' in end_time:
                        dt_end = datetime.strptime(end_time, '%Y-%m-%dT%H:%M:%S')
                    else:
                        dt_end = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
                else:
                    # Nếu không có end_time, mặc định thêm 1 giờ
                    from datetime import timedelta
                    dt_end = dt_start + timedelta(hours=1)
                
                # Format theo chuẩn iCalendar (YYYYMMDDTHHmmSS)
                dtstart = dt_start.strftime('%Y%m%dT%H%M%S')
                dtend = dt_end.strftime('%Y%m%dT%H%M%S')
                dtstamp = datetime.now().strftime('%Y%m%dT%H%M%S')
                
                # Tạo UID duy nhất
                uid = f"event-{event_id}-{dtstamp}@schedule-assistant"
                
                # Thêm sự kiện vào ICS
                ics_content.extend([
                    "BEGIN:VEVENT",
                    f"UID:{uid}",
                    f"DTSTAMP:{dtstamp}",
                    f"DTSTART:{dtstart}",
                    f"DTEND:{dtend}",
                    f"SUMMARY:{event_name}",
                    f"LOCATION:{location if location else ''}",
                    f"DESCRIPTION:Sự kiện được tạo từ Schedule Assistant",
                    "STATUS:CONFIRMED",
                    "TRANSP:OPAQUE"
                ])
                
                # Thêm ALARM (nhắc nhở) nếu có
                if reminder_minutes and reminder_minutes > 0:
                    ics_content.extend([
                        "BEGIN:VALARM",
                        "ACTION:DISPLAY",
                        f"DESCRIPTION:Nhắc nhở: {event_name}",
                        f"TRIGGER:-PT{reminder_minutes}M",
                        "END:VALARM"
                    ])
                
                ics_content.append("END:VEVENT")
                
                event_count += 1
                
            except Exception as e:
                print(f"Lỗi xử lý sự kiện ID {event_id}: {str(e)}")
                continue
        
        ics_content.append("END:VCALENDAR")
        
        # Ghi file
        with open(filename, 'w', encoding='utf-8') as f:
            f.write('\n'.join(ics_content))
        
        return event_count
    
    def import_from_json(self, filename):
        if not os.path.exists(filename):
            raise FileNotFoundError(f"File {filename} không tồn tại")
        
        with open(filename, 'r', encoding='utf-8') as f:
            events_list = json.load(f)
        
        count = 0
        for event_data in events_list:
            try:
                event_dict = {
                    'event': event_data['event'],
                    'start_time': event_data['start_time'],
                    'end_time': event_data.get('end_time'),
                    'location': event_data['location'],
                    'reminder_minutes': event_data.get('reminder_minutes', 15)
                }
                self.database.add_event(event_dict)
                count += 1
            except Exception as e:
                print(f"Lỗi import sự kiện: {str(e)}")
                continue
        return count