from flask import Flask, request, jsonify, render_template_string
import asyncio
from worker import execute_channel_action

app = Flask(__name__)

@app.route("/healthz", methods=["GET"])
def healthcheck():
    return "OK", 200

HTML_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
    <title>Instant Bot Dispatcher</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f1117; color: #e6edf3; padding: 25px; }
        .card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 25px; max-width: 480px; margin: 40px auto; }
        h2 { margin-top: 0; color: #58a6ff; font-size: 1.4rem; }
        label { font-size: 0.85rem; color: #8b949e; display: block; margin-top: 12px; }
        input, select { width: 100%; box-sizing: border-box; background: #0d1117; border: 1px solid #30363d; border-radius: 6px; color: #fff; padding: 12px; margin-top: 6px; }
        button { width: 100%; background: #238636; border: none; border-radius: 6px; color: #fff; padding: 14px; font-weight: bold; font-size: 1rem; cursor: pointer; margin-top: 20px; }
        button:hover { background: #2ea043; }
    </style>
</head>
<body>
    <div class="card">
        <h2>Instant Bot Dispatcher</h2>
        <form method="POST" action="/dispatch">
            <label>TARGET URL:</label>
            <input type="text" name="url" required placeholder="https://www.youtube.com/watch?v=...">

            <label>NUMBER OF BOTS (1 to 15):</label>
            <input type="number" name="bot_count" min="1" max="15" value="5" required>

            <label>ACTION:</label>
            <select name="action">
                <option value="report">Trigger Report Modal</option>
                <option value="subscribe">Subscribe Attempt</option>
            </select>

            <button type="submit">Deploy Bots</button>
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
    bot_count = int(request.form.get("bot_count", 1))

    # Clamp bot count to prevent Render free tier crashes
    bot_count = max(1, min(bot_count, 15))
    bot_ids = [f"auto_bot_{i+1}" for i in range(bot_count)]

    async def run_batch():
        results = []
        for bot_id in bot_ids:
            res = await execute_channel_action(bot_id, channel_url, action)
            results.append(res)
        return results

    results = asyncio.run(run_batch())
    return jsonify({
        "target": channel_url,
        "action": action,
        "total_dispatched": len(results),
        "results": results
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
