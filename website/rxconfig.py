import os

import reflex as rx

config = rx.Config(
    app_name="inkua_site",
    frontend_port=int(os.environ.get("INKUA_FRONTEND_PORT", "3000")),
    backend_port=int(os.environ.get("INKUA_BACKEND_PORT", "8000")),
    backend_host=os.environ.get("INKUA_BACKEND_HOST", "127.0.0.1"),
    deploy_url=os.environ.get("INKUA_DEPLOY_URL", "https://inkua.eu"),
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.RadixThemesPlugin(),
    ],
    telemetry_enabled=False,
)
