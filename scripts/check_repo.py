"""Audit the Git index, including partially staged changes. Never print matched values."""
import re
import subprocess
import sys
from pathlib import PurePosixPath
from urllib.parse import unquote

def git(*args):
    return subprocess.check_output(["git", *args])

private = re.compile(
    r"(^|/)(\.env[^/]*|\.kairos[^/]*|\.synedria[^/]*|studio-settings\.json|database|private|backups?|config|logs?|artifacts|skills|"
    r"\.venv|__pycache__|\.netrc|\.pypirc|line\.json|provider-[^/]+\.json|[^/]*(?:credentials|secrets)[^/]*)($|/)"
    r"|\.(db\d*|sqlite\d*)([-.].*)?$|\.(token|key|pem|jks|p12|pfx|log|jsonl|dump|bak|bundle|zip|tar|gz|plist|pyc)$", re.I)
secret = re.compile(
    rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[\w]{40,}"
    rb"|(?:AKIA|ASIA)[A-Z0-9]{16}|sk-[\w-]{25,}|xox[baprs]-[\w-]{15,}|AIza[\w-]{35}"
    rb"|(?i:bearer\s+[a-z0-9_.+/=-]{24,}|(?:channel[_ -]?secret|access[_ -]?token|api[_ -]?key|password)"
    rb"[\"'\s]*[:=]\s*[\"']?[a-z0-9_.+/=-]{16,})")

def inspect():
    index = {}
    errors = []
    for row in git("ls-files", "--stage", "-z").split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, oid, stage = meta.decode().split()
        path = name.decode()
        index[path] = (mode, oid)
        if stage != "0" or mode not in ("100644", "100755"):
            errors.append((path, "unmerged or unsupported file mode"))
    for path in ("LICENSE", "NOTICE", "SECURITY.md", "README.md", "app/teams.json", "app/main.py",
                 "synedria", "install.sh", "kairos", "tests.sh", "scripts/check.sh"):
        if path not in index:
            errors.append((path, "missing"))
        elif path in ("synedria", "install.sh", "kairos", "tests.sh", "scripts/check.sh") and index[path][0] != "100755":
            errors.append((path, "needs executable mode"))
    for path, (mode, oid) in index.items():
        if path == "docs/Synedria-CE-1.0.0-rc.1.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "93a185d595d97267048cf5fa83617ef2d5ed6c8659e7eee59c29fa786da51bac":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.7.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "86ab84f5df8b211d03aafc751d4d10339adeb7c29e24f5e1e8b8251a89375f93":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.6.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "35a30e6c406b7f733a0e5657a2345a9b44a1dce5f422e8fef14d2e29e39783c4":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.5.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "3cc5c7c7aa34f1fa41692e1b8edd343d0a7364d5990228c9be790577173bf07c":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.4.1.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "026fa47edb32c6358670b787f63b7cc4a675c760bf8c030cdc5627b66082c6e3":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.4.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "72dbf244e0213222a672714f37bf15767434865101716c0ac5cc639ee170ec15":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.3.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "175037022acf8df48b32c9ce176b35f539908537a7862b2729c3128893277948":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.2.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "b80e6118ff2cfeb516b1abc85c5b02345556b8315c853353c65f9c305dfd9974":
                continue
        if path == "docs/Synedria-CE-1.0.0-beta.1.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "60fa49d1c33443d1b3b6e49febc47d5c6274d3bb958953530b002afd4273ab4e":
                continue
        if path == "docs/Synedria-4.0.0.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "e9a02bbf35b0fc4f545c68196c20bc0f337542352b31291a71676b0e97621fdc":
                continue
        if path == "docs/Synedria-3.0.0.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "05f2ee7c91d376a71493f7a85b1fc94b418b1acb02b44fa869d7b097a56df03a":
                continue
        if path == "docs/Synedria-2.4.0.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "421230d3a19693aaba051814e0e1174d7ff50be404e2d2c42a7ef873a996af1c":
                continue
        if path == "docs/Synedria-2.2.0.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "df19ee5b2d87b2ffcbb17430337f5eb90c6e92ff1085052cc9fd4a5458199ab4":
                continue
        if path == "docs/Synedria-2.1.0.zip" and mode == "100644":
            import hashlib
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() == "9a0ccb1e1d8fbd6d8c5e793299b518be8a5f3c4aa93085bbefdcb786911c5a52":
                continue
        if private.search(path) or (path.endswith("/teams.json") and path != "app/teams.json"):
            errors.append((path, "private or generated path"))
        if mode not in ("100644", "100755"):
            continue
        if int(git("cat-file", "-s", oid)) > 2_000_000:
            errors.append((path, "oversize file"))
            continue
        blob = git("cat-file", "blob", oid)
        if secret.search(blob):
            errors.append((path, "possible credential"))
        if re.fullmatch(r"docs/seat-[0-7]\.png",path) and len(blob)<4096 and blob.startswith(b"\x89PNG\r\n\x1a\n"):
            continue
        if path in ("web/candidate.jpg","docs/candidate.jpg","web/replay.jpg","docs/replay.jpg","web/strategy.jpg","docs/strategy.jpg","web/decision.jpg","docs/decision.jpg","web/research.jpg","docs/research.jpg","web/operations.jpg","docs/operations.jpg") and blob.startswith(b"\xff\xd8\xff") and blob.endswith(b"\xff\xd9"):
            continue
        if path in ("docs/studio.png","docs/console.png") and blob.startswith(b"\x89PNG\r\n\x1a\n"):
            continue
        try:
            content = blob.decode()
            if "\0" in content:
                raise ValueError
        except ValueError:
            errors.append((path, "unexpected binary"))
            continue
        if path.endswith(".md"):
            for url in re.findall(r"\]\(([^)\s]+)\)", content):
                if url.startswith(("https://", "http://", "#", "mailto:")):
                    continue
                import posixpath
                target = posixpath.normpath(str(PurePosixPath(path).parent / unquote(url.split("#")[0])))
                if target not in index:
                    errors.append((path, "broken local link"))
    for name, reason in errors:
        print(f"{name!r}: {reason}", file=sys.stderr)
    if errors:
        return 1
    print(f"Checked {len(index)} staged files")
    return 0

if __name__ == "__main__":
    sys.exit(inspect())
