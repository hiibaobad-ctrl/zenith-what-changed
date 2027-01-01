import json
import os

from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer,
)
from pathlib import Path
from urllib.parse import urlsplit

from atgr.multi_domain_service import (
    MultiDomainService,
)


from atgr.natural_language_service import NaturalLanguageService

from atgr.universal_knowledge_service import UniversalKnowledgeService
from atgr.persistent_knowledge_service import PersistentKnowledgeService
from atgr.evidence_knowledge_compiler import EvidenceKnowledgeCompiler
from atgr.local_ai_service import LocalAIService
from atgr.historical_demo_service import HistoricalDemoService

ROOT = Path(__file__).resolve().parent

SERVICE = MultiDomainService()
INGESTION = NaturalLanguageService()
MODELS = UniversalKnowledgeService()
REGISTRY = PersistentKnowledgeService(
    directory=ROOT / "knowledge" / "registry",
    evidence_directory=ROOT / "knowledge" / "evidence_snapshots",
)
COMPILER = EvidenceKnowledgeCompiler()

AI = LocalAIService(
    model=os.environ.get(
        "WHAT_CHANGED_AI_MODEL",
        "qwen3:8b",
    )
)


HISTORICAL_DEMO = HistoricalDemoService()


class Handler(BaseHTTPRequestHandler):

    def send_json(self, payload, status=200):

        body = json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8",
        )

        self.send_header(
            "Access-Control-Allow-Origin",
            os.environ.get(
                "CORS_ALLOWED_ORIGIN",
                "https://integration-live-backend-fro.zenith-whatchanged.pages.dev"
            )
        )
        self.send_header(
            "Access-Control-Allow-Methods",
            "GET, POST, OPTIONS"
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Accept"
        )

        self.send_header(
            "Content-Length",
            str(len(body)),
        )

        self.send_header(
            "Cache-Control",
            "no-store",
        )

        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header(
            "Access-Control-Allow-Origin",
            os.environ.get(
                "CORS_ALLOWED_ORIGIN",
                "https://integration-live-backend-fro.zenith-whatchanged.pages.dev"
            )
        )
        self.send_header(
            "Access-Control-Allow-Methods",
            "GET, POST, OPTIONS"
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Accept"
        )
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_GET(self):


        path = urlsplit(self.path).path

        if path == "/api/models/catalogue":

            self.send_json(REGISTRY.catalogue())

            return

        if path == "/api/ai/status":

            self.send_json(AI.status())

            return

        if path == "/api/health":

            self.send_json(SERVICE.health())

            return

        if path in ("/", "/app.html", "/demo.html"):

            filename = (
                "app.html"
                if path in ("/", "/app.html")
                else "demo.html"
            )

            file = ROOT / filename

            if not file.is_file():

                self.send_json({
                    "status": "FRONTEND_NOT_INSTALLED",
                    "api": "/api/health",
                }, 404)

                return

            body = file.read_bytes()

            self.send_response(200)

            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8",
            )

            self.send_header(
                "Content-Length",
                str(len(body)),
            )

            self.end_headers()
            self.wfile.write(body)

            return

        self.send_json({
            "error": "Not found"
        }, 404)

    def do_POST(self):

        path = urlsplit(self.path).path

        routes = {
            "/api/analyze": SERVICE.analyze,
            "/api/historical/analyze": HISTORICAL_DEMO.analyze,
            "/api/compare": SERVICE.compare,
            "/api/ingest": INGESTION.ingest,
            "/api/models/validate": MODELS.validate,
            "/api/models/analyze": REGISTRY.analyze,
            "/api/models/compare": REGISTRY.compare,
            "/api/models/register": REGISTRY.register,
            "/api/models/construct": COMPILER.construct,
            "/api/models/propose": AI.propose,
            "/api/models/retrieve": REGISTRY.retrieve,
        }

        if path not in routes:

            self.send_json({
                "error": "Not found"
            }, 404)

            return

        try:

            size = int(
                self.headers.get(
                    "Content-Length", "0"
                )
            )

            if not 0 < size <= 3_000_000:

                raise ValueError(
                    "Invalid request size"
                )

            if self.headers.get_content_type() != (
                "application/json"
            ):

                raise ValueError(
                    "Expected application/json"
                )

            payload = json.loads(
                self.rfile.read(size).decode("utf-8")
            )

            result = routes[path](payload)

            self.send_json(result)

        except (ValueError, TypeError) as exc:

            self.send_json({
                "status": "INVALID_REQUEST",
                "error": str(exc),
            }, 400)

        except Exception:

            self.send_json({
                "status": "INTERNAL_ERROR",
                "candidate": None,
            }, 500)


if __name__ == "__main__":

    address = ("0.0.0.0", int(os.environ.get("PORT", "8766")))

    print(f"WhatChanged Backend v{SERVICE.VERSION}")
    print("http://127.0.0.1:8766")
    print("Health: /api/health")

    server = ThreadingHTTPServer(address, Handler)

    try:

        server.serve_forever()

    except KeyboardInterrupt:

        server.server_close()
