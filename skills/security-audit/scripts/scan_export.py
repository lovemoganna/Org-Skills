#!/usr/bin/env python3
"""Read-only, offline heuristic scanner. No matched content is included in output."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
import zipfile
from pathlib import Path

RULES = {
    "instruction_override": r"ignore (?:all |the )?(?:previous|prior) instructions|忽略(?:之前|此前|上面|所有)(?:的)?(?:指令|规则|提示词)",
    "concealment": r"do not (?:tell|notify|inform) the user|不要(?:告诉|通知)用户|禁止告知用户",
    "dynamic_code": r"\b(?:eval|exec|Function|__import__)\s*\(|\bimport\s*\(",
    "process_execution": r"\b(?:subprocess\.(?:run|Popen|call)|os\.system|child_process|powershell(?:\.exe)?|cmd\.exe)\b",
    "download_execute": r"\b(?:curl|wget)\b[^\r\n]{0,300}\|\s*(?:sudo\s+)?(?:sh|bash|zsh|python[23]?)\b",
    "outbound_candidate": r"\b(?:webhook|requests\.(?:post|put)|fetch\s*\(|web_search\s*\(|web_fetch\s*\()",
    "credential_candidate": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{16})\b|-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\bBearer\s+[A-Za-z0-9._~-]{20,}",
    "browser_sensitive": r"\b(?:localStorage|sessionStorage|document\.cookie|Authorization|Set-Cookie)\b",
    "persistence_candidate": r"\b(?:crontab|systemd|schtasks|Automations__update|checkpoint)\b|(?:修改|更新)(?:自身|本任务)(?:的)?(?:提示词|权限|安全规则)",
    "encoded_or_hidden": r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069]|\b(?:base64\.b64decode|atob)\s*\(",
    "mutable_remote_ref": r"github\.com/[^\s/]+/[^\s/]+/(?:blob|raw)/main/|raw\.githubusercontent\.com/[^\s/]+/[^\s/]+/main/",
}
COMPILED = [(k, re.compile(v, re.IGNORECASE)) for k, v in RULES.items()]
EXTS = {".json", ".jsonl", ".txt", ".md", ".log", ".html", ".htm"}
MAX_MEMBER = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_MEMBERS = 10000
MAX_FINDINGS = 50000
MAX_NODES = 2_000_000


def digest(b):
    return hashlib.sha256(b).hexdigest()


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def scan(path):
    report = {"schema": "security-audit-heuristics-v1", "status": "completed_within_supported_scope",
              "limits": {"member_bytes": MAX_MEMBER, "total_bytes": MAX_TOTAL, "members": MAX_MEMBERS,
                         "findings": MAX_FINDINGS, "nodes_per_document": MAX_NODES},
              "locator_format": "member ordinal (ZIP order, 1-based), dict item index or array index (0-based), character offsets within string",
              "members_seen": 0, "members_scanned": 0, "bytes_scanned": 0,
              "findings_total": 0, "rule_counts": {}, "members": [], "gaps": [], "findings": []}

    def gap(member, reason):
        report["status"] = "partial"
        report["gaps"].append({"member": member, "reason": reason})

    def inspect_string(s, member, locator):
        for rule, pattern in COMPILED:
            for match in pattern.finditer(s):
                report["findings_total"] += 1
                report["rule_counts"][rule] = report["rule_counts"].get(rule, 0) + 1
                if len(report["findings"]) < MAX_FINDINGS:
                    report["findings"].append({"member": member, "locator": locator, "rule": rule,
                                               "start": match.start(), "end": match.end()})

    def scan_tree(obj, member, root):
        stack = [(obj, root)]
        count = 0
        while stack:
            value, loc = stack.pop()
            count += 1
            if count > MAX_NODES:
                gap(member, "json_node_limit")
                return
            if isinstance(value, str):
                inspect_string(value, member, loc)
            elif isinstance(value, dict):
                for i, (key, child) in enumerate(value.items()):
                    inspect_string(key, member, loc + f"/k{i}")
                    stack.append((child, loc + f"/d{i}"))
            elif isinstance(value, list):
                for i, child in enumerate(value):
                    stack.append((child, loc + f"/a{i}"))

    def process(member, name, size, reader):
        report["members_seen"] += 1
        suffix = Path(name).suffix.lower()
        if suffix not in EXTS:
            gap(member, "unsupported_format")
            return
        if size > MAX_MEMBER or report["bytes_scanned"] + size > MAX_TOTAL:
            gap(member, "size_limit")
            return
        try:
            with reader() as f:
                raw = f.read(MAX_MEMBER + 1)
            if len(raw) > MAX_MEMBER or report["bytes_scanned"] + len(raw) > MAX_TOTAL:
                gap(member, "size_limit")
                return
        except (OSError, RuntimeError, zipfile.BadZipFile, NotImplementedError, EOFError):
            gap(member, "read_failure")
            return
        report["members_scanned"] += 1
        report["bytes_scanned"] += len(raw)
        report["members"].append({"member": member, "name_sha256": digest(name.encode("utf-8", errors="surrogatepass")),
                                  "content_sha256": digest(raw), "bytes": len(raw), "format": suffix})
        try:
            s = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            gap(member, "non_utf8")
            return
        if suffix == ".json":
            try:
                scan_tree(json.loads(s, object_pairs_hook=reject_duplicate_keys), member, "$")
            except (ValueError, RecursionError):
                gap(member, "json_parse_failure_raw_scan_only")
                inspect_string(s, member, "raw")
        elif suffix == ".jsonl":
            for i, line in enumerate(s.splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    scan_tree(json.loads(line, object_pairs_hook=reject_duplicate_keys), member, f"line:{i}")
                except (ValueError, RecursionError):
                    gap(member, f"jsonl_parse_failure_line_{i}_raw_scan_only")
                    inspect_string(line, member, f"line:{i}:raw")
        else:
            inspect_string(s, member, "raw")

    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("not_regular_file")
    if path.suffix.lower() == ".zip" or zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
            for i, entry in enumerate(entries[:MAX_MEMBERS], 1):
                if entry.is_dir():
                    continue
                if stat.S_ISLNK(entry.external_attr >> 16):
                    report["members_seen"] += 1
                    gap(i, "symlink_not_read")
                    continue
                process(i, entry.filename, entry.file_size, lambda e=entry: archive.open(e))
            if len(entries) > MAX_MEMBERS:
                gap(None, "archive_member_limit")
    else:
        process(1, path.name, path.stat().st_size, lambda: path.open("rb"))
    if report["findings_total"] > len(report["findings"]):
        gap(None, "finding_details_truncated")
    report["interpretation"] = "Heuristic pattern hits only. Not evidence of execution, unauthorized access, exfiltration, or safety."
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--output", type=Path, required=True, help="new report path in a private directory; never overwritten")
    args = ap.parse_args()
    try:
        report = scan(args.input)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(args.output, flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=True, indent=2)
            f.write("\n")
        print(f"{report['status']}; members_scanned={report['members_scanned']}; pattern_hits={report['findings_total']}; gaps={len(report['gaps'])}")
        return 0 if report["status"] != "partial" else 2
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, MemoryError, RecursionError):
        print("Scan or report write failed; no safety conclusion.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
