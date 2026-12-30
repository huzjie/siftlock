"""注册表装载：import 各 group 模块（副作用注册），并暴露统一入口。

调用方只需 `load_all()` 一次；重复调用幂等（模块只会 import 一次）。
"""
from typing import Dict

from . import registry as reg


def load_all() -> Dict:
    from . import g_contract  # noqa: F401
    from . import g_index  # noqa: F401
    from . import g_retrieve  # noqa: F401
    from . import g_matrix  # noqa: F401
    from . import g_guard  # noqa: F401
    from . import g_runtime  # noqa: F401
    return {"ok": len(reg.load_all_groups()) > 0,
            "checks": len(reg.load_all_groups())}
