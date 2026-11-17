"""Evidence readers. `load()` picks the reader from the file's contents, not its name."""

from __future__ import annotations

import hashlib
import json
import os
from typing import Optional

from ..kb import KB
from ..model import Inventory

ULOG_MAGIC = b"ULog\x01\x12\x35"
DATAFLASH_MAGIC = b"\xa3\x95"


def sniff(path: str) -> str:
    with open(path, "rb") as fh:
        head = fh.read(4096)
    if head.startswith(ULOG_MAGIC):
        return "ulog"
    if head.startswith(DATAFLASH_MAGIC):
        return "dataflash"
    # tlog: 8-byte big-endian microsecond timestamp, then a MAVLink v1 or v2 frame
    if len(head) > 9 and head[8] in (0xFE, 0xFD):
        return "tlog"
    text = head.decode("utf-8", errors="ignore").lstrip("﻿").lstrip()
    if text.startswith("{"):
        try:
            doc = json.load(open(path, encoding="utf-8"))
        except ValueError:
            return "unknown"
        if doc.get("bomFormat") == "CycloneDX":
            return "cyclonedx"
        if doc.get("flightbom") == "baseline":
            return "baseline"
        return "json"
    if path.lower().endswith((".csv", ".tsv", ".txt")) and ("," in text or "\t" in text or ";" in text):
        return "csv"
    return "unknown"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path: str, kb: KB, inv: Optional[Inventory] = None) -> Inventory:
    kind = sniff(path)
    inv = inv or Inventory()
    record = {"file": os.path.basename(path), "type": kind, "bytes": os.path.getsize(path), "sha256": sha256(path)}
    if kind == "ulog":
        from . import ulog

        ulog.read(path, kb, inv)
    elif kind == "dataflash":
        from . import dataflash

        dataflash.read(path, kb, inv)
    elif kind == "tlog":
        from . import mavlink

        mavlink.read(path, kb, inv)
    elif kind == "csv":
        from . import bom

        bom.read_csv(path, kb, inv)
        inv.sources.pop()  # replaced by the richer record below
    elif kind == "cyclonedx":
        from . import bom

        bom.read_cyclonedx(path, kb, inv)
        inv.sources.pop()
    else:
        raise ValueError(f"{path}: not a ULog, DataFlash log, tlog, CSV bill of materials or CycloneDX file")
    inv.sources.append(record)
    return inv
