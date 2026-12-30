"""哈希链账本：每次检索决策一条，改不了也删不掉。

entry_hash = sha256(seq|ts|kind|subject|digest|tokens|verdict|prev_hash)
GENESIS = 64 个 "0"。

边界（写进 ADR）：
- 改**首条**只断锚点不破后续链接 —— 链的完整性需要同时校验锚点来源；
- 删条目会导致后续 seq 断开，verify 能抓；
- 改字段会导致该条与下一条都对不上。
"""
import hashlib
import json
from typing import Dict, List

GENESIS = "0" * 64


def _canon(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def entry_hash(entry: Dict) -> str:
    payload = "|".join([
        str(entry.get("seq", 0)), str(entry.get("ts", 0)),
        str(entry.get("kind", "")), str(entry.get("subject", "")),
        str(entry.get("digest", "")), str(entry.get("tokens", 0)),
        str(entry.get("verdict", "")), str(entry.get("prev_hash", GENESIS)),
    ])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class Ledger:
    def __init__(self) -> None:
        self.entries: List[Dict] = []

    def append(self, kind: str, subject: str, digest: str = "",
               tokens: int = 0, verdict: str = "allow", ts: float = 0.0,
               detail: Dict = None) -> Dict:
        seq = len(self.entries)
        prev = self.entries[-1]["entry_hash"] if self.entries else GENESIS
        e = {"seq": seq, "ts": ts, "kind": kind, "subject": subject,
             "digest": digest, "tokens": tokens, "verdict": verdict,
             "prev_hash": prev, "detail": detail or {}}
        e["entry_hash"] = entry_hash(e)
        self.entries.append(e)
        return e

    # -- 校验 ------------------------------------------------------------
    def verify(self) -> Dict:
        errors: List[str] = []
        if not self.entries:
            return {"ok": True, "entries": 0, "errors": [],
                    "head": GENESIS}
        prev = GENESIS
        for i, e in enumerate(self.entries):
            if e.get("seq") != i:
                errors.append("seq 不连续：第 %d 条 seq=%r" % (i, e.get("seq")))
            if e.get("prev_hash") != prev:
                errors.append("第 %d 条 prev_hash 不匹配（断链）" % i)
            if entry_hash(e) != e.get("entry_hash"):
                errors.append("第 %d 条 entry_hash 被改" % i)
            prev = e.get("entry_hash", "")
        return {"ok": not errors, "entries": len(self.entries),
                "errors": errors, "head": prev}

    # -- 查询 ------------------------------------------------------------
    def by_kind(self, kind: str) -> List[Dict]:
        return [e for e in self.entries if e.get("kind") == kind]

    def total_tokens(self) -> int:
        return sum(int(e.get("tokens", 0)) for e in self.entries)

    def count_verdicts(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for e in self.entries:
            v = e.get("verdict", "unknown")
            out[v] = out.get(v, 0) + 1
        return out

    def to_list(self) -> List[Dict]:
        return list(self.entries)

    @classmethod
    def from_list(cls, entries: List[Dict]) -> "Ledger":
        led = cls()
        led.entries = list(entries)
        return led

    def save(self, path: str) -> None:
        import os
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for e in self.entries:
                f.write(_canon(e) + "\n")

    @classmethod
    def load(cls, path: str) -> "Ledger":
        led = cls()
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        led.entries.append(json.loads(line))
        except FileNotFoundError:
            pass
        return led
