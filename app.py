from flask import Flask, render_template, request, jsonify, Response
import socket
import time
import sqlite3
import csv
import io
import os
import re
from datetime import datetime, timezone

app = Flask(__name__)
DB_PATH = os.environ.get('DATABASE_PATH', 'monitoring.db')
DEFAULT_TARGET = 'google.com'
DEFAULT_PORT = 443


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target TEXT NOT NULL, port INTEGER NOT NULL,
            sent INTEGER NOT NULL, received INTEGER NOT NULL,
            packet_loss REAL NOT NULL, avg_latency REAL,
            min_latency REAL, max_latency REAL, jitter REAL,
            status TEXT NOT NULL, created_at TEXT NOT NULL
        )''')


def valid_target(target):
    if not target or len(target) > 253 or any(c.isspace() for c in target):
        return False
    # Accept hostnames and IPv4/IPv6 literals; DNS resolution is checked by the probe.
    return bool(re.fullmatch(r'[A-Za-z0-9.:-]+', target)) and '..' not in target


def probe(target, port, timeout=2.0):
    start = time.perf_counter()
    try:
        with socket.create_connection((target, port), timeout=timeout):
            return (time.perf_counter() - start) * 1000.0
    except (OSError, TimeoutError):
        return None


def run_test(target, port, count):
    samples = []
    for index in range(count):
        samples.append(probe(target, port))
        if index < count - 1:
            time.sleep(0.15)
    successful = [value for value in samples if value is not None]
    received = len(successful)
    loss = ((count - received) / count) * 100
    if successful:
        average = sum(successful) / received
        minimum = min(successful)
        maximum = max(successful)
        # Jitter is the mean absolute difference between consecutive successful samples.
        jitter = (sum(abs(successful[i] - successful[i - 1]) for i in range(1, len(successful))) / (received - 1)) if received > 1 else 0.0
        status = 'Online' if loss == 0 and average < 150 else ('Unstable' if loss < 100 else 'Offline')
    else:
        average = minimum = maximum = jitter = None
        status = 'Offline'
    return {
        'target': target, 'port': port, 'sent': count, 'received': received,
        'packet_loss': round(loss, 2),
        'avg_latency': round(average, 2) if average is not None else None,
        'min_latency': round(minimum, 2) if minimum is not None else None,
        'max_latency': round(maximum, 2) if maximum is not None else None,
        'jitter': round(jitter, 2) if jitter is not None else None,
        'status': status,
        'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds')
    }


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/monitor', methods=['POST'])
def monitor():
    data = request.get_json(silent=True) or {}
    target = str(data.get('target', DEFAULT_TARGET)).strip()
    try:
        port = int(data.get('port', DEFAULT_PORT))
        count = int(data.get('count', 5))
    except (TypeError, ValueError):
        return jsonify({'error': 'Port and probe count must be numbers.'}), 400
    if not valid_target(target):
        return jsonify({'error': 'Enter a valid hostname or IP address.'}), 400
    if not 1 <= port <= 65535:
        return jsonify({'error': 'Port must be between 1 and 65535.'}), 400
    if not 1 <= count <= 10:
        return jsonify({'error': 'Probe count must be between 1 and 10.'}), 400
    try:
        result = run_test(target, port, count)
    except socket.gaierror:
        return jsonify({'error': 'The hostname could not be resolved. Check the address.'}), 400
    with db() as conn:
        conn.execute('''INSERT INTO results
            (target, port, sent, received, packet_loss, avg_latency, min_latency, max_latency, jitter, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (result['target'], result['port'], result['sent'], result['received'], result['packet_loss'],
             result['avg_latency'], result['min_latency'], result['max_latency'], result['jitter'],
             result['status'], result['created_at']))
    return jsonify(result)


@app.route('/api/history')
def history():
    with db() as conn:
        rows = conn.execute('SELECT * FROM results ORDER BY id DESC LIMIT 30').fetchall()
    return jsonify([dict(row) for row in reversed(rows)])


@app.route('/api/export')
def export_csv():
    with db() as conn:
        rows = conn.execute('SELECT target, port, sent, received, packet_loss, avg_latency, min_latency, max_latency, jitter, status, created_at FROM results ORDER BY id DESC').fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Target', 'Port', 'Probes sent', 'Probes received', 'Connection failure %', 'Average latency ms', 'Min ms', 'Max ms', 'Jitter ms', 'Status', 'Time UTC'])
    for row in rows:
        writer.writerow(list(row))
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=network-monitor-report.csv'})


init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
