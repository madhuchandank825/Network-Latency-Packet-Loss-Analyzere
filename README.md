# Network Latency & Packet Loss Analyzer
# Network Latency & Packet Loss Analyzer

A Python Flask-based web application to monitor network
latency, connection failures, and network performance.

## Live Demo
https://network-latency-packet-loss-analyzere.onrender.com

## GitHub Repository
https://github.com/madhuchandank825/Network-Latency-Packet-Loss-Analyzere

## Technologies Used
- Python
- Flask
- HTML
- CSS
- JavaScript
- SQLite
- Chart.js

## Features
- Network latency monitoring
- Packet/connection failure tracking
- Real-time monitoring dashboard
- Performance history
- Graphical visualization

A Flask dashboard that measures TCP connection response time, failed connection attempts, latency variation (jitter), and stores results in SQLite. Includes a latency chart and CSV export.

## Features
- Probe a hostname or IP address on a selected TCP port.
- Configure 1–10 connection attempts per test.
- View average/minimum/maximum response time, connection-failure percentage, jitter, and status.
- Store the latest 30 results in SQLite and export all stored records to CSV.
- Responsive dashboard suitable for local use and Render deployment.

## Run on Windows PowerShell
```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 in your browser.

## Deploy on Render
1. Push this folder to a GitHub repository.
2. In Render, choose **New + → Web Service** and connect the repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Deploy. Render provides the public URL.

## Important measurement note
This project uses TCP connection probes (default port 443), not ICMP ping packets. A successful probe measures the time needed to establish a TCP connection. The displayed loss percentage is the percentage of failed TCP connection attempts, not a measurement of all IP packets lost across the network. This TCP approach is more practical on many cloud hosts where ICMP ping may be unavailable or blocked. Results depend on the chosen target, port, DNS, server load, and network path.

## Suggested dataset for a project report
The app generates its own dataset in `monitoring.db` each time you run a test. Use **Export CSV** to obtain real measurements. Do not describe these measurements as a pre-existing public dataset. For repeatable experiments, collect observations at different times and against multiple permitted test hosts.
