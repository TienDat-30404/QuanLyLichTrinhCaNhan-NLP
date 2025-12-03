import re
from datetime import datetime, timedelta
from dateutil import parser as date_parser

try:
    from underthesea import word_tokenize, pos_tag, ner
    UNDERTHESEA_AVAILABLE = True
    print("✅ Underthesea đã được tải thành công")
except ImportError:
    print("⚠️ CẢNH BÁO: Chưa cài Underthesea! Chỉ sử dụng Rule-based.")
    UNDERTHESEA_AVAILABLE = False

class VietnameseProcessor:

    VIETNAMESE_MAP = {
        'à': 'a', 'á': 'a', 'ả': 'a', 'ã': 'a', 'ạ': 'a', 'ă': 'a', 'ằ': 'a', 'ắ': 'a', 'ẳ': 'a', 'ẵ': 'a', 'ặ': 'a',
        'â': 'a', 'ầ': 'a', 'ấ': 'a', 'ẩ': 'a', 'ẫ': 'a', 'ậ': 'a', 'đ': 'd', 'è': 'e', 'é': 'e', 'ẻ': 'e', 'ẽ': 'e',
        'ẹ': 'e', 'ê': 'e', 'ề': 'e', 'ế': 'e', 'ể': 'e', 'ễ': 'e', 'ệ': 'e', 'ì': 'i', 'í': 'i', 'ỉ': 'i', 'ĩ': 'i',
        'ị': 'i', 'ò': 'o', 'ó': 'o', 'ỏ': 'o', 'õ': 'o', 'ọ': 'o', 'ô': 'o', 'ồ': 'o', 'ố': 'o', 'ổ': 'o', 'ỗ': 'o',
        'ộ': 'o', 'ơ': 'o', 'ờ': 'o', 'ớ': 'o', 'ở': 'o', 'ỡ': 'o', 'ợ': 'o', 'ù': 'u', 'ú': 'u', 'ủ': 'u', 'ũ': 'u',
        'ụ': 'u', 'ư': 'u', 'ừ': 'u', 'ứ': 'u', 'ử': 'u', 'ữ': 'u', 'ự': 'u', 'ỳ': 'y', 'ý': 'y', 'ỷ': 'y', 'ỹ': 'y',
        'ỵ': 'y',
    }

    @classmethod
    def named_entity_recognition(cls, text):
        if UNDERTHESEA_AVAILABLE:
            try:
                return ner(text)
            except Exception as e:
                return []
        return []

    @classmethod
    def remove_accents(cls, text):
        if not text:
            return ""
        text = text.lower()
        for viet, latin in cls.VIETNAMESE_MAP.items():
            text = text.replace(viet, latin)
        return text.strip()

    @classmethod
    def normalize(cls, text):
        if not text:
            return ""
        text = text.lower().strip()
        text = re.sub(r'\s+', ' ', text)
        return text

    @classmethod
    def preprocess(cls, text):
        return {
            'original': text,
            'normalized': cls.normalize(text),
            'no_accent': cls.remove_accents(cls.normalize(text)),
            'ner_tags': cls.named_entity_recognition(text)
        }

class ModelBasedExtractor:
    
    @classmethod
    def extract_location_from_ner(cls, preprocessed):
        if not UNDERTHESEA_AVAILABLE:
            return None
        ner_tags = preprocessed.get('ner_tags', [])
        if not ner_tags:
            return None
        locations = []
        current_location = []
        
        for item in ner_tags:
            if isinstance(item, tuple) and len(item) >= 2:
                word, tag = item[0], item[1]
            else:
                continue
            
            if 'LOC' in tag:
                current_location.append(word)
            else:
                if current_location:
                    locations.append(' '.join(current_location))
                    current_location = []
        
        if current_location:
            locations.append(' '.join(current_location))
        
        return max(locations, key=len) if locations else None

