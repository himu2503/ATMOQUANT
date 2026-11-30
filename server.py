import http.server
import socketserver
import urllib.parse
import sqlite3
import json
import csv
import io
import os
import sys
from datetime import datetime, timedelta

PORT = int(os.environ.get("PORT", 8000))
DIRECTORY = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(DIRECTORY, "atmoquant.db")

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS your_table (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            time TEXT,
            temperature REAL,
            humidity REAL,
            latitude REAL,
            longitude REAL
        )
    ''')
    conn.commit()

    c.execute('SELECT COUNT(*) FROM your_table')
    count = c.fetchone()[0]
    if count == 0:
        print("[DB] Initializing fresh database...")
    conn.close()

class AtmoquantHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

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
            if path == '/fetch_data.php':
                c.execute('SELECT * FROM your_table ORDER BY id DESC LIMIT 1')
                row = c.fetchone()
                self.send_response(200)
                self.end_headers_with_cors()
                if row:
                    data = dict(row)
                else:
                    data = {"date": "N/A", "time": "N/A", "temperature": "N/A", "humidity": "N/A", "latitude": "N/A", "longitude": "N/A"}
                self.wfile.write(json.dumps(data).encode('utf-8'))
                return

            elif path == '/status_check.php':
                c.execute('SELECT date, time FROM your_table ORDER BY id DESC LIMIT 1')
                row = c.fetchone()
                self.send_response(200)
                self.end_headers_with_cors()
                status = "offline"
                if row and row['date'] and row['time']:
                    try:
                        last_dt = datetime.strptime(f"{row['date']} {row['time']}", "%Y-%m-%d %H:%M:%S")
                        diff = abs((datetime.now() - last_dt).total_seconds())
                        # Responsive threshold: within last 30 seconds means device is actively transmitting
                        if diff <= 30:
                            status = "online"
                    except Exception:
                        pass
                self.wfile.write(json.dumps({"status": status}).encode('utf-8'))
                return

            elif path == '/fetch_datewise_data.php':
                c.execute('''
                    SELECT date, AVG(temperature) as avg_temp, AVG(humidity) as avg_humid
                    FROM your_table
                    GROUP BY date
                    ORDER BY date ASC
                ''')
                rows = c.fetchall()
                data = {'labels': [], 'temperatures': [], 'humidities': []}
                for r in rows:
                    data['labels'].append(r['date'])
                    data['temperatures'].append(round(r['avg_temp'], 2) if r['avg_temp'] is not None else 0)
                    data['humidities'].append(round(r['avg_humid'], 2) if r['avg_humid'] is not None else 0)
                self.send_response(200)
                self.end_headers_with_cors()
                self.wfile.write(json.dumps(data).encode('utf-8'))
                return

            elif path == '/fetch_timewise_data.php':
                date_filter = query.get('date', [''])[0]
                if not date_filter:
                    c.execute('SELECT date FROM your_table ORDER BY date DESC LIMIT 1')
                    latest = c.fetchone()
                    if latest:
                        date_filter = latest['date']

                c.execute('''
                    SELECT date, time, temperature, humidity
                    FROM your_table
                    WHERE date = ?
                    ORDER BY time ASC
                ''', (date_filter,))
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
                c.execute('''
                    SELECT date, time, temperature, humidity, latitude, longitude
                    FROM your_table
                    WHERE date BETWEEN ? AND ?
                    ORDER BY date DESC, time DESC
                ''', (start_date, end_date))
                rows = [dict(r) for r in c.fetchall()]
                self.send_response(200)
                self.end_headers_with_cors()
                self.wfile.write(json.dumps(rows, indent=2).encode('utf-8'))
                return

            elif path == '/download_csv.php':
                c.execute('SELECT date, time, temperature, humidity, latitude, longitude FROM your_table ORDER BY date ASC, time ASC')
                rows = c.fetchall()
                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(['Date', 'Time', 'Temperature', 'Humidity', 'Latitude', 'Longitude'])
                for r in rows:
                    writer.writerow([r['date'], r['time'], r['temperature'], r['humidity'], r['latitude'], r['longitude']])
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
                temp = post_params.get('temperature', [None])[0]
                hum = post_params.get('humidity', [None])[0]
                lat = post_params.get('latitude', [None])[0]
                lon = post_params.get('longitude', [None])[0]
                date_val = post_params.get('date', [None])[0]
                time_val = post_params.get('time', [None])[0]

                # Fallback if GPS hasn't locked satellite coordinates yet
                now = datetime.now()
                if not date_val or date_val.strip() == 'N/A':
                    date_val = now.strftime("%Y-%m-%d")
                if not time_val or time_val.strip() == 'N/A':
                    time_val = now.strftime("%H:%M:%S")

                if temp is not None and hum is not None and lat is not None and lon is not None:
                    try:
                        c.execute('''
                            INSERT INTO your_table (date, time, temperature, humidity, latitude, longitude)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (date_val, time_val, float(temp), float(hum), float(lat), float(lon)))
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

def run():
    init_db()
    with socketserver.TCPServer(("", PORT), AtmoquantHandler) as httpd:
        print("=" * 60)
        print(f"  ATMOQUANT Production Server Running on Port {PORT}")
        print("=" * 60)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")

if __name__ == '__main__':
    run()
