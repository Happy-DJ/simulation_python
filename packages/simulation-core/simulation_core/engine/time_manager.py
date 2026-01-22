from datetime import datetime, timedelta


class TimeManager:
    def __init__(self, start_time=None):
        self.start_time = start_time or datetime(2025, 3, 10, 0, 0, 0)
        self.current_seconds = 0
        
    def set_time(self, seconds):
        self.current_seconds = seconds
        
    def get_current_time(self):
        return self.start_time + timedelta(seconds=self.current_seconds)
        
    def get_formatted_time(self):
        return self.get_current_time().strftime("%Y-%m-%d %H:%M:%S")
        
    def get_seconds(self):
        return self.current_seconds
        
    def seconds_to_datetime(self, seconds):
        return self.start_time + timedelta(seconds=seconds)
        
    def datetime_to_seconds(self, dt):
        return int((dt - self.start_time).total_seconds())
