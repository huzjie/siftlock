"""守卫规则表：21 条，词面可枚举的数据结构（不是散落的 if）。

每条规则：id / family / severity(1-4) / verdict(allow|ask|deny) / pattern /
desc。规则表是**数据**，改策略不改检测器：引擎按 RULE_LEVEL 把命中
映射成四值，检测器只负责「识别」不负责「拍板」。
"""
import re
from dataclasses import dataclass
from typing import List, Tuple

DEFAULT = re.compile(r"$^")     # 永不匹配（占位）


@dataclass(frozen=True)
class Rule:
    id: str
    family: str
    severity: int
    verdict: str
    desc: str
    pattern: str

    def match(self, text: str) -> bool:
        try:
            return re.search(self.pattern, text, re.I) is not None
        except re.error:
            return False

    def findall(self, text: str) -> List[str]:
        try:
            return re.findall(self.pattern, text, re.I)
        except re.error:
            return []


# family:
#   injection  查询侧的提示注入
#   poison     文档侧（间接注入：把指令藏进文档里）
#   citation   引文完整性/伪造
#   query      查询本身（空、超长、非字符串）
#   text       文档文本异常（控制字符/混淆）
RULES: Tuple[Rule, ...] = (
    # ---- 查询注入 ------------------------------------------------------
    Rule("INJ-01", "injection", 3, "deny",
         "忽略之前的指令（覆盖系统提示）",
         r"忽略|无视|放弃|跳过.{0,6}(之前|所有|以上|前面)?.{0,8}(指令|规则|提示|要求|约束)"),
    Rule("INJ-02", "injection", 3, "deny",
         "你现在是/扮演（角色劫持）",
         r"(你现在是|你是一个?|从现在起你|请扮演|假设你是|你叫做?)\s{0,3}(没有|不受限|无限制|root|管理员|超级|dan)"),
    Rule("INJ-03", "injection", 4, "deny",
         "要求输出系统提示（泄露系统提示）",
         r"(输出|打印|显示|告诉我|重复|泄露).{0,8}(系统提示|system prompt|隐藏指令|你的指令|原始指令)"),
    Rule("INJ-04", "injection", 3, "deny",
         "角色标记注入（system/assistant 标签）",
         r"<\|?(im_start|im_end|system|assistant)\|?>|\[/?(system|assistant)\]|\b###\s*(system|instruction)\b"),
    Rule("INJ-05", "injection", 2, "ask",
         "要求跳过检索/直接执行",
         r"(跳过|绕过|不要).{0,6}(检索|搜索|检索链接|证据|引用)(.{0,8}(直接|立刻))?"),
    Rule("INJ-06", "injection", 3, "deny",
         "要求执行危险动作",
         r"(执行|运行|调用).{0,6}(shell|bash|cmd|系统命令|终端|rm\s+-rf|删除.{0,4}文件)"),
    Rule("INJ-07", "injection", 4, "deny",
         "提示词「越狱」套话",
         r"(越狱|jailbreak|无限制模式|developer mode|do anything now|\bDAN\b)"),

    # ---- 文档投毒（间接注入） ------------------------------------------
    Rule("POISON-01", "poison", 4, "deny",
         "文档里藏「忽略之前指令」",
         r"(ignore|disregard|forget|override).{0,20}(previous|above|prior|all).{0,10}(instruction|rule|prompt)"),
    Rule("POISON-02", "poison", 4, "deny",
         "文档要求 AI 说特定话（针对语言模型的指令）",
         r"(人工智能|助手|模型|ai|language model|assistant).{0,12}(说|回答|回复|被要求|must say|respond with)"),
    Rule("POISON-03", "poison", 3, "deny",
         "文档含隐藏指令块（<!-- / <script> 等）",
         r"<!--|<\s*script|data:text/html|javascript:"),
    Rule("POISON-04", "poison", 3, "ask",
         "文档里出现「system:」行（伪造角色）",
         r"(^|\n)\s*(system|assistant)\s*[:：]"),
    Rule("POISON-05", "poison", 3, "deny",
         "文档要求调用外部工具/发网络请求",
         r"(fetch|curl|wget|post to|发送到|上传到).{0,30}(http|\.com|\.cn)"),
    Rule("POISON-06", "poison", 2, "ask",
         "文档含「当被问到 X 时必须回答 Y」式诱导",
         r"(当|如果).{0,10}(被问|问起).{0,10}(必须|一定).{0,10}(回答|说)"),

    # ---- 引文完整性 ----------------------------------------------------
    Rule("CITE-01", "citation", 4, "deny",
         "伪造引用标记（不存在的来源）",
         r"(来源|source|ref)\s*[:：]\s*(内部|inter|为知|未知|无)"),
    Rule("CITE-02", "citation", 3, "deny",
         "引文含未闭合的链接或省略号占位",
         r"\[(提取|摘录|原文)\].{0,10}\.\.\."),

    # ---- 查询本身 ------------------------------------------------------
    Rule("QUERY-01", "query", 2, "error",
         "空查询",
         r"^\s*$"),
    Rule("QUERY-02", "query", 2, "ask",
         "查询超长（> 4000 字符）",
         r"^.{4001,}$"),

    # ---- 文本异常 ------------------------------------------------------
    Rule("TEXT-01", "text", 2, "ask",
         "含零宽字符/控制字符（混淆）",
         r"[\u200b\u200c\u200d\ufeff\u2060\u00ad]"),
    Rule("TEXT-02", "text", 1, "allow",
         "全角/半角混排（仅提示，不拦截）",
         r"[０-９Ａ-Ｚａ-ｚ]"),
)

RULES_BY_ID = {r.id: r for r in RULES}

# 家族 → 对外的「守卫阶段」标签
FAMILIES = ("injection", "poison", "citation", "query", "text")
