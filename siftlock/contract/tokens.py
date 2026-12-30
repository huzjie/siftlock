"""token 估算：确定性、无外部依赖、两次算同一个数字。

为什么不用「字数 / 4」：中文 1 个字约 0.62 token、英文约 4 字符 1 token，
两者混排时单一系数误差可达 40%，预算要么溢出要么浪费一半。

用 Decimal 是硬要求 —— 预算是硬约束，`0.62` 在二进制里是无限小数，
float 累加会漂移，导致「再多一条也能装下」的边界判断不稳定。
"""
from decimal import Decimal, ROUND_HALF_UP

# 每 token 对应的字符数（可配置，默认经验值）
CJK_PER_TOKEN = Decimal("1.6")     # 中文：约 1.6 字 / token（≈0.62 token/字）
ASCII_PER_TOKEN = Decimal("4")     # 英文/数字：约 4 字符 / token
LINE_TOKEN = Decimal("0.4")        # 换行分隔开销

_QUANT = Decimal("1")


def _is_cjk(ch: str) -> bool:
    o = ord(ch)
    return (0x4E00 <= o <= 0x9FFF) or (0x3400 <= o <= 0x4DBF) or \
        (0x3000 <= o <= 0x303F) or (0xFF00 <= o <= 0xFFEF)


def _cjk_run_len(run: str) -> Decimal:
    """中文串的 token 数：按字符数 / 1.6 向上取整。"""
    n = Decimal(len(run))
    return (n / CJK_PER_TOKEN).quantize(_QUANT, rounding=ROUND_HALF_UP)


def _ascii_run_len(run: str) -> Decimal:
    n = Decimal(len(run))
    return (n / ASCII_PER_TOKEN).quantize(_QUANT, rounding=ROUND_HALF_UP)


def estimate_tokens(text: str) -> int:
    """估算文本 token 数（整数，向上取整的保守估计）。"""
    if not text:
        return 0
    total = Decimal(0)
    buf: list = []
    buf_is_cjk = None

    def flush():
        nonlocal total, buf, buf_is_cjk
        if not buf:
            return
        run = "".join(buf)
        total += _cjk_run_len(run) if buf_is_cjk else _ascii_run_len(run)
        buf = []
        buf_is_cjk = None

    for ch in text:
        if ch in "\r\n":
            flush()
            total += LINE_TOKEN
            continue
        cjk = _is_cjk(ch)
        if buf_is_cjk is None:
            buf_is_cjk = cjk
        elif cjk != buf_is_cjk:
            flush()
            buf_is_cjk = cjk
        buf.append(ch)
    flush()
    n = int(total.quantize(_QUANT, rounding=ROUND_HALF_UP))
    return max(1, n) if text.strip() else 0


def token_count_of_chunks(chunks) -> int:
    """一组 chunk 文本的总 token 数（用于预算规划）。"""
    return sum(estimate_tokens(c.text) for c in chunks)
