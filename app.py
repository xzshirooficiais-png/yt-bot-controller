from flask import Flask, request, jsonify, render_template_string
import asyncio
import os
import glob
from worker import execute_channel_action

app = Flask(__name__)

# Lightweight keep-alive probe for UptimeRobot
@app.route("/healthz", methods=["GET"])
def healthcheck():
    return "OK", 200

HTML_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
    <title>Bot Automation Console</title>
    <style>
        body { font-family: monospace; background: #121212; color: #00ff66; padding: 30px; }
        input, select, button { background: #222; border: 1px solid #444; color: #fff; padding: 10px; margin: 5px 0; }
        button { cursor: pointer; background: #008844; }
        .box { border: 1px solid #333; padding: 20px; max-width: 600px; }
    </style>
</head>
<body>
    <div class="box">
        <h2>Cluster Task Manager (Render Hosted)</h2>
        <form method="POST" action="/dispatch">
            <label>Target Channel URL:</label><br>
            <input type="text" name="url" style="width: 100%;" required placeholder="https://www.youtube.com/@channel"><br><br>
            <label>Action:</label><br>
            <select name="action">
                <option value="subscribe">Subscribe</option>
                <option value="report">Report Interaction</option>
            </select><br><br>
            <button type="submit">Deploy to Active Bots</button>
        </form>
    </div>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def index():
    return render_template_string(HTML_DASHBOARD)

@app.route("/dispatch", methods=["POST"])
def dispatch():
    channel_url = request.form.get("url")
    action = request.form.get("action")
    
    session_files = glob.glob("sessions/*.json")
    bot_ids = [os.path.splitext(os.path.basename(f))[0] for f in session_files]
    
    if not bot_ids:
        return jsonify({"error": "No session files found in sessions/ directory."}), 400

    async def run_all():
        # Free tier: run sequentially or max 2 at a time to prevent OOM kills
        results = []
        for bot_id in bot_ids:
            res = await execute_channel_action(bot_id, channel_url, action)
            results.append(res)
        return results

    results = asyncio.run(run_all())
    return jsonify({"action": action, "target": channel_url, "results": results})

if __name__ == "__main__":
    os.makedirs("sessions", exist_ok=True)
    app.run(host="0.0.0.0", port=5000)
