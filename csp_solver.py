import math
from datetime import datetime

def haversine(lat1, lon1, lat2, lon2):
    """Menghitung jarak dalam km menggunakan formula Haversine"""
    R = 6371.0
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlon = lon2_rad - lon1_rad
    dlat = lat2_rad - lat1_rad
    
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    distance = R * c
    return distance

def get_travel_time(lat1, lon1, lat2, lon2, speed_kmh=30):
    """Menghitung estimasi waktu tempuh dalam menit (asumsi rata-rata kecepatan kota 30km/jam)"""
    dist = haversine(lat1, lon1, lat2, lon2)
    return math.ceil((dist / speed_kmh) * 60)

def time_to_minutes(time_str):
    """Mengubah format HH:MM ke total menit"""
    t = datetime.strptime(time_str, "%H:%M")
    return t.hour * 60 + t.minute

def minutes_to_time(minutes):
    """Mengubah total menit ke format HH:MM"""
    h = int(minutes // 60) % 24
    m = int(minutes % 60)
    return f"{h:02d}:{m:02d}"

class CSPSolver:
    def __init__(self, start_time_str, end_time_str, start_location):
        self.start_time = time_to_minutes(start_time_str)
        self.end_time = time_to_minutes(end_time_str)
        self.start_location = start_location # dict: {'lat': x, 'lon': y, 'name': 'Lokasi Mulai'}
        self.states_explored = 0
        self.conflicts = 0
        self.best_itinerary = []

    def solve(self, destinations):
        """
        destinations: list of dict dengan keys id, name, open_time, close_time, duration, lat, lon
        """
        self.states_explored = 0
        self.conflicts = 0
        self.best_itinerary = []
        
        # Mulai pencarian backtrack
        self.backtrack(self.start_time, self.start_location, destinations, [])
        return self.best_itinerary

    def backtrack(self, current_time, current_location, unvisited, itinerary):
        self.states_explored += 1
        
        # Track itinerary terpanjang (jika tidak semua destinasi bisa dikunjungi, tampilkan yang paling banyak)
        if len(itinerary) > len(self.best_itinerary):
            self.best_itinerary = list(itinerary)
            
        # Base Case: semua destinasi yang dipilih sudah dikunjungi
        if not unvisited:
            return True 
            
        # Heuristik: Pilih destinasi terdekat terlebih dahulu (Nearest Neighbor)
        # Ini berfungsi sebagai Value Ordering heuristic pada CSP
        unvisited_sorted = sorted(unvisited, key=lambda d: get_travel_time(current_location['lat'], current_location['lon'], d['lat'], d['lon']))
        
        for dest in unvisited_sorted:
            travel_time = get_travel_time(current_location['lat'], current_location['lon'], dest['lat'], dest['lon'])
            arrival_time = current_time + travel_time
            
            # Time Windows Constraint: Tunggu jika datang sebelum jam buka
            start_visit_time = max(arrival_time, dest['open_time'])
            finish_visit_time = start_visit_time + dest['duration']
            
            # Mengecek apakah memenuhi batasan waktu tutup dan batas akhir tour
            if finish_visit_time <= dest['close_time'] and finish_visit_time <= self.end_time:
                new_itinerary = itinerary + [{
                    'id': dest['id'],
                    'name': dest['name'],
                    'travel_time_mins': travel_time,
                    'arrival_time': minutes_to_time(arrival_time),
                    'start_visit_time': minutes_to_time(start_visit_time),
                    'finish_visit_time': minutes_to_time(finish_visit_time),
                    'wait_time_mins': start_visit_time - arrival_time
                }]
                
                remaining = [d for d in unvisited if d['id'] != dest['id']]
                
                # Rekursi
                if self.backtrack(finish_visit_time, dest, remaining, new_itinerary):
                    return True
            else:
                # Terjadi Constraint Violation (Konflik)
                self.conflicts += 1
                
        return False
