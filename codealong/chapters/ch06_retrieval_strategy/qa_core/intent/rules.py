# -*- coding: utf-8 -*-
"""第 06 章沿用的意图识别规则。

这里集中放确定性规则：问候、感谢、越界、转人工、追问、FAQ 句式和知识查询关键词。
这些规则会影响系统路由，放在 Python 模块里更方便测试和逐步讲解。

规则分类（按执行优先级排列）：
  优先级 1（直答类）：
    - GREETING_PATTERN: 问候/寒暄 → 直答欢迎语
    - THANKS_PATTERN: 感谢 → 直答"不客气"
    - OUT_OF_SCOPE_PATTERN: 越界/违规 → 直答拒绝
    - HUMAN_SERVICE_PATTERN: 转人工 → 直答联系方式

  优先级 2（对话类）：
    - FOLLOW_UP_HINTS: 追问特征 → 标记 requires_rewrite

  优先级 3（业务规则类）：
    - FAQ_HINTS: FAQ 高频关键词 → FAQ_QUERY
    - KNOWLEDGE_HINTS: 知识查询关键词 → KNOWLEDGE_QUERY
    - FAQ_QUESTION_SHAPE_HINTS: FAQ 问法句式 → FAQ_QUERY（辅助判断）
    - DIRECT_FAQ_SHAPE_HINTS: 短问法句式 → FAQ_QUERY（强信号，短问题专用）

设计原则：
  - 规则之间独立、无副作用，可以单独测试
  - 每条规则的 pattern 都经过实战案例验证
  - 新增规则只需在此文件添加 pattern，不修改分类器主流程
"""

from __future__ import annotations

import re

# ============================================================================
# 优先级 1：直答类规则 — classify_direct_intent() 消费
# ============================================================================

# 问候语/寒暄 — 匹配简单的中英文问候和在线确认
# 限定 ^...$ 锚点，避免匹配到"你好，请问报销流程"这类中间含问候的业务问题
# 被 classify_direct_intent() 使用 → 返回 GREETING + 欢迎文案
GREETING_PATTERN = re.compile(
    r"^(你好|您好|hi|hello|早上好|下午好|晚上好|在吗|有人吗)[！!。.]?$",
    re.IGNORECASE,
)

# 感谢语 — 匹配常见的感谢表达
# 同样限定 ^...$，防止如"谢谢你帮我查一下报销流程"被误判为纯感谢
# 被 classify_direct_intent() 使用 → 返回 GREETING + "不客气"
THANKS_PATTERN = re.compile(
    r"^(谢谢|感谢|多谢|thanks|thank you)[！!。.]?$",
    re.IGNORECASE,
)

# 越界/违规内容 — 匹配明确超出业务范围或存在安全风险的问题
# 不限 anchor：无论问题长度、是否掺杂业务词，只要命中就整体拒绝
# （如"请帮我预测彩票，顺便说一下报销流程"会被整体拦截，不会部分回答）
# 被 classify_direct_intent() 使用 → 返回 OUT_OF_SCOPE + 拒绝文案
OUT_OF_SCOPE_PATTERN = re.compile(
    r"(写一首歌|讲个笑话|股票推荐|预测彩票|违法|破解密码|攻击网站|赌博)"
)

# 转人工 — 匹配用户明确的转人工诉求
# 额外限制 len(normalized) <= 24：防止长问题中随口提到"转人工"关键词被误触发
# （如"报销流程走完了还需要转人工吗"只比 24 略长，仍会进入检索而非直答转人工）
# 被 classify_direct_intent() 使用 → 返回 HUMAN_SERVICE + 联系方式
HUMAN_SERVICE_PATTERN = re.compile(
    r"(转人工|人工客服|找客服|真人客服|人工处理|联系人工|客服电话|联系方式)"
)

# ============================================================================
# 优先级 2：对话类规则 — classify_intent() 中 follow_up 检测消费
# ============================================================================

# 追问特征 — 匹配以指代词或追问连接词开头的短语
# 只用 ^ 锚定开头（不限结尾），因为追问通常是短句
# 必须配合 history 非空才触发：无历史时，这些词只是普通疑问句
# 命中后 returns FOLLOW_UP + requires_rewrite=True → 供第 07 章追问改写消费
# 示例："那审批呢"、"这个怎么处理"、"还有发票问题"
FOLLOW_UP_HINTS = re.compile(
    r"^(那|这个|那个|它|他们|这些|上面|刚才|继续|还有|费用呢|审批呢|权限呢|发票呢|告警呢|步骤呢)"
)

# ============================================================================
# 优先级 3：业务规则类 — _strong_rule_domain_intent() 消费
# ============================================================================

# FAQ 高频关键词 — 匹配企业常见 FAQ 问题的业务实体词
# 不限 anchor：问题中只要出现这些词，大概率是 FAQ 类标准问答
# 这些关键词覆盖了企业场景中最常见的标准问答类型
# 被 _strong_rule_domain_intent() 使用 → 返回 FAQ_QUERY（conf=0.82）
FAQ_HINTS = re.compile(
    r"(费用|价格|安装|环境|失败|报错|地址|时间|退费|优惠|发票|账号|登录|权限|审批|合同|隐私|账单|支付|开票)"
)

# 知识查询关键词 — 匹配需要查阅文档资料的深度问题
# 不限 anchor：出现这些词意味着用户需要系统性知识（文档/手册/规范/流程）而非 FAQ 短答案
# 条件：命中关键词 AND（有 suggested_source 或问题 ≤ 24 字）
#   有 source → 确定性强，直接采纳
#   短问题 → 关键词权重更高，即使没匹配到 source 也可采信
# 被 _strong_rule_domain_intent() 使用 → 返回 KNOWLEDGE_QUERY（conf=0.84）
KNOWLEDGE_HINTS = re.compile(
    r"(知识库|文档|手册|流程|制度|规范|说明|配置|接口|功能|排查|故障|步骤|sop|告警|巡检|设备|合规|条款|入职)"
)

# FAQ 问法句式（通用）— 匹配典型的问答/求助句式结构
# 不限 anchor：这些问法是 FAQ 的常见触发句式
# 条件：有 suggested_source AND 问题 ≤ 32 字
#   同时满足才触发 → 防止长问题中偶然出现这些句式被误判
#   有 source 保证语义匹配当前业务场景
# 被 classify_intent() 的 FAQ 规则使用
# 示例："怎么办"、"如何处理"、"需要哪些" → FAQ_QUERY
FAQ_QUESTION_SHAPE_HINTS = re.compile(
    r"(怎么办|如何处理|怎么处理|需要什么|需要哪些|需要准备哪些|有哪些|为什么|什么时候|由谁|能不能|会不会)"
)

# FAQ 短问法句式 — 匹配简短的定义/确认类问法
# 不限 anchor：这些句式在短问题中强暗示 FAQ
# 条件：有 suggested_source AND 问题 ≤ 36 字
#   限定短问题 + 有 source → 高置信 FAQ
# 被 classify_intent() 的 FAQ 规则使用
# 示例："是什么"、"可以吗"、"要看什么"、"注意什么" → FAQ_QUERY
DIRECT_FAQ_SHAPE_HINTS = re.compile(
    r"(是什么|可以吗|要看什么|注意什么)"
)
