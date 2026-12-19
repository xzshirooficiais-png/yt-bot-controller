from flask import Flask, request, jsonify, render_template_string
import asyncio
import os
import glob
from worker import execute_channel_action

app = Flask(__name__)

# Lightweight keepalive route for UptimeRobot
@app.route("/healthz", methods=["GET"])
def healthcheck():
    return "OK", 200

HTML_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
    <title>Cluster Task Manager</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, monospace; background: #0f1117; color: #e6edf3; padding: 25px; }
        .card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; max-width: 550px; margin: 0 auto; }
        h2 { margin-top: 0; color: #58a6ff; font-size: 1.3rem; }
        label { font-size: 0.85rem; color: #8b949e; }
        input, select { width: 100%; box-sizing: border-box; background: #0d1117; border: 1px solid #30363d; border-radius: 6px; color: #fff; padding: 10px; margin: 6px 0 16px 0; }
        button { width: 100%; background: #238636; border: 1px solid #2ea043; border-radius: 6px; color: #fff; padding: 12px; font-weight: bold; cursor: pointer; }
        button:hover { background: #2ea043; }
    </style>
</head>
<body>
    <div class="card">
        <h2>yt-bot-controller</h2>
        <form method="POST" action="/dispatch">
            <label>TARGET CHANNEL URL:</label>
            <input type="text" name="url" required placeholder="https://www.youtube.com/@channel">

            <label>ACTION TO DISPATCH:</label>
            <select name="action">
                <option value="subscribe">Subscribe</option>
                <option value="report">Report Interaction</option>
            </select>

            <button type="submit">Dispatch Tasks</button>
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
    
    # Fallback to 1 guest bot if no session files exist
    if not bot_ids:
        bot_ids = ["guest_bot_1"]

    async def run_batch():
        results = []
        # Process sequentially to prevent OOM termination on Render Free Tier
        for bot_id in bot_ids:
            res = await execute_channel_action(bot_id, channel_url, action)
            results.append(res)
        return results

    results = asyncio.run(run_batch())
    return jsonify({
        "target": channel_url,
        "action": action,
        "execution_count": len(results),
        "results": results
    })

if __name__ == "__main__":
    os.makedirs("sessions", exist_ok=True)
    app.run(host="0.0.0.0", port=5000)