class RuleExtractor:
    
    EVENT_KEYWORDS = {
        'hop': ['họp nhóm', 'họp', 'meeting', 'cuộc họp', 'hop nhom'],
        'hen': ['hẹn', 'gặp', 'phỏng vấn'],
        'du_lich': ['du lịch', 'đi chơi', 'tour'],
        'hoc': ['học', 'lớp', 'khóa học'],
        'y_te': ['khám răng', 'uống thuốc', 'khám'],
        'lam_viec': ['báo cáo', 'làm báo cáo', 'thuyết trình', 'nộp bài'],
        'giai_tri': ['xem phim', 'xem bóng đá', 'đi bơi', 'tiệc tất niên', 'sinh nhật'],
        'ca_nhan': ['gọi điện', 'thăm nhà', 'dọn dẹp', 'kiểm tra email'],
    }
    
    STOP_WORDS_FOR_EVENT = ['lúc', 'vào', 'ở', 'tại', 'với', 'cùng', 'sau', 'trước', 'ngày', 'thứ', 'chiều', 'sáng', 'tối', 'mai']

    @classmethod
    def _get_pos_tags(cls, text):
        if UNDERTHESEA_AVAILABLE:
            try:
                return pos_tag(text)
            except Exception:
                return []
        return [(word, 'UNK') for word in text.split()]

    @classmethod
    def extract_event(cls, preprocessed):
        text_no_accent = preprocessed['no_accent']
        text_original = preprocessed['original']
        
        best_event_name = None
        
        for category, keywords in cls.EVENT_KEYWORDS.items():
            for keyword in keywords:
                keyword_clean = VietnameseProcessor.remove_accents(keyword)
                
                if keyword_clean in text_no_accent:
                    best_event_name = keyword
                    break
            if best_event_name:
                break
        
        if not best_event_name:
            tags = cls._get_pos_tags(text_original)
            
            for i, (word, tag) in enumerate(tags):
                word_lower = word.lower()
                
                if tag in ('V', 'N') and word_lower not in ['tôi', 'mình', 'nhắc', 'việc', 'bạn'] and word_lower not in cls.STOP_WORDS_FOR_EVENT:
                    
                    event_words = [word]
                    for j in range(1, 4): 
                        if i + j < len(tags):
                            next_word, next_tag = tags[i + j]
                            if next_word.lower() in cls.STOP_WORDS_FOR_EVENT or next_tag in ('E', 'P', 'CH'):
                                break
                            event_words.append(next_word)
                    
                    best_event_name = ' '.join(event_words)
                    break
        
        if best_event_name:
            return re.sub(r'[.,;:]$', '', best_event_name).strip().capitalize()

        words = text_original.split()[:3]
        return ' '.join(words) if words else "Sự kiện"
    
    @classmethod
    def extract_location_rule(cls, preprocessed):
      
        text = preprocessed['no_accent']
        text_original = preprocessed['normalized'] 
        location_delimiter_keywords = 'lúc|vào|nhac|keo dai|keo|dai|trong|den|đến|phut|phút|tieng|giờ|ruoi|rưỡi'
        
        loc_match_iter = re.finditer(
            r'(tai|o|tại|ở)\s+(.+?)(?=\s*(?:' + location_delimiter_keywords + r'|\.|\Z))', 
            text
        )

        loc_candidates = list(loc_match_iter)
        
        if loc_candidates:
            loc_match = loc_candidates[-1]
            
            start_pos = loc_match.span(2)[0]
            end_pos = loc_match.span(2)[1]
            
            location_original = text_original[start_pos:end_pos].strip().split()
            
            return ' '.join(location_original[:5]).capitalize()
        
        room_match = re.search(r'phong\s*(\d+[A-Za-z]*)', text)
        if room_match:
            return f"Phòng {room_match.group(1)}"
        
        if 'van phong chinh' in text:
            return "Văn phòng chính"
        if 'cong ty' in text or 'van phong' in text:
            return "Văn phòng"
        
        return None 

    @classmethod
    def extract_reminder(cls, preprocessed):
        text = preprocessed['no_accent']
        
        patterns = [
            r'(nhac|nhac nho)\s*(\d+)\s*(phut|phút)',
            r'(truoc|trước)\s*(\d+)\s*(phut|phút)',
            r'(\d+)\s*gio\s*(truoc|trước)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                value = int(match.group(2))
                if 'gio' in match.group(0): 
                    return value * 60
                return value
        
        return 15 


class TimeAnalyzer:

    @classmethod
    def _extract_date(cls, text, original_text):
        today = datetime.now()
        if 'hom nay' in text:
            return today.strftime('%Y-%m-%d')
        if 'mai' in text:
            return (today + timedelta(days=1)).strftime('%Y-%m-%d')
        if 'tuan sau' in text:
            return (today + timedelta(days=7)).strftime('%Y-%m-%d')

        weekdays = {
            'thu hai': 0, 't2': 0, 
            'thu ba': 1, 't3': 1, 
            'thu tu': 2, 't4': 2, 
            'thu nam': 3, 't5': 3, 
            'thu sau': 4, 't6': 4, 
            'thu bay': 5, 't7': 5, 
            'chu nhat': 6, 'cn': 6
        }
        for day_name, day_num in weekdays.items():
            if day_name in text:
                days_ahead = day_num - today.weekday()
                if days_ahead <= 0:
                    days_ahead += 7
                return (today + timedelta(days=days_ahead)).strftime('%Y-%m-%d')
        
        date_match_full = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', text)
        if date_match_full:
            day, month, year = date_match_full.groups()
            return f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        date_match_no_year = re.search(r'(ngay|ngay)\s*(\d{1,2})[/-](\d{1,2})', text)
        if date_match_no_year:
            day, month = date_match_no_year.groups()[1:]
            day, month = int(day), int(month)
            year = today.year
            try:
                target_date = datetime(year, month, day)
                if target_date < today and abs((target_date - today).days) > 30:
                     year += 1
                return f"{year}-{month:02d}-{day:02d}"
            except ValueError:
                 pass
            
        try:
            parsed_date = date_parser.parse(original_text, fuzzy=True, default=today)
            if parsed_date.date() != today.date() or parsed_date.year != today.year:
                 if parsed_date.hour == today.hour and parsed_date.minute == today.minute:
                     return today.strftime('%Y-%m-%d')
                 return parsed_date.strftime('%Y-%m-%d')
        except:
            pass
        
        return today.strftime('%Y-%m-%d') 

    @classmethod
    def extract_time(cls, preprocessed):
        text = preprocessed['no_accent']
        hour = 10 
        minute = 0
        
        time_match = re.search(r'(\d{1,2})[h:](\d{2})', text)
        
        half_match = re.search(r'(\d{1,2})\s*(?:h|gio|giờ)?\s*ruoi', text) 
        
        hour_match = re.search(r'(\d{1,2})\s*(h|gio|giờ)', text)

        
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2))
        elif half_match:
            hour = int(half_match.group(1))
            minute = 30 
        elif hour_match:
            hour = int(hour_match.group(1))
            minute = 0


        if 'sang' in text:
            if 12 < hour <= 24:
                hour -= 12
        elif 'chieu' in text or 'toi' in text:
            if 1 <= hour < 12: 
                hour += 12
        
        date_str = cls._extract_date(text, preprocessed['original'])
        
        return {
            'hour': hour,
            'minute': minute,
            'date': date_str
        }

    @classmethod
    def extract_duration_or_end_time(cls, preprocessed):
        text = preprocessed['no_accent']
        
        end_time_match = re.search(r'(den|đến)\s*(\d{1,2})[h:]?(\d{2})?', text)
        
        if end_time_match:
            end_hour = int(end_time_match.group(2))
            end_minute = int(end_time_match.group(3)) if end_time_match.group(3) else 0 
            
            if ('chieu' in text or 'toi' in text) and (1 <= end_hour < 12):
                 end_hour += 12
            
            return {'type': 'end_time', 'hour': end_hour, 'minute': end_minute}

        duration_half_match = re.search(r'(keo dai|trong)\s*(\d+)\s*(tieng|giờ)\s*ruoi', text)
        
        if duration_half_match:
            value = int(duration_half_match.group(2))
            return {'type': 'duration', 'minutes': value * 60 + 30}

        duration_hour_minute_match = re.search(r'(keo dai|trong)\s*(\d+)\s*(tieng|giờ)\s*(\d+)\s*(phut|phút)', text)
        
        if duration_hour_minute_match:
            hours = int(duration_hour_minute_match.group(2))
            minutes = int(duration_hour_minute_match.group(4))
            return {'type': 'duration', 'minutes': hours * 60 + minutes}
        
        duration_match = re.search(r'(keo dai|trong)\s*(\d+)\s*(tieng|giờ|phut|phút)', text)
        
        if duration_match:
            value = int(duration_match.group(2))
            unit = duration_match.group(3)
            
            if 'tieng' in unit or 'giờ' in unit:
                return {'type': 'duration', 'minutes': value * 60}
            elif 'phut' in unit:
                return {'type': 'duration', 'minutes': value}
                
        return None

    @staticmethod
    def parse_to_datetime(time_dict):
        try:
            date_str = time_dict['date']
            hour = time_dict['hour']
            minute = time_dict['minute']
            
            datetime_str = f"{date_str} {hour:02d}:{minute:02d}:00"
            return datetime.strptime(datetime_str, '%Y-%m-%d %H:%M:%S')
        except Exception as e:
            raise ValueError(f"Lỗi parse thời gian: {str(e)}")

    @staticmethod
    def validate_datetime(dt):
        now = datetime.now()
        
        if dt < now - timedelta(minutes=5):
            return False, "Thời gian đã qua"
        
        if dt > now + timedelta(days=365):
            return False, "Thời gian quá xa (>1 năm)"
        
        return True, "OK"

