from pathlib import Path

path = Path("server_v2.py")

code = path.read_text(encoding="utf-8-sig")

old = """from atgr.unified_service import (
    UnifiedReasoningService,
)"""

new = """from atgr.multi_domain_service import (
    MultiDomainService,
)

from atgr.source_manifest import (
    SourceManifestVerifier,
)"""

if old not in code:
    raise ValueError("Server import not found")

code = code.replace(old, new, 1)

old = "SERVICE = UnifiedReasoningService()"

new = """SourceManifestVerifier().validate()

SERVICE = MultiDomainService()"""

if old not in code:
    raise ValueError("Service initialization not found")

code = code.replace(old, new, 1)

code = code.replace(
    "WhatChanged Backend v1.0",
    "WhatChanged Backend v1.1",
)

compile(code, str(path), "exec")

path.write_text(code, encoding="utf-8")

print("Multi-domain API installed.")
