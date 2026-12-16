#!/usr/bin/env python3
"""
MCP client from scratch - TechFest 2026, IIT Bombay
Author: Vinayak Gavariya (https://github.com/vinayakgavariya)

Starts an MCP server as a child process and talks to it over stdin/stdout.
Fill in the TODOs in step 5 (see README.md).
Usage:  python3 client.py server.py
"""
import json
import os
import subprocess
import sys


# ---------------------------------------------------------------
# Skip-ahead helper (given - you don't need to read this).
# Every function you write starts with a line marked "<- skip-ahead".
# That line runs the finished version from checkpoints/step5_client.py,
# so you can skip any step and the later steps still work.
# Delete the line when you start that step's TODO: then YOUR code runs.
# ---------------------------------------------------------------
FINISHED_FILE = "step5_client.py"
_skipped_steps = set()
_finished_cache = {}


def finished(name, step, quiet=False, **closure):
    """Return the finished version of `name` (e.g. "VectorStore.search") from FINISHED_FILE."""
    if step not in _skipped_steps and not quiet:
        _skipped_steps.add(step)
        print(f"[skip-ahead] step {step} isn't written yet, so {name}() is using the finished "
              f"code from checkpoints/{FINISHED_FILE}", file=sys.stderr, flush=True)
    if name in _finished_cache and not closure:
        return _finished_cache[name]
    import ast
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "checkpoints", FINISHED_FILE)
    if not os.path.exists(path):
        path = os.path.join(here, FINISHED_FILE)  # we're already inside checkpoints/
    with open(path, encoding="utf-8") as f:
        node = ast.parse(f.read())
    for part in name.split("."):
        node = next(n for n in ast.walk(node)
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == part)
    node.decorator_list = []
    scope = dict(globals(), **closure) if closure else globals()
    namespace = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), path, "exec"), scope, namespace)
    if not closure:
        _finished_cache[name] = namespace[node.name]
    return namespace[node.name]


class MCPClient:
    def __init__(self, server_script):
        # The server's stderr is not captured, so its logs show up in our terminal.
        self.process = subprocess.Popen(
            [sys.executable, server_script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.next_id = 1

    def _write(self, message):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def request(self, method, params=None):
        """Send a request (has an id) and wait for the matching response."""
        return finished("MCPClient.request", step=5)(self, method, params)  # <- skip-ahead: delete this line when you start TODO 5a
        # TODO 5a:
        #   1. build {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        #      (add "params" only if params is not None), then add 1 to self.next_id
        #   2. send it with self._write(message)
        #   3. read ONE line from self.process.stdout.readline() and json.loads it
        #      (an empty line means the server crashed: raise RuntimeError)
        #   4. if the response has "error", raise RuntimeError; otherwise return response["result"]
        raise NotImplementedError("TODO: write request() in step 5")

    def notify(self, method, params=None):
        return finished("MCPClient.notify", step=5)(self, method, params)  # <- skip-ahead: delete this line when you start TODO 5b
        """Send a notification (no id, no response)."""
        # TODO 5b: like request(), but with NO "id" and we don't wait for (or read) a reply
        raise NotImplementedError("TODO: write notify() in step 5")

    def connect(self):
        return finished("MCPClient.connect", step=5)(self)  # <- skip-ahead: delete this line when you start TODO 5c
        # TODO 5c: the handshake.
        #   1. result = self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
        #                                           "clientInfo": {"name": "techfest-client", "version": "1.0.0"}})
        #   2. self.notify("notifications/initialized")
        #   3. return result
        raise NotImplementedError("TODO: write connect() in step 5")

    def close(self):
        self.process.stdin.close()
        self.process.wait()


def main():
    server_script = sys.argv[1] if len(sys.argv) > 1 else "server.py"
    client = MCPClient(server_script)

    info = client.connect()
    print(f"Connected to {info['serverInfo']['name']} (protocol {info['protocolVersion']})")

    tools = client.request("tools/list")["tools"]
    print("\nTools:")
    for t in tools:
        print(f"  - {t['name']}: {t['description']}")

    print('\nCall a tool like:  add {"a": 2, "b": 3}     (or "quit")')
    while True:
        try:
            line = input("\n> ").strip()
        except EOFError:
            break
        if line in {"quit", "exit", "q"}:
            break
        if not line:
            continue
        name, _, raw_args = line.partition(" ")
        try:
            arguments = json.loads(raw_args) if raw_args else {}
            result = client.request("tools/call", {"name": name, "arguments": arguments})
            for block in result["content"]:
                print(("ERROR: " if result.get("isError") else "") + block["text"])
        except (json.JSONDecodeError, RuntimeError) as error:
            print(f"Oops: {error}")

    client.close()


if __name__ == "__main__":
    main()
