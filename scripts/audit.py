"""H05: árbol e historial completos; registra ubicaciones, nunca valores sensibles."""

import argparse
import hashlib
import json
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

FORBIDDEN_PARTS = {
    ".venv",
    ".cache",
    ".idea2spec",
    "outputs",
    "__pycache__",
    ".aws",
    "private-evidence",
    "dist",
}
PUBLIC_NAME = "Jommp"
PUBLIC_EMAIL = "43457015+Jommp@users.noreply.github.com"
PATTERNS = {
    "possible_secret": re.compile(
        r"(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{50,}|"
        r"sk-(?:proj-)?[A-Za-z0-9_-]{32,}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----)"
    ),
    "developer_path": re.compile(
        r"/home/" + r"[A-Za-z0-9_.-]+/|/mnt/[a-z]/(?:Downloads|Users)/|"
        r"[A-Z]:\\(?:Users|Downloads)\\"
    ),
    "personal_email": re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}"),
}


def scan(text, secrets=()):
    findings = set()
    for kind, expression in PATTERNS.items():
        for match in expression.finditer(text):
            if kind == "personal_email" and (
                match.group() == "git@github.com"
                or match.group() == PUBLIC_EMAIL
                or match.group().endswith((".test", ".example", ".json"))
                or "@example." in match.group()
            ):
                continue
            findings.add(kind)
    if any(secret in text for secret in secrets if secret):
        findings.add("configured_secret_versioned")
    return sorted(findings)


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def history_findings(secrets):
    objects = git("rev-list", "--objects", "--all").decode().splitlines()
    names = {line.split(" ", 1)[0]: line.split(" ", 1)[1] for line in objects if " " in line}
    specs = subprocess.run(
        ["git", "cat-file", "--batch-check=%(objectname) %(objecttype)"],
        input="\n".join(names).encode(),
        capture_output=True,
        check=True,
    )
    blobs = [
        line.split()[0] for line in specs.stdout.decode().splitlines() if line.endswith(" blob")
    ]
    contents = subprocess.run(
        ["git", "cat-file", "--batch"],
        input="\n".join(blobs).encode(),
        capture_output=True,
        check=True,
    ).stdout
    offset = 0
    findings = []
    for expected in blobs:
        end = contents.index(b"\n", offset)
        oid, kind, size = contents[offset:end].decode().split()
        assert oid == expected and kind == "blob"
        size = int(size)
        data = contents[end + 1 : end + 1 + size].decode("utf-8", errors="replace")
        for code in scan(data, secrets):
            findings.append({"blob": oid, "file": names[oid], "code": code})
        offset = end + 1 + size + 1
    authors = git("log", "--all", "--format=%ae").decode().splitlines()
    return findings, len(blobs), len(set(authors))


def audit_worktree(secrets):
    files = [Path(name) for name in git("ls-files", "-z").decode().split("\0") if name]
    issues = []
    for path in files:
        if not path.exists():
            continue  # Reorganized files are audited through history; staged deletion later.
        if (
            FORBIDDEN_PARTS.intersection(path.parts)
            or path.name == ".env"
            or path.suffix in {".sqlite", ".db", ".pdf", ".zip"}
            or "Zone.Identifier" in path.name
        ):
            issues.append({"file": str(path), "code": "forbidden_tracked_file"})
        if path.is_symlink():
            issues.append({"file": str(path), "code": "tracked_symlink"})
            continue
        for code in scan(path.read_text(encoding="utf-8", errors="replace"), secrets):
            issues.append({"file": str(path), "code": code})
    return issues, len(files)


