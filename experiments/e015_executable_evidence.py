import asyncio
import sys
import platform
import json


async def probe():

    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-c",
        "print('WhatChanged probe')",
        stdout=asyncio.subprocess.PIPE,
    )

    stdout, _ = await asyncio.wait_for(
        process.communicate(),
        timeout=10,
    )

    return (
        process.returncode == 0
        and stdout.decode().strip()
        == "WhatChanged probe"
    )


print("Python:", platform.python_version())
print("Platform:", platform.system())

policies = {
    "default": asyncio.DefaultEventLoopPolicy
}

if sys.platform == "win32":

    policies["proactor"] = (
        asyncio.WindowsProactorEventLoopPolicy
    )

    policies["selector"] = (
        asyncio.WindowsSelectorEventLoopPolicy
    )

results = []

original = asyncio.get_event_loop_policy()

try:

    for name, policy in policies.items():

        asyncio.set_event_loop_policy(policy())

        try:

            supported = asyncio.run(probe())

            result = {
                "event_loop": name,
                "outcome": (
                    "SUPPORTED"
                    if supported
                    else "UNRESOLVED"
                ),
            }

        except NotImplementedError:

            result = {
                "event_loop": name,
                "outcome": "UNSUPPORTED",
            }

        except Exception as exc:

            result = {
                "event_loop": name,
                "outcome": "UNRESOLVED",
                "error_type": type(exc).__name__,
            }

        results.append(result)

        print(json.dumps(result, indent=2))

finally:

    asyncio.set_event_loop_policy(original)

from pathlib import Path

Path(
    "experiments/e015_executable_evidence.json"
).write_text(
    json.dumps({
        "python_version": platform.python_version(),
        "platform": platform.system(),
        "results": results,
    }, indent=2),
    encoding="utf-8",
)

print("E015 completed.")
