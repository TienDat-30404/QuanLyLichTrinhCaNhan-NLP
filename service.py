
from nlp_core import NLPEngine
from database import EventDatabase, DataExporter


class ScheduleService:
 

    def __init__(self, db_path='schedule.db'):
        self.database = EventDatabase(db_path)
        self.exporter = DataExporter(self.database)
        self.nlp_engine = NLPEngine()
    
    def add_event_from_text(self, user_input):

        nlp_result = self.nlp_engine.process(user_input)
        
        if not nlp_result['success']:
            return {
                'success': False,
                'message': nlp_result['message'],
                'event': None
            }
        
        event_dict = nlp_result['event']
        try:
            event_id = self.database.add_event(event_dict)
            event_dict['id'] = event_id
            
            return {
                'success': True,
                'message': 'Đã thêm sự kiện thành công!',
                'event': event_dict
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Lỗi lưu database: {str(e)}',
                'event': None
            }
    
    def get_events(self, filter_type='all', limit=50):
        return self.database.get_events(filter_type, limit)
    
    def get_event_by_id(self, event_id):
        return self.database.get_event_by_id(event_id)
    
    def update_event(self, event_id, event_dict):
        try:
            self.database.update_event(event_id, event_dict)
            return {
                'success': True,
                'message': 'Đã cập nhật sự kiện!'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Lỗi: {str(e)}'
            }
    
    def delete_event(self, event_id):
        try:
            self.database.delete_event(event_id)
            return {
                'success': True,
                'message': f'Đã xóa sự kiện ID {event_id}!'
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Lỗi: {str(e)}'
            }
    
    def search_events(self, keyword):
        return self.database.search_events(keyword)
    
    def get_statistics(self):
        return self.database.get_statistics()
    
    def export_json(self, filename='schedule.json'):
        try:
            count = self.exporter.export_to_json(filename)
            return {
                'success': True,
                'message': f'Đã xuất {count} sự kiện ra {filename}',
                'count': count
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Lỗi xuất file: {str(e)}',
                'count': 0
            }
    
    def export_ics(self, filename='schedule.ics'):
        try:
            count = self.exporter.export_to_ics(filename)
            return {
                'success': True,
                'message': f'Đã xuất {count} sự kiện ra {filename}',
                'count': count
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Lỗi xuất file: {str(e)}',
                'count': 0
            }
    
    def import_json(self, filename):
        try:
            count = self.exporter.import_from_json(filename)
            return {
                'success': True,
                'message': f'Đã import {count} sự kiện từ {filename}',
                'count': count
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Lỗi import: {str(e)}',
                'count': 0
            }