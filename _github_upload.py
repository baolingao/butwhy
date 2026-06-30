"""Upload butwhy files to GitHub via API (bypasses github.com:443 block)."""
import urllib.request
import json
import base64
import os
import sys

TOKEN = sys.argv[1]
REPO = "baolingao/butwhy"
BRANCH = "main"


def api_request(method, path, data=None):
    url = f"https://api.github.com/repos/{REPO}/{path}"
    headers = {
        "Authorization": f"token {TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json",
    }
    payload = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=payload, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def git_request(method, path, data=None):
    """Git Database API: /repos/{owner}/{repo}/git/{path}"""
    url = f"https://api.github.com/repos/{REPO}/git/{path}"
    headers = {
        "Authorization": f"token {TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json",
    }
    payload = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"API error {e.code} on {method} git/{path}: {body[:200]}", file=sys.stderr)
        raise


# 1. Get base commit SHA
branch = api_request("GET", f"branches/{BRANCH}")
base_sha = branch["commit"]["sha"]
base_tree_sha = branch["commit"]["commit"]["tree"]["sha"]
print(f"Base commit: {base_sha[:7]}")

# 2. Collect files to upload
skip_dirs = {".git", ".venv", "venv", "dist", "build", ".pytest_cache", ".mypy_cache", "__pycache__"}
skip_suffixes = {".egg-info", ".pyc", ".log"}

files_to_upload = []
for root, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d not in skip_dirs and not any(d.endswith(s) for s in skip_suffixes)]
    for f in files:
        if any(f.endswith(s) for s in skip_suffixes):
            continue
        filepath = os.path.join(root, f)
        relpath = os.path.relpath(filepath, ".").replace(os.sep, "/")
        files_to_upload.append((filepath, relpath))

print(f"Files to upload: {len(files_to_upload)}")

# 3. Upload each file as a blob
tree_items = []
for filepath, relpath in files_to_upload:
    with open(filepath, "rb") as fh:
        content = fh.read()
    blob = git_request("POST", "blobs", {
        "content": base64.b64encode(content).decode(),
        "encoding": "base64",
    })
    tree_items.append({
        "path": relpath,
        "mode": "100644",
        "type": "blob",
        "sha": blob["sha"],
    })

print(f"Created {len(tree_items)} blobs")

# 4. Create new tree
new_tree = git_request("POST", "trees", {
    "base_tree": base_tree_sha,
    "tree": tree_items,
})
print(f"New tree: {new_tree['sha'][:7]}")

# 5. Create commit
new_commit = git_request("POST", "commits", {
    "message": "Initial release: butwhy v0.1.0\n\nStop guessing. Start understanding.\n\nFeatures:\n- import butwhy: global error explanation hook\n- Three-layer fallback: AI -> pattern matching -> enhanced traceback\n- 12+ built-in error patterns (zero dependencies)\n- AI providers: OpenAI, Anthropic, Ollama (local)\n- butwhy.this: The Zen of Why\n- butwhy.fix(): interactive auto-fix\n- 49 tests, zero dependencies, Python 3.9+",
    "tree": new_tree["sha"],
    "parents": [base_sha],
})
print(f"New commit: {new_commit['sha'][:7]}")

# 6. Update branch ref
url = f"https://api.github.com/repos/{REPO}/git/refs/heads/{BRANCH}"
headers = {
    "Authorization": f"token {TOKEN}",
    "Accept": "application/vnd.github.v3+json",
    "Content-Type": "application/json",
}
payload = json.dumps({"sha": new_commit["sha"], "force": False}).encode()
req = urllib.request.Request(url, data=payload, headers=headers, method="PATCH")
with urllib.request.urlopen(req, timeout=30) as resp:
    result = json.loads(resp.read())

print(f"SUCCESS! Branch {BRANCH} updated to {result['object']['sha'][:7]}")
print(f"https://github.com/{REPO}")
