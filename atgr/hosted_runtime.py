import json
import hashlib
import hmac
import zipfile

from io import BytesIO
from pathlib import Path

from atgr.runtime_integrity import RuntimeEvidenceIntegrityError


HOSTED_RUNS = [
    {
        "run_id": "E026-1-windows",
        "runner": "windows-latest",
        "platform": "Windows",
        "filename": "runtime-evidence-windows-latest.zip",
        "archive_sha256": "78c11c571542faacf5304cf9f872c442c50ad4b0d7fff95094a8df5d6f42842f",
        "json_sha256": "677f65fbf1bf49db1fe635e41d21887156f4e87ea404d5442f61f48bad1e8346",
        "expected_loops": ["default", "proactor", "selector"],
    },
    {
        "run_id": "E026-1-ubuntu",
        "runner": "ubuntu-22.04",
        "platform": "Linux",
        "filename": "runtime-evidence-ubuntu-22.04.zip",
        "archive_sha256": "809440e2d54f11da67b5065d85f354d559071b387eb0b353833a0db3922aaeb2",
        "json_sha256": "2104cc6578d9b3ca8408332f0ae128d21bd5632fe6f48f6917b9f671d71746ae",
        "expected_loops": ["default"],
    },
]

DIRECTORY = Path("knowledge/hosted_runtime")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def validate_archive(path, reference):

    try:

        raw = path.read_bytes()

        if not hmac.compare_digest(
            digest(raw),
            reference["archive_sha256"],
        ):
            raise ValueError("Archive fingerprint mismatch")

        with zipfile.ZipFile(BytesIO(raw)) as archive:

            member = "e015_executable_evidence.json"

            if archive.namelist() != [member]:
                raise ValueError("Unexpected archive contents")

            payload = archive.read(member)

        if not hmac.compare_digest(
            digest(payload),
            reference["json_sha256"],
        ):
            raise ValueError("JSON fingerprint mismatch")

        artifact = json.loads(
            payload.decode("utf-8-sig")
        )

        if artifact["python_version"] != "3.11.9":
            raise ValueError("Interpreter mismatch")

        if artifact["platform"] != reference["platform"]:
            raise ValueError("Platform mismatch")

        loops = [
            item["event_loop"]
            for item in artifact["results"]
        ]

        if sorted(loops) != sorted(reference["expected_loops"]):
            raise ValueError("Unexpected or duplicate contexts")

        for item in artifact["results"]:

            if item["outcome"] not in (
                "SUPPORTED",
                "UNSUPPORTED",
                "UNRESOLVED",
            ):
                raise ValueError("Invalid runtime outcome")

        return {
            "run_id": reference["run_id"],
            "runner": reference["runner"],
            "experiment": "E026",
            "workflow_run_number": 1,
            "commit": "52593b0",
            "archive_sha256": reference["archive_sha256"],
            "json_sha256": reference["json_sha256"],
            "artifact": artifact,
        }

    except (
        OSError, ValueError, KeyError, TypeError,
        UnicodeError, zipfile.BadZipFile,
    ) as exc:

        raise RuntimeEvidenceIntegrityError(
            f"{path.name}: {exc}"
        ) from exc


def load_hosted_runtime():

    return [
        validate_archive(
            DIRECTORY / reference["filename"],
            reference,
        )
        for reference in HOSTED_RUNS
    ]


if __name__ == "__main__":

    import shutil

    downloads = Path.home() / "Downloads"

    for reference in HOSTED_RUNS:

        validate_archive(
            downloads / reference["filename"],
            reference,
        )

    DIRECTORY.mkdir(parents=True, exist_ok=True)

    for reference in HOSTED_RUNS:

        shutil.copyfile(
            downloads / reference["filename"],
            DIRECTORY / reference["filename"],
        )

    runs = load_hosted_runtime()

    print(json.dumps(runs, indent=2))
    print("E033A: BOTH HOSTED ARTIFACTS VALIDATED")