def audit_public(output):
    """Distribución independiente: no depende de SPEC ni de objetos privados."""
    from xml.etree import ElementTree

    current, count = audit_worktree(())
    historical, blobs, _ = history_findings(())
    identities = git("log", "--all", "--format=%an%x00%ae%x00%cn%x00%ce").decode().splitlines()
    identity_ok = all(
        line.split("\0") == [PUBLIC_NAME, PUBLIC_EMAIL, PUBLIC_NAME, PUBLIC_EMAIL]
        for line in identities
    ) and bool(identities)
    # Commit/tag messages and filenames are also part of the distributed history.
    metadata = git("log", "--all", "--format=raw").decode()
    metadata += git("for-each-ref", "--format=%(contents)").decode()
    metadata += git("rev-list", "--objects", "--all").decode()
    metadata_findings = scan(metadata)
    provenance = json.loads(Path("release-provenance.json").read_text())
    tracked = set(git("ls-files", "-z").decode().strip("\0").split("\0"))
    manifest_coverage = tracked == set(provenance["files_sha256"]) | {"release-provenance.json"}
    mismatches = []
    for name, expected in provenance["files_sha256"].items():
        path = Path(name)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            mismatches.append(name)
    for name in git("ls-files", "-z").decode().split("\0"):
        if not name:
            continue
        path = Path(name)
        if path.suffix == ".json":
            json.loads(path.read_text())
        elif path.suffix == ".jsonl":
            for line in path.read_text().splitlines():
                json.loads(line)
        elif path.suffix == ".svg":
            ElementTree.parse(path)
        if path.name == "SPEC-Idea2Spec-U4.md" or path.suffix in {".png", ".jpg", ".jpeg"}:
            current.append({"file": name, "code": "private_contract_or_unreviewed_raster"})
    report = {
        "scope": "independent public distribution; original audit reports are historical",
        "technical_source_commit": provenance["technical_source_commit"],
        "tracked_files": count,
        "history_blobs_scanned": blobs,
        "worktree_findings": current,
        "history_findings": historical,
        "metadata_findings": metadata_findings,
        "public_author_and_committer": identity_ok,
        "manifest_mismatches": mismatches,
        "manifest_covers_all_distributed_files": manifest_coverage,
        "limitations": "Pattern scan cannot guarantee absence of unknown secrets",
    }
    report["success"] = (
        not (current or historical or metadata_findings or mismatches)
        and identity_ok
        and manifest_coverage
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return int(not report["success"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/audit/privacy.json"))
    args = parser.parse_args()
    if Path("release-provenance.json").is_file():
        # Never overwrite historical evidence from the audited source snapshot.
        output = args.output
        if output == Path("docs/evidence/audit/privacy.json"):
            output = Path(".idea2spec/public-privacy.json")
        return audit_public(output)
    load_dotenv(".env")
    secrets = [os.getenv(key) for key in ("GITHUB_TOKEN", "LANGSMITH_API_KEY")]
    current, count = audit_worktree(secrets)
    historical, blobs, authors = history_findings(secrets)
    contract = Path("SPEC-Idea2Spec-U4.md")
    expected = git("show", "f8a8256:SPEC-Idea2Spec-U4.md")
    unchanged = contract.read_bytes() == expected
    ignored = (
        git(
            "check-ignore",
            ".env",
            ".idea2spec/checkpoints.sqlite",
            "outputs/test/SPEC.md",
            ".venv/pyvenv.cfg",
            "private-evidence/test.json",
            "dist/test.zip",
        )
        .decode()
        .splitlines()
    )
    public_current = [finding for finding in current if finding["file"] != contract.name]
    remote = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
    raw = remote.stdout.strip()
    credentials_in_remote = False
    remote_repo = ""
    if raw.startswith("git@github.com:"):
        remote_repo = raw.removeprefix("git@github.com:").removesuffix(".git")
    elif raw.startswith("https://"):
        parsed = urlparse(raw)
        credentials_in_remote = bool(parsed.username or parsed.password)
        if parsed.hostname == "github.com":
            remote_repo = parsed.path.lstrip("/").removesuffix(".git")
    remote_matches = bool(remote_repo) and remote_repo == os.getenv("GITHUB_REPOSITORY")
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "tracked_files": count,
        "worktree_findings": current,
        "history_findings": historical,
        "unique_history_blobs_scanned": blobs,
        "git_author_identities": authors,
        "author_email_in_history": bool(authors),
        "contract_original_preserved": unchanged,
        "contract_sha256": hashlib.sha256(expected).hexdigest(),
        "private_paths_ignored": len(ignored) == 6,
        "history_rewritten": False,
        "remote_repository_matches_configured_target": remote_matches,
        "credentials_in_remote_url": credentials_in_remote,
        "rotation_required": any("secret" in f["code"] for f in current + historical),
        "public_git_history_ready": not historical and not authors,
        "blocker": "History has developer paths/author identity; rewrite not authorized",
        "limitations": "Pattern/configured-secret scan cannot guarantee absence of secrets",
    }
    report["success"] = (
        not public_current and unchanged and len(ignored) == 6 and not credentials_in_remote
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2))
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "success",
                    "rotation_required",
                    "contract_original_preserved",
                    "public_git_history_ready",
                    "unique_history_blobs_scanned",
                )
            },
            indent=2,
        )
    )
    print("Current finding locations:", json.dumps(current))
    return int(not report["success"])


if __name__ == "__main__":
    raise SystemExit(main())
