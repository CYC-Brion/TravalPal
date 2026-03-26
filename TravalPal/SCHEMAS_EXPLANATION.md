# Schemas 模型详细说明

本文档详细解释 `backend/models/schemas.py` 中每个数据模型的作用、字段含义和使用场景。

---

## 📋 目录

1. [ChatMessage - 聊天消息模型](#1-chatmessage---聊天消息模型)
2. [ThinkingStep - 思考步骤模型](#2-thinkingstep---思考步骤模型)
3. [ToolCall - 工具调用模型](#3-toolcall---工具调用模型)
4. [TravelPlan - 旅行计划模型](#4-travelplan---旅行计划模型)
5. [DayPlan - 单日计划模型](#5-dayplan---单日计划模型)
6. [Activity - 活动模型](#6-activity---活动模型)
7. [ChatRequest - 聊天请求模型](#7-chatrequest---聊天请求模型)
8. [Task - 任务模型](#8-task---任务模型)
9. [ChatResponse - 聊天响应模型](#9-chatresponse---聊天响应模型)

---

## 1. ChatMessage - 聊天消息模型

### 用途
表示聊天对话中的一条消息，可以是用户消息或AI助手消息。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `role` | `str` | ✅ | - | 消息角色：`"user"`（用户）或 `"assistant"`（AI助手） |
| `content` | `str` | ✅ | - | 消息内容（文本） |
| `timestamp` | `datetime` | ❌ | `datetime.now()` | 消息时间戳，自动生成 |
| `message_type` | `str` | ❌ | `"text"` | 消息类型：`"text"`（文本）、`"thinking"`（思考）、`"tool_call"`（工具调用）、`"result"`（结果） |

### 使用场景

```python
# 用户消息示例
user_msg = ChatMessage(
    role="user",
    content="我想去杭州玩2天，3个人，预算5000元"
)

# AI助手消息示例
assistant_msg = ChatMessage(
    role="assistant",
    content="好的，我来为您规划杭州2天的旅行..."
)
```

### 在系统中的位置
- 存储在 `state["messages"]` 列表中
- 用于维护对话历史
- 前端显示聊天记录

---

## 2. ThinkingStep - 思考步骤模型

### 用途
记录AI在处理用户请求时的思考过程，用于实时展示AI的推理步骤。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `step` | `str` | ✅ | - | 思考步骤的名称/标题（简短描述） |
| `reasoning` | `str` | ✅ | - | 思考过程的详细说明/推理内容 |
| `timestamp` | `datetime` | ❌ | `datetime.now()` | 思考步骤的时间戳 |

### 使用场景

```python
# 示例：分析用户需求
thinking_step = ThinkingStep(
    step="分析用户需求",
    reasoning="正在提取关键信息：目的地、天数、人数、预算等..."
)

# 示例：规划行程
thinking_step = ThinkingStep(
    step="规划详细日程",
    reasoning="正在根据景点信息和游玩时间，合理安排每日行程..."
)
```

### 在系统中的位置
- 存储在 `state["thinking_steps"]` 列表中
- 通过WebSocket实时发送到前端
- 前端显示为"思考过程"区域

### 前端显示效果
```
🤔 分析用户需求
   正在提取关键信息：目的地、天数、人数、预算等...
```

---

## 3. ToolCall - 工具调用模型

### 用途
记录AI调用工具（如搜索景点、获取天气等）的详细信息，包括调用参数和返回结果。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `tool_name` | `str` | ✅ | - | 工具名称，如：`"search_attractions"`、`"get_weather"` |
| `parameters` | `Dict[str, Any]` | ✅ | - | 调用工具时传入的参数（字典格式） |
| `result` | `Dict[str, Any]` | ❌ | `None` | 工具调用的返回结果（执行后填充） |
| `timestamp` | `datetime` | ❌ | `datetime.now()` | 工具调用的时间戳 |

### 使用场景

```python
# 示例：搜索景点
tool_call = ToolCall(
    tool_name="search_attractions",
    parameters={
        "destination": "杭州",
        "days": 2
    },
    result={
        "attractions": [
            {"name": "西湖", "rating": 4.8, ...},
            {"name": "灵隐寺", "rating": 4.6, ...}
        ],
        "total": 5
    }
)

# 示例：获取天气
tool_call = ToolCall(
    tool_name="get_weather",
    parameters={
        "destination": "杭州",
        "start_date": "2024-11-11",
        "end_date": "2024-11-12"
    },
    result={
        "weather": "🌤️ 杭州天气信息\n...",
        "source": "高德地图API"
    }
)
```

### 在系统中的位置
- 存储在 `state["tool_calls"]` 列表中
- 通过WebSocket实时发送到前端
- 前端显示为"工具调用"卡片，展示参数和结果

### 前端显示效果
```
🔧 调用工具：search_attractions
   参数：
   - destination: "杭州"
   - days: 2
   结果：
   - 找到 5 个景点
   - [展开查看详情]
```

---

## 4. TravelPlan - 旅行计划模型

### 用途
存储用户旅行计划的核心信息，是整个系统的核心数据模型。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `destination` | `str` | ✅ | - | 旅行目的地（城市名称） |
| `duration` | `int` | ✅ | - | 旅行天数 |
| `start_date` | `str` | ❌ | `None` | 出发日期（格式：YYYY-MM-DD） |
| `end_date` | `str` | ❌ | `None` | 结束日期（格式：YYYY-MM-DD） |
| `budget` | `str` | ❌ | `None` | 预算范围（字符串，如："5000元"） |
| `travelers` | `int` | ❌ | `1` | 旅行人数 |
| `preferences` | `List[str]` | ❌ | `[]` | 特殊偏好列表（如：["历史文化", "自然风光"]） |
| `itinerary` | `List[Dict[str, Any]]` | ❌ | `[]` | 详细行程安排（每日计划列表） |

### 使用场景

```python
# 创建旅行计划
travel_plan = TravelPlan(
    destination="杭州",
    duration=2,
    start_date="2024-11-11",
    end_date="2024-11-12",
    budget="5000元",
    travelers=3,
    preferences=["历史文化", "自然风光"],
    itinerary=[
        {
            "day": 1,
            "date": "2024-11-11",
            "activities": [...]
        },
        {
            "day": 2,
            "date": "2024-11-12",
            "activities": [...]
        }
    ]
)
```

### 在系统中的位置
- 存储在 `state["travel_plan"]` 中
- 作为 `ChatResponse.travel_plan` 返回给前端
- 用于生成最终回复内容

### 数据流转
```
用户输入 → 分析提取 → 创建TravelPlan → 规划行程 → 填充itinerary → 生成回复
```

---

## 5. DayPlan - 单日计划模型

### 用途
表示单日的旅行计划，包含当天的活动、住宿、餐饮、交通安排。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `day` | `int` | ✅ | - | 第几天（1, 2, 3...） |
| `date` | `str` | ✅ | - | 日期（格式：YYYY-MM-DD 或 "第一天"） |
| `activities` | `List[Dict[str, Any]]` | ✅ | - | 当天的活动列表（景点、餐厅等） |
| `accommodation` | `Dict[str, Any]` | ❌ | `None` | 住宿信息（酒店推荐） |
| `meals` | `List[Dict[str, Any]]` | ❌ | `[]` | 餐饮安排列表 |
| `transportation` | `List[Dict[str, Any]]` | ❌ | `[]` | 交通安排列表 |

### 使用场景

```python
# 单日计划示例
day_plan = DayPlan(
    day=1,
    date="2024-11-11",
    activities=[
        {
            "name": "西湖",
            "arrival_time": "09:00",
            "duration": "2-3小时",
            "departure_time": "12:00",
            "rating": 4.8,
            "cost": 0,
            "nearby_restaurants": [...]
        },
        {
            "name": "灵隐寺",
            "arrival_time": "14:00",
            "duration": "2小时",
            "departure_time": "16:00",
            "rating": 4.6,
            "cost": 45,
            "transportation_to_next": {...}
        }
    ],
    accommodation={
        "name": "杭州西湖国宾馆",
        "price": 800,
        "rating": 4.5
    },
    meals=[],
    transportation=[]
)
```

### 在系统中的位置
- 作为 `TravelPlan.itinerary` 列表中的元素
- 用于生成每日详细行程的回复内容

---

## 6. Activity - 活动模型

### 用途
表示单个活动（景点、餐厅、交通、住宿等）的详细信息。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `name` | `str` | ✅ | - | 活动名称 |
| `type` | `str` | ✅ | - | 活动类型：`"attraction"`（景点）、`"restaurant"`（餐厅）、`"transport"`（交通）、`"accommodation"`（住宿） |
| `location` | `str` | ✅ | - | 位置/地址 |
| `time` | `str` | ✅ | - | 时间（如："09:00"） |
| `duration` | `str` | ✅ | - | 持续时间（如："2-3小时"） |
| `cost` | `float` | ❌ | `None` | 费用（门票、餐费等） |
| `description` | `str` | ✅ | - | 描述信息 |
| `rating` | `float` | ❌ | `None` | 评分（0-5分） |

### 使用场景

```python
# 景点活动
activity = Activity(
    name="西湖",
    type="attraction",
    location="杭州市西湖区",
    time="09:00",
    duration="2-3小时",
    cost=0,
    description="杭州最著名的景点，风景优美...",
    rating=4.8
)

# 餐厅活动
activity = Activity(
    name="楼外楼",
    type="restaurant",
    location="杭州市西湖区",
    time="12:00",
    duration="1小时",
    cost=150,
    description="杭州著名餐厅，以杭帮菜闻名...",
    rating=4.5
)
```

### 注意
虽然定义了 `Activity` 模型，但在实际代码中，活动信息通常以字典形式存储在 `DayPlan.activities` 中，而不是直接使用 `Activity` 对象。

---

## 7. ChatRequest - 聊天请求模型

### 用途
表示前端发送给后端的聊天请求，用于HTTP API（非WebSocket场景）。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `message` | `str` | ✅ | - | 用户消息内容 |
| `session_id` | `str` | ❌ | `None` | 会话ID（用于多轮对话） |
| `context` | `Dict[str, Any]` | ❌ | `None` | 上下文信息（额外的上下文数据） |

### 使用场景

```python
# HTTP POST请求示例
request = ChatRequest(
    message="我想去杭州玩2天",
    session_id="session_12345",
    context={
        "user_id": "user_001",
        "previous_messages": [...]
    }
)
```

### 在系统中的位置
- 用于 `backend/api/chat.py` 中的HTTP API端点
- 当前项目主要使用WebSocket，此模型可能较少使用

---

## 8. Task - 任务模型

### 用途
**核心模型**：用于LLM任务分解系统，表示一个可执行的任务。这是实现智能任务分解的关键数据结构。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `task_id` | `str` | ✅ | - | 任务唯一标识符（如："task_1"） |
| `task_name` | `str` | ✅ | - | 任务名称（人类可读，如："搜索推荐景点"） |
| `description` | `str` | ✅ | - | 任务描述（详细说明） |
| `tool_name` | `str` | ❌ | `None` | 如果任务需要调用工具，指定工具名称（如："search_attractions"） |
| `parameters` | `Dict[str, Any]` | ❌ | `{}` | 工具调用的参数（字典格式） |
| `priority` | `int` | ❌ | `1` | 优先级（数字越小优先级越高，1为最高） |
| `dependencies` | `List[str]` | ❌ | `[]` | 依赖的任务ID列表（这些任务完成后才能执行此任务） |
| `status` | `str` | ❌ | `"pending"` | 任务状态：`"pending"`（待执行）、`"executing"`（执行中）、`"completed"`（已完成）、`"failed"`（失败） |
| `result` | `Dict[str, Any]` | ❌ | `None` | 任务执行结果（执行后填充） |

### 使用场景

```python
# 示例：搜索景点任务
task = Task(
    task_id="task_1",
    task_name="搜索推荐景点",
    description="搜索杭州的推荐景点，根据2天行程合理推荐",
    tool_name="search_attractions",
    parameters={
        "destination": "杭州",
        "days": 2
    },
    priority=1,
    dependencies=[],  # 无依赖，可以立即执行
    status="pending"
)

# 示例：规划行程任务（依赖景点搜索）
task = Task(
    task_id="task_3",
    task_name="规划详细行程",
    description="根据景点信息规划每日详细行程",
    tool_name="plan_itinerary",
    parameters={
        "destination": "杭州",
        "days": 2
    },
    priority=3,
    dependencies=["task_1"],  # 依赖task_1（搜索景点）完成
    status="pending"
)
```

### 在系统中的位置
- 存储在 `state["tasks"]` 列表中
- LLM生成任务列表后，系统根据依赖关系动态执行
- 任务执行完成后，状态更新为 `"completed"` 或 `"failed"`

### 任务执行流程
```
1. LLM生成任务列表 → [Task, Task, Task, ...]
2. 检查任务依赖 → 找出可执行的任务
3. 按优先级排序 → 执行优先级高的任务
4. 执行任务 → 调用对应工具
5. 更新状态 → status = "completed"
6. 检查新任务 → 依赖已满足的任务可以执行
7. 重复步骤2-6，直到所有任务完成
```

### 任务依赖示例
```
task_1 (搜索景点) → 无依赖 → 立即执行
task_2 (获取天气) → 无依赖 → 立即执行（可并行）
task_3 (规划行程) → 依赖task_1 → 等待task_1完成
task_4 (搜索美食) → 依赖task_3 → 等待task_3完成
```

---

## 9. ChatResponse - 聊天响应模型

### 用途
**最终响应模型**：表示AI处理完用户请求后返回的完整响应，包含所有相关信息。

### 字段说明

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `message` | `str` | ✅ | - | AI生成的最终回复文本（格式化后的完整行程） |
| `thinking_steps` | `List[ThinkingStep]` | ❌ | `[]` | 思考步骤列表（AI的推理过程） |
| `tool_calls` | `List[ToolCall]` | ❌ | `[]` | 工具调用列表（所有调用的工具及其结果） |
| `travel_plan` | `TravelPlan` | ❌ | `None` | 旅行计划对象（包含完整的计划信息） |
| `session_id` | `str` | ✅ | - | 会话ID |
| `timestamp` | `datetime` | ❌ | `datetime.now()` | 响应时间戳 |

### 使用场景

```python
# 完整的响应示例
response = ChatResponse(
    message="""
🌴 杭州 2日旅行攻略 🌊

📅 行程概览：
- 目的地：杭州
- 旅行天数：2天
- 旅行人数：3人
- 预算：5000元

📋 详细行程安排：
...
    """,
    thinking_steps=[
        ThinkingStep(step="分析用户需求", reasoning="..."),
        ThinkingStep(step="搜索推荐景点", reasoning="..."),
        ...
    ],
    tool_calls=[
        ToolCall(tool_name="search_attractions", ...),
        ToolCall(tool_name="get_weather", ...),
        ...
    ],
    travel_plan=TravelPlan(
        destination="杭州",
        duration=2,
        ...
    ),
    session_id="session_12345",
    timestamp=datetime.now()
)
```

### 在系统中的位置
- `TravelAgent.process_message()` 方法的返回值
- 通过WebSocket发送给前端
- 前端解析并显示所有信息

### 数据流转
```
用户输入
  ↓
TravelAgent.process_message()
  ↓
生成 ChatResponse
  ├─ message: 格式化后的文本回复
  ├─ thinking_steps: 所有思考步骤
  ├─ tool_calls: 所有工具调用
  └─ travel_plan: 完整旅行计划
  ↓
通过WebSocket发送
  ↓
前端显示
```

---

## 📊 模型关系图

```
ChatRequest (用户请求)
    ↓
TravelAgent.process_message()
    ↓
    ├─ 创建 ChatMessage (用户消息)
    ├─ 创建 ThinkingStep (思考过程)
    ├─ 创建 TravelPlan (旅行计划)
    │   └─ itinerary: List[DayPlan]
    │       └─ activities: List[Activity]
    ├─ 创建 Task (任务分解)
    └─ 创建 ToolCall (工具调用)
    ↓
ChatResponse (最终响应)
    ├─ message: str
    ├─ thinking_steps: List[ThinkingStep]
    ├─ tool_calls: List[ToolCall]
    └─ travel_plan: TravelPlan
```

---

## 🎯 模型使用总结

### 核心模型（必须理解）
1. **Task** - 任务分解系统的核心
2. **TravelPlan** - 旅行计划的核心数据结构
3. **ChatResponse** - 最终响应的完整结构

### 辅助模型（用于展示和记录）
4. **ThinkingStep** - 展示AI思考过程
5. **ToolCall** - 展示工具调用详情
6. **ChatMessage** - 记录对话历史

### 可选模型（当前较少使用）
7. **DayPlan** - 单日计划（实际以字典形式存储）
8. **Activity** - 活动信息（实际以字典形式存储）
9. **ChatRequest** - HTTP API请求（主要使用WebSocket）

---

## 💡 设计要点

1. **使用Pydantic**：自动数据验证、类型检查、序列化
2. **类型提示**：所有字段都有明确的类型，提高代码可读性
3. **默认值**：可选字段都有合理的默认值
4. **时间戳**：自动记录时间，便于调试和日志
5. **灵活性**：使用 `Dict[str, Any]` 和 `Optional` 保持灵活性

---

## 🔍 实际使用示例

### 完整流程示例

```python
# 1. 用户发送消息
user_message = "我想去杭州玩2天，3个人，预算5000元"

# 2. Agent处理
response = await agent.process_message(
    message=user_message,
    session_id="session_001"
)

# 3. 响应包含
response.message          # 格式化后的完整回复
response.thinking_steps   # [思考步骤1, 思考步骤2, ...]
response.tool_calls       # [工具调用1, 工具调用2, ...]
response.travel_plan      # TravelPlan对象
response.session_id       # "session_001"
response.timestamp        # 响应时间

# 4. 访问旅行计划详情
plan = response.travel_plan
plan.destination          # "杭州"
plan.duration            # 2
plan.itinerary           # [第1天计划, 第2天计划]
plan.itinerary[0]["activities"]  # 第1天的活动列表
```

---

希望这个详细的说明能帮助你理解每个模型的作用和用法！🎉

