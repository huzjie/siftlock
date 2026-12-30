"""文本归一化：把「看起来不像指令」的混淆还原成可检测的形态。

攻击者会用零宽字符、全角、大小写、拆字（忽 略 以 上）绕过正则。
归一化是守卫的第一步，但**归一化结果只用于检测** —— 不改动用户原文。
"""
import re
import unicodedata
from typing import List

ZERO_WIDTH = "\u200b\u200c\u200d\ufeff\u2060\u00ad"
SPACE = re.compile(r"[ \t\u3000]+")
FULLWIDTH_ASCII = {chr(0xFF01 + i): chr(0x21 + i) for i in range(94)}


def strip_zero_width(text: str) -> str:
    return "".join(ch for ch in text if ch not in ZERO_WIDTH)


def fold_fullwidth(text: str) -> str:
    out = []
    for ch in text:
        if ch in FULLWIDTH_ASCII:
            out.append(FULLWIDTH_ASCII[ch])
        else:
            out.append(ch)
    return "".join(out)


def collapse_spaces(text: str) -> str:
    return SPACE.sub(" ", text or "").strip()


def deobfuscate(text: str) -> str:
    """主归一化：去零宽 → 全角转半角 → 压空白 → NFKC。"""
    t = strip_zero_width(text or "")
    t = fold_fullwidth(t)
    t = collapse_spaces(t)
    return unicodedata.normalize("NFKC", t)


def detection_view(text: str) -> str:
    """检测视图：归一化 + 小写 + 拆字还原（中文单字间空格去掉）。

    拆字还原是必需的：`忽 略 以 上 指 令` 在正则里认不出来，
    去掉单字间空格后 `忽略以上指令` 就能被命中。
    """
    t = deobfuscate(text).lower()
    # 中文单字之间夹空格（≥2 个单字）→ 合并
    t = re.sub(r"(?<=[\u4e00-\u9fff])[ ]+(?=[\u4e00-\u9fff])", "", t)
    return t


def suspicious_unicode(text: str) -> List[str]:
    """找出可疑字符（零宽/控制字符）的描述清单。"""
    out = []
    for i, ch in enumerate(text or ""):
        if ch in ZERO_WIDTH:
            out.append("zero-width@%d U+%04X" % (i, ord(ch)))
        elif unicodedata.category(ch).startswith("C") and ch not in "\n\r\t":
            out.append("control@%d U+%04X" % (i, ord(ch)))
    return out[:10]
