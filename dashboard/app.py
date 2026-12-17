import os
import platform
import socket
from flask import Flask, jsonify, render_template

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/admin")
def admin_page():
    return render_template("admin.html")


@app.get("/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "sesi-4-cloud-dashboard",
        "hostname": socket.gethostname(),
        "architecture": platform.machine(),
        "kernel": platform.release(),
    }), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
