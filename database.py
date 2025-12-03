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
        events = self.database.get_events('all', limit=1000)
        ics_content = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Schedule Assistant//EN",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH",
        ]
        
        for event in events:
            event_id, event_name, start_time, end_time, location, reminder_minutes, _ = event
            
            try:
                start_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
                start_ics = start_dt.strftime('%Y%m%dT%H%M%S')
                
                if end_time:
                    end_dt = datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S')
                else:
                    end_dt = start_dt.replace(hour=start_dt.hour + 1)
                end_ics = end_dt.strftime('%Y%m%dT%H%M%S')
                
                ics_content.extend([
                    "BEGIN:VEVENT",
                    f"UID:{event_id}@scheduleassistant.local",
                    f"DTSTART:{start_ics}",
                    f"DTEND:{end_ics}",
                    f"SUMMARY:{event_name}",
                    f"LOCATION:{location}",
                    f"DESCRIPTION:Nhắc nhở trước {reminder_minutes} phút",
                    "STATUS:CONFIRMED",
                    "END:VEVENT",
                ])
            except:
                continue
        
        ics_content.append("END:VCALENDAR")
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write('\n'.join(ics_content))
        
        return len([e for e in events])
    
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