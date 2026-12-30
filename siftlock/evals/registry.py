"""doctor 注册表：自检项按组注册，聚合通过率。

纪律：零组 → ok=False（注册表坏了不能静默通过）。
"""
from typing import Callable, Dict, List

_CHECKS: List[Dict] = []


def check(group: str, name: str):
    def deco(fn: Callable[[], Dict]):
        _CHECKS.append({"group": group, "name": name, "fn": fn})
        return fn
    return deco


def load_all_groups() -> List[Dict]:
    return list(_CHECKS)


def run_doctor(verbose: bool = False) -> Dict:
    results = []
    for c in _CHECKS:
        try:
            r = c["fn"]()
            ok = bool(r.get("ok", False))
            detail = str(r.get("detail", ""))
        except Exception as exc:                    # noqa: BLE001
            ok, detail = False, "exception: %s" % exc
        results.append({"group": c["group"], "name": c["name"],
                        "ok": ok, "detail": detail})
        if verbose:
            print("%s [%s] %s %s" % ("✓" if ok else "✗", c["group"],
                                     c["name"], detail))
    groups = sorted({r["group"] for r in results})
    passed = sum(1 for r in results if r["ok"])
    return {"ok": bool(results) and passed == len(results),
            "total": len(results), "passed": passed, "groups": len(groups),
            "items": results}


def clear() -> None:
    """测试用：清空注册表。"""
    _CHECKS.clear()
