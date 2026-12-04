import http.server
import socketserver
import urllib.parse
import sqlite3
import json
import csv
import io
import os
import sys
from datetime import datetime, timezone, timedelta

# Set Timezone to IST (Indian Standard Time: UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

def get_now():
    return datetime.now(IST)

PORT = int(os.environ.get("PORT", 8000))
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(DIRECTORY, "atmoquant.db")

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS your_table (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id TEXT DEFAULT 'ATMO-01',
            date TEXT,
            time TEXT,
            temperature REAL,
            humidity REAL,
            latitude REAL,
            longitude REAL
        )
    ''')
    conn.commit()

    # Migrate existing database if device_id column is missing
    c.execute('PRAGMA table_info(your_table)')
    cols = [row[1] for row in c.fetchall()]
    if 'device_id' not in cols:
        c.execute("ALTER TABLE your_table ADD COLUMN device_id TEXT DEFAULT 'ATMO-01'")
        c.execute("UPDATE your_table SET device_id = 'ATMO-01' WHERE device_id IS NULL OR device_id = ''")
        conn.commit()

    c.execute('SELECT COUNT(*) FROM your_table')
    count = c.fetchone()[0]
    if count == 0:
        print("[DB] Initializing fresh database with seed demo data...")
        now = get_now()
        demo_points = [
            (22.5726, 88.3639, "Kolkata Central"),
            (22.5855, 88.4200, "Salt Lake"),
            (22.5867, 88.4756, "New Town"),
            (22.5958, 88.2636, "Howrah"),
            (22.4989, 88.3712, "Jadavpur"),
            (22.6520, 88.4463, "Airport Area"),
            (22.5280, 88.3650, "Ballygunge"),
            (22.5355, 88.3470, "Alipore")
        ]

        seed_dates = [
            (now - timedelta(days=4)).strftime("%Y-%m-%d"),
            (now - timedelta(days=3)).strftime("%Y-%m-%d"),
            (now - timedelta(days=2)).strftime("%Y-%m-%d"),
            (now - timedelta(days=1)).strftime("%Y-%m-%d"),
            now.strftime("%Y-%m-%d"),
        ]

        records = []
        for d_idx, d_str in enumerate(seed_dates):
            base_temp = 27.0 + (d_idx % 4) * 1.5
            base_hum = 65.0 - (d_idx % 3) * 3.0
            for hour in range(8, 20, 2):
                t_str = f"{hour:02d}:00:00"
                temp = round(base_temp + (hour - 8) * 0.8, 1)
                hum = round(base_hum - (hour - 8) * 1.2, 1)
                loc = demo_points[(d_idx * 2 + hour // 2) % len(demo_points)]
                records.append((d_str, t_str, temp, hum, loc[0], loc[1]))

        curr_date = now.strftime("%Y-%m-%d")
        curr_time = now.strftime("%H:%M:%S")
        records.append((curr_date, curr_time, 28.5, 62.0, 22.5726, 88.3639))

        c.executemany('''
            INSERT INTO your_table (date, time, temperature, humidity, latitude, longitude)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', records)
        conn.commit()
    conn.close()

class AtmoquantHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()

    def end_headers_with_cors(self, content_type='application/json'):
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers_with_cors('text/plain')

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == '/' or path == '':
            self.send_response(302)
            self.send_header('Location', '/index.html')
            self.end_headers()
            return

        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        try:
            device_id = query.get('device_id', [''])[0].strip()
            if device_id.lower() == 'all' or not device_id:
                device_id = None

            if path == '/fetch_devices.php':
                c.execute('''
                    SELECT COALESCE(NULLIF(device_id, ''), 'ATMO-01') as dev_id,
                           MAX(id) as max_id
                    FROM your_table
                    GROUP BY dev_id
                    ORDER BY dev_id ASC
                ''')
                dev_rows = c.fetchall()
                now_ist = get_now().replace(tzinfo=None)
                devices = []
                for dr in dev_rows:
                    c.execute('SELECT date, time FROM your_table WHERE id = ?', (dr['max_id'],))
                    latest = c.fetchone()
                    status = "offline"
                    if latest and latest['date'] and latest['time']:
                        try:
                            last_dt = datetime.strptime(f"{latest['date']} {latest['time']}", "%Y-%m-%d %H:%M:%S")
                            if abs((now_ist - last_dt).total_seconds()) <= 30:
                                status = "online"
                        except Exception:
                            pass
                    devices.append({"device_id": dr['dev_id'], "status": status})
                self.send_response(200)
                self.end_headers_with_cors()
                self.wfile.write(json.dumps(devices).encode('utf-8'))
                return

            elif path == '/fetch_data.php':
                if device_id:
                    c.execute("SELECT * FROM your_table WHERE COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ? ORDER BY id DESC LIMIT 1", (device_id,))
                else:
                    c.execute('SELECT * FROM your_table ORDER BY id DESC LIMIT 1')
                row = c.fetchone()
                self.send_response(200)
                self.end_headers_with_cors()
                if row:
                    data = dict(row)
                    if not data.get("device_id"):
                        data["device_id"] = "ATMO-01"
                else:
                    data = {"device_id": device_id or "N/A", "date": "N/A", "time": "N/A", "temperature": "N/A", "humidity": "N/A", "latitude": "N/A", "longitude": "N/A"}
                self.wfile.write(json.dumps(data).encode('utf-8'))
                return

            elif path == '/status_check.php':
                if device_id:
                    c.execute("SELECT date, time FROM your_table WHERE COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ? ORDER BY id DESC LIMIT 1", (device_id,))
                else:
                    c.execute('SELECT date, time FROM your_table ORDER BY id DESC LIMIT 1')
                row = c.fetchone()
                self.send_response(200)
                self.end_headers_with_cors()
                status = "offline"
                if row and row['date'] and row['time']:
                    try:
                        last_dt = datetime.strptime(f"{row['date']} {row['time']}", "%Y-%m-%d %H:%M:%S")
                        now_ist = get_now().replace(tzinfo=None)
                        diff = abs((now_ist - last_dt).total_seconds())
                        if diff <= 30:
                            status = "online"
                    except Exception:
                        pass
                self.wfile.write(json.dumps({"status": status}).encode('utf-8'))
                return

            elif path == '/fetch_datewise_data.php':
                range_param = query.get('range', ['all'])[0].lower()
                now_ist = get_now()
                data = {'labels': [], 'temperatures': [], 'humidities': []}
                dev_clause = " AND COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ?" if device_id else ""
                dev_params = (device_id,) if device_id else ()

                if range_param == '1d':
                    start_dt = now_ist - timedelta(hours=23)
                    cutoff_str = start_dt.strftime("%Y-%m-%d %H:00:00")
                    c.execute(f'''
                        SELECT date || ' ' || substr(time, 1, 2) as hour_key,
                               AVG(temperature) as avg_temp,
                               AVG(humidity) as avg_humid
                        FROM your_table
                        WHERE (date || ' ' || time) >= ?{dev_clause}
                        GROUP BY date, substr(time, 1, 2)
                    ''', (cutoff_str,) + dev_params)
                    lookup = {r['hour_key']: r for r in c.fetchall()}
                    for h in range(24):
                        slot = start_dt + timedelta(hours=h)
                        key = slot.strftime("%Y-%m-%d %H")
                        data['labels'].append(slot.strftime("%m-%d %H:00"))
                        if key in lookup:
                            r = lookup[key]
                            data['temperatures'].append(round(r['avg_temp'], 2) if r['avg_temp'] is not None else None)
                            data['humidities'].append(round(r['avg_humid'], 2) if r['avg_humid'] is not None else None)
                        else:
                            data['temperatures'].append(None)
                            data['humidities'].append(None)
                else:
                    days_map = {'1w': 7, '1m': 30, '6m': 180, '1y': 365}
                    if range_param in days_map:
                        num_days = days_map[range_param]
                        start_date = (now_ist - timedelta(days=num_days - 1)).date()
                        cutoff_date = start_date.strftime("%Y-%m-%d")
                        c.execute(f'''
                            SELECT date, AVG(temperature) as avg_temp, AVG(humidity) as avg_humid
                            FROM your_table
                            WHERE date >= ?{dev_clause}
                            GROUP BY date
                        ''', (cutoff_date,) + dev_params)
                        lookup = {r['date']: r for r in c.fetchall()}
                        for d in range(num_days):
                            day_str = (start_date + timedelta(days=d)).strftime("%Y-%m-%d")
                            data['labels'].append(day_str)
                            if day_str in lookup:
                                r = lookup[day_str]
                                data['temperatures'].append(round(r['avg_temp'], 2) if r['avg_temp'] is not None else None)
                                data['humidities'].append(round(r['avg_humid'], 2) if r['avg_humid'] is not None else None)
                            else:
                                data['temperatures'].append(None)
                                data['humidities'].append(None)
                    else:
                        where_clause = "WHERE COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ?" if device_id else ""
                        c.execute(f'''
                            SELECT date, AVG(temperature) as avg_temp, AVG(humidity) as avg_humid
                            FROM your_table
                            {where_clause}
                            GROUP BY date
                            ORDER BY date ASC
                        ''', dev_params)
                        for r in c.fetchall():
                            data['labels'].append(r['date'])
                            data['temperatures'].append(round(r['avg_temp'], 2) if r['avg_temp'] is not None else None)
                            data['humidities'].append(round(r['avg_humid'], 2) if r['avg_humid'] is not None else None)

                self.send_response(200)
                self.end_headers_with_cors()
                self.wfile.write(json.dumps(data).encode('utf-8'))
                return

            elif path == '/fetch_timewise_data.php':
                date_filter = query.get('date', [''])[0]
                dev_clause = " AND COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ?" if device_id else ""
                dev_params = (device_id,) if device_id else ()
                if not date_filter:
                    if device_id:
                        c.execute("SELECT date FROM your_table WHERE COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ? ORDER BY date DESC LIMIT 1", (device_id,))
                    else:
                        c.execute('SELECT date FROM your_table ORDER BY date DESC LIMIT 1')
                    latest = c.fetchone()
                    if latest:
                        date_filter = latest['date']

                c.execute(f'''
                    SELECT date, time, temperature, humidity
                    FROM your_table
                    WHERE date = ?{dev_clause}
                    ORDER BY time ASC
                ''', (date_filter,) + dev_params)
                rows = c.fetchall()
                data = {'labels': [], 'temperatures': [], 'humidities': []}
                for r in rows:
                    dt_str = f"{r['date']}T{r['time']}"
                    data['labels'].append(dt_str)
                    data['temperatures'].append(r['temperature'])
                    data['humidities'].append(r['humidity'])
                self.send_response(200)
                self.end_headers_with_cors()
                self.wfile.write(json.dumps(data).encode('utf-8'))
                return

            elif path == '/fetch_map_data.php':
                start_date = query.get('start_date', ['1970-01-01'])[0]
                end_date = query.get('end_date', ['2100-12-31'])[0]
                dev_clause = " AND COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ?" if device_id else ""
                dev_params = (device_id,) if device_id else ()
                c.execute(f'''
                    SELECT COALESCE(NULLIF(device_id, ''), 'ATMO-01') as device_id, date, time, temperature, humidity, latitude, longitude
                    FROM your_table
                    WHERE date BETWEEN ? AND ?{dev_clause}
                    ORDER BY date DESC, time DESC
                ''', (start_date, end_date) + dev_params)
                rows = [dict(r) for r in c.fetchall()]
                self.send_response(200)
                self.end_headers_with_cors()
                self.wfile.write(json.dumps(rows, indent=2).encode('utf-8'))
                return

            elif path == '/download_csv.php':
                where_clause = "WHERE COALESCE(NULLIF(device_id, ''), 'ATMO-01') = ?" if device_id else ""
                dev_params = (device_id,) if device_id else ()
                c.execute(f"SELECT COALESCE(NULLIF(device_id, ''), 'ATMO-01') as device_id, date, time, temperature, humidity, latitude, longitude FROM your_table {where_clause} ORDER BY date ASC, time ASC", dev_params)
                rows = c.fetchall()
                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(['Device ID', 'Date', 'Time', 'Temperature', 'Humidity', 'Latitude', 'Longitude'])
                for r in rows:
                    writer.writerow([r['device_id'], r['date'], r['time'], r['temperature'], r['humidity'], r['latitude'], r['longitude']])
                csv_bytes = output.getvalue().encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/csv')
                self.send_header('Content-Disposition', 'attachment; filename=data.csv')
                self.send_header('Content-Length', str(len(csv_bytes)))
                self.end_headers()
                self.wfile.write(csv_bytes)
                return

        finally:
            conn.close()

        super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        content_len = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_len).decode('utf-8')
        post_params = urllib.parse.parse_qs(body)

        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()

        try:
            if path == '/default.php':
                device_id = post_params.get('device_id', ['ATMO-01'])[0].strip() or 'ATMO-01'
                temp = post_params.get('temperature', [None])[0]
                hum = post_params.get('humidity', [None])[0]
                lat = post_params.get('latitude', [None])[0]
                lon = post_params.get('longitude', [None])[0]
                date_val = post_params.get('date', [None])[0]
                time_val = post_params.get('time', [None])[0]

                # Fallback to current Indian Standard Time (IST) if GPS has not locked yet
                now = get_now()
                if not date_val or date_val.strip() == 'N/A':
                    date_val = now.strftime("%Y-%m-%d")
                is_zero_gps = (lat is not None and lon is not None and float(lat) == 0.0 and float(lon) == 0.0)
                if not time_val or time_val.strip() == 'N/A' or (time_val.strip() == '05:30:00' and is_zero_gps):
                    time_val = now.strftime("%H:%M:%S")

                if temp is not None and hum is not None and lat is not None and lon is not None:
                    try:
                        c.execute('''
                            INSERT INTO your_table (device_id, date, time, temperature, humidity, latitude, longitude)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        ''', (device_id, date_val, time_val, float(temp), float(hum), float(lat), float(lon)))
                        conn.commit()
                        self.send_response(200)
                        self.end_headers_with_cors('text/plain')
                        self.wfile.write(b"Data inserted successfully")
                        return
                    except Exception as e:
                        self.send_response(500)
                        self.end_headers_with_cors('text/plain')
                        self.wfile.write(f"Database error: {e}".encode('utf-8'))
                        return
                else:
                    self.send_response(400)
                    self.end_headers_with_cors('text/plain')
                    self.wfile.write(b"Incomplete data provided.")
                    return

            elif path == '/delete_data.php':
                key = post_params.get('security_key', [''])[0]
                if key == "Atmoquant_2024":
                    c.execute("DELETE FROM your_table")
                    conn.commit()
                    self.send_response(200)
                    self.end_headers_with_cors('text/plain')
                    self.wfile.write(b"All data deleted successfully")
                else:
                    self.send_response(200)
                    self.end_headers_with_cors('text/plain')
                    self.wfile.write(b"Invalid security key.")
                return

        finally:
            conn.close()

        self.send_response(404)
        self.end_headers()

class ThreadingHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

def run():
    init_db()
    with ThreadingHTTPServer(("", PORT), AtmoquantHandler) as httpd:
        print("=" * 60)
        print(f"  ATMOQUANT Production Server Running on Port {PORT} (IST Timezone)")
        print("=" * 60)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")

if __name__ == '__main__':
    run()
