"""异常层次。每一类错误都对应一条明确的失败路径，不吞不并。"""


class SiftlockError(Exception):
    """所有 siftlock 异常的基类。"""


class ConfigError(SiftlockError):
    """配置/预设/schema 不合法（加载期就应报错，而不是运行时静默失效）。"""


class ParseError(SiftlockError):
    """输入文档无法解析（编码、格式、结构不合法）。"""


class BudgetExceeded(SiftlockError):
    """上下文预算装不下（即使降级到最低一档仍超限）。"""


class GuardError(SiftlockError):
    """守卫层自身求值失败（对应四值里的 error，不是 deny）。"""


class IndexError(SiftlockError):
    """索引构建或检索参数不合法。"""
