# 设计文档：内在逻辑重构（v4 → v5）

## 背景

当前设计（v4）将两个 agent 的起始点设计为"无法调和的对立断言"，并以"位置甲/位置乙"命名。这产生三个问题：

1. **标签污染**：agent 和视差 agent 都收到了"甲/乙"标签，预设了对立关系
2. **哲学框架不匹配**：齐泽克/拉康/马克思/黑格尔的视差概念不是"两人对立"，而是同一事件内部的内在分裂——两个逻辑都从内部生长，并置时产生无法弥合的裂隙
3. **可读性差**：首尾强化看起来像 bug，mutable default arg 反模式，_Tee 类遮盖主流程

## 设计目标

- 位置生成：找事件内部同时运作的两个逻辑（不预设它们的关系）
- Agent：跟着逻辑走，包括跟着它的自我否定走，不知道有另一个 agent
- 视差 agent：两个输入匿名化（其一/其二），framing 改为"同一事件内部的两个逻辑走到极限后留下的东西"
- 代码：工作流在 loop.py 里一眼看清

---

## 第一节：命名重构

| 位置 | 当前 | 改后 |
|------|------|------|
| 位置生成输出格式 | `位置甲：X` / `位置乙：Y` | `逻辑一：X` / `逻辑二：Y` |
| `_parse_positions` 解析前缀 | `位置甲：` / `位置乙：` | `逻辑一：` / `逻辑二：` |
| 视差 agent user message 标签 | `【位置甲】` / `【位置乙】` | `【其一】` / `【其二】` |
| loop.py 打印标签 | `[位置甲]` / `[位置乙]` | `[逻辑一]` / `[逻辑二]` |

逻辑：`逻辑一/二` 表示这是事件内部的东西；`其一/其二` 在视差阶段故意模糊，让视差 agent 自己发现裂隙。

---

## 第二节：`POSITION_GENERATION_SYSTEM` 重写

新 prompt：

```
你的任务是读一个事件，找出它内部同时运作的两个逻辑。

逻辑不是对事件的评论，是事件本身的结构性断言：这件事在结构上意味着什么，它在做什么。

规则：
1. 两个逻辑都从事件内部生长，不是外部观察者的评论
2. 每个逻辑都能独立成立，有其内在依据
3. 不包含物理场景、感受描述、哲学家名字或方法论词汇

按以下格式输出，不要添加任何其他内容：

逻辑一：<断言>
逻辑二：<断言>

用中文写作。
```

关键改动：
- 删除"两个断言之间无法调和，不能被综合为更高立场"（对立预设）
- 改为"从事件内部生长"（内在性要求）
- 不告诉模型两个逻辑分别是什么角色（让它自己找裂隙在哪）

---

## 第三节：`build_agent_system` 重写

新 prompt（首尾强化结构保留）：

```
从这个逻辑出发，跟着它走。
{_PROHIBITIONS}

这个逻辑是：
{position}

Follow this logic wherever it leads.
If it negates itself, follow it through the negation.
Do not stop at the comfortable conclusion.
{_PROHIBITIONS}

这个逻辑是：
{position}
```

其中 `_PROHIBITIONS` 为 prompts.py 中提取的命名常量：

```python
_PROHIBITIONS = """\
禁止：
- 使用第一人称（我/我们）
- 代入性描写或虚构场景
- 修辞断言（"X里没有Y"之类的宣告）
- 编号列表或小标题"""
```

关键改动：
- `Push your position` → `Follow this logic wherever it leads`
- `Do not back down` → `If it negates itself, follow it through the negation`
- 删除"综合、平衡或回应另一个位置"——agent 不知道有另一个 agent
- 禁令列表提取为 `_PROHIBITIONS` 常量，首尾引用，意图明确

`AGENT_TASK` 同步更新：
```
Follow this logic wherever it leads.
If it negates itself, follow it through the negation.
Do not stop at the comfortable conclusion.
```

`AGENT_CONTINUE` 不变：`继续往前走，不要重复上轮内容。`

---

## 第四节：视差 agent 输入与 system framing

**user message**：
```python
user_content = "【其一】\n" + output_a + "\n\n【其二】\n" + output_b
```

**`build_parallax_naming_system` 开头**：

当前：`你分析同一件事，来自不同位置的视角。`

改为：`你分析同一件事内部的两个逻辑，各自被推到了极限。`

其余禁令、首尾强化结构、历史约束逻辑不变。

---

## 第五节：可读性

### 核心目标
loop.py 的工作流一眼看清——`run_dialectic` 读起来像流程注释，不被工具代码打断。

### 具体改动

**loop.py**：
- `_Tee` 类移到文件末尾，`run_dialectic` 放在文件顶部（import 之后）
- step 注释统一为 `# ── 步骤N：描述 ──` 风格，编号连续

**prompts.py**：
- 提取 `_PROHIBITIONS` 常量（消除首尾强化的"看起来像 bug"问题）
- `build_parallax_naming_system` 的视差 base 同理，提取 `_PARALLAX_BASE` 常量

**agents.py**：
- 修复 mutable default arg 反模式：
  ```python
  # 改前
  async def run_parallax_naming(..., parallax_history: list[str] = []):
  # 改后
  async def run_parallax_naming(..., parallax_history: list[str] | None = None):
      if parallax_history is None:
          parallax_history = []
  ```

---

## 改动范围总结

| 文件 | 改动 |
|------|------|
| `prompts.py` | 重写 `POSITION_GENERATION_SYSTEM`；重写 `build_agent_system`；更新 `AGENT_TASK`；提取 `_PROHIBITIONS` / `_PARALLAX_BASE` 常量；更新 `build_parallax_naming_system` 开头 |
| `agents.py` | `run_parallax_naming` user message 标签改为其一/其二；修复 mutable default arg |
| `loop.py` | 打印标签改为逻辑一/逻辑二；`_Tee` 移到末尾；step 注释统一 |
| `search.py` | 不动 |
| `main.py` | 不动 |

## 不做的事

- 不改视差 prompt 的哲学内容（禁令、首尾强化策略）
- 不改收敛判断逻辑
- 不改 deepseek-reasoner 设置
- 不改 per-round 搜索逻辑（那是另一个问题）
