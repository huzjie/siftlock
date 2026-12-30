"""配置装配：profile 预设 → weight 矩阵 + 网关参数。

profile 预设是「配置文件即数据」：`configs/profiles/<name>.json` 里写
权重覆盖、预算、mmr_lambda、block_on_poison，换 profile 只换文件名。
"""
import json
import os
from typing import Dict, Optional

from .contract.errors import ConfigError
from .runtime.gateway import Gateway, IndexView

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILES_DIR = os.path.join(HERE, "configs", "profiles")

VALID_PROFILE_KEYS = {"name", "weights", "mmr_lambda", "block_on_poison",
                       "default_top_k", "default_max_tokens", "description"}


def profile_path(name: str) -> str:
    if not name.endswith(".json"):
        name = name + ".json"
    return os.path.join(PROFILES_DIR, name)


def load_profile(name: str = "standard") -> Dict:
    path = profile_path(name)
    if not os.path.isfile(path):
        raise ConfigError("profile 不存在：%s" % path)
    with open(path, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except ValueError as exc:
            raise ConfigError("profile 不是合法 JSON：%s" % exc)
    unknown = set(data) - VALID_PROFILE_KEYS
    if unknown:
        raise ConfigError("profile 含未知键：%s" % ",".join(sorted(unknown)))
    if data.get("name") and data["name"] != name.replace(".json", ""):
        raise ConfigError("profile name=%r 与文件名不一致" % data.get("name"))
    # 权重维度必须是七维之一；写错维度名在加载期就报错（不让它静默失效）
    from .matrix.weights import WEIGHT_ROWS
    known = {r.name for r in WEIGHT_ROWS}
    for k in (data.get("weights") or {}):
        if k not in known:
            raise ConfigError("未知权重维度：%s" % k)
    return data


def profile_to_weights(profile: Dict) -> Dict[str, float]:
    from .matrix.weights import WEIGHT_ROWS
    known = {r.name for r in WEIGHT_ROWS}
    w = {}
    for k, v in (profile.get("weights") or {}).items():
        if k not in known:
            raise ConfigError("未知权重维度：%s" % k)
        w[k] = float(v)
    return w


def build_gateway(profile: str = "standard",
                  payload: Optional[Dict] = None) -> Gateway:
    """按 profile 构建网关。payload 为索引 payload（缺省时由 CLI 传入）。"""
    prof = load_profile(profile)
    weights = profile_to_weights(prof)
    if payload is None:
        payload = {"chunks": [], "inverted": {}, "positional": {},
                   "documents": [], "fingerprint": ""}
    return Gateway(IndexView.from_payload(payload), weights=weights,
                   profile=prof.get("name", profile),
                   mmr_lambda=float(prof.get("mmr_lambda", 0.7)),
                   block_on_poison=bool(prof.get("block_on_poison", True)))


def list_profiles() -> list:
    if not os.path.isdir(PROFILES_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(PROFILES_DIR)
                  if f.endswith(".json"))