class ResultMerger:

    @staticmethod
    def merge_and_validate(event, time_dict, location_ner, location_rule, reminder_minutes, duration_info):
        
        if location_rule and ("Phòng" in location_rule or "Văn phòng" in location_rule):
             final_location = location_rule
        else:
             final_location = location_ner or location_rule or "chưa xác định"

        try:
            dt_start = TimeAnalyzer.parse_to_datetime(time_dict)
        except ValueError as e:
            return None, f"Lỗi định dạng thời gian: {str(e)}"
        
        is_valid, message = TimeAnalyzer.validate_datetime(dt_start)
        if not is_valid:
            print(f"⚠️ Cảnh báo: {message}")
            
        dt_end = None
        
        if duration_info:
            if duration_info['type'] == 'duration':
                dt_end = dt_start + timedelta(minutes=duration_info['minutes'])
            elif duration_info['type'] == 'end_time':
                date_str = dt_start.strftime('%Y-%m-%d')
                end_time_dict = {
                    'date': date_str, 
                    'hour': duration_info['hour'], 
                    'minute': duration_info['minute']
                }
                dt_end = TimeAnalyzer.parse_to_datetime(end_time_dict)
                
                if dt_end < dt_start:
                    dt_end += timedelta(days=1)
                
        event_dict = {
            'event': event,
            'start_time': dt_start.strftime('%Y-%m-%dT%H:%M:%S'), 
            'end_time': dt_end.strftime('%Y-%m-%dT%H:%M:%S') if dt_end else None, 
            'location': final_location,
            'reminder_minutes': reminder_minutes
        }
        
        return event_dict, "Thành công"

class NLPEngine:

    @staticmethod
    def process(user_input):
        
        preprocessed = VietnameseProcessor.preprocess(user_input)
        
        location_ner = ModelBasedExtractor.extract_location_from_ner(preprocessed)
        
        event = RuleExtractor.extract_event(preprocessed)
        location_rule = RuleExtractor.extract_location_rule(preprocessed)
        reminder = RuleExtractor.extract_reminder(preprocessed)
        
        time_dict = TimeAnalyzer.extract_time(preprocessed)
        duration_info = TimeAnalyzer.extract_duration_or_end_time(preprocessed) 
        
        event_dict, message = ResultMerger.merge_and_validate(
            event, 
            time_dict,
            location_ner,
            location_rule,
            reminder,
            duration_info
        )
        
        return {
            'success': event_dict is not None,
            'message': message,
            'event': event_dict,
            'debug_info': {
                'preprocessed': preprocessed['no_accent'],
                'time_parsed': time_dict,
                'duration_info': duration_info,
                'location_ner': location_ner,
                'location_rule': location_rule,
                'underthesea_enabled': UNDERTHESEA_AVAILABLE
            }
        }