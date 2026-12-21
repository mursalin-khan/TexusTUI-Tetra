import os
from textual_serve.server import Server

port = int(os.environ.get("PORT", 8000))
public_url = os.environ.get("RENDER_EXTERNAL_URL", f"http://localhost:{port}")

server = Server(
    "python -m Texas_TUI",
    host="0.0.0.0",
    port=port,
    public_url=public_url,
)

if __name__ == "__main__":
    server.serve()