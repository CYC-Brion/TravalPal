# TravelPal AI旅行规划助手 - 从头开始开发指南

## 📋 目录
1. [项目概述](#项目概述)
2. [技术栈选择](#技术栈选择)
3. [项目架构设计](#项目架构设计)
4. [开发步骤](#开发步骤)
5. [核心模块实现](#核心模块实现)
6. [测试与部署](#测试与部署)

---

## 项目概述

### 功能需求
- 用户通过自然语言输入旅行需求
- AI分析需求并提取关键信息（目的地、天数、人数、预算等）
- 智能推荐景点、规划行程
- 搜索附近美食、酒店
- 计算交通路线和距离
- 查询天气信息
- 实时显示AI思考过程和工具调用

### 核心特性
- **AI Agent架构**：使用LLM进行任务分解和智能决策
- **实时通信**：WebSocket双向通信，实时显示处理过程
- **多工具集成**：OpenAI API + 高德地图API
- **动态任务规划**：基于LLM的任务分解，智能决定执行顺序

---

## 技术栈选择

### 后端
- **FastAPI**：现代、快速的Web框架，支持异步
- **LangChain**：LLM应用开发框架
- **Pydantic**：数据验证和序列化
- **WebSocket**：实时双向通信
- **httpx**：异步HTTP客户端（调用外部API）

### 前端
- **原生HTML/CSS/JavaScript**：简单直接，无需构建工具
- **WebSocket API**：实时接收后端消息

### 外部服务
- **OpenAI API**：LLM能力（GPT-4）
- **高德地图API**：地理信息、路线规划、POI搜索、天气

---

## 项目架构设计

### 目录结构
```
travelpal/
├── main.py                 # FastAPI应用入口
├── requirements.txt        # Python依赖
├── .env                    # 环境变量（不提交到Git）
├── env.example            # 环境变量示例
│
├── backend/               # 后端代码
│   ├── __init__.py
│   ├── agents/           # AI Agent
│   │   ├── __init__.py
│   │   └── travel_agent.py
│   ├── tools/            # 工具集合
│   │   ├── __init__.py
│   │   └── travel_tools.py
│   ├── models/           # 数据模型
│   │   ├── __init__.py
│   │   └── schemas.py
│   └── api/              # API路由
│       ├── __init__.py
│       ├── chat.py       # HTTP API
│       └── websocket.py  # WebSocket API
│
└── frontend/             # 前端代码
    ├── templates/        # HTML模板
    │   └── index.html
    └── static/           # 静态资源
        ├── css/
        │   └── style.css
        └── js/
            └── app.js
```

### 架构分层
```
┌─────────────────┐
│   前端 (Web)    │  ← HTML/CSS/JavaScript
│  WebSocket客户端 │
└────────┬────────┘
         │ WebSocket
         │
┌────────▼────────┐
│  FastAPI后端    │
│  ┌───────────┐  │
│  │ WebSocket │  │  ← 实时通信
│  │  路由     │  │
│  └─────┬─────┘  │
│        │        │
│  ┌─────▼─────┐  │
│  │TravelAgent│  │  ← AI代理核心
│  └─────┬─────┘  │
│        │        │
│  ┌─────▼─────┐  │
│  │TravelTools│  │  ← 工具集合
│  └─────┬─────┘  │
└────────┼────────┘
         │
    ┌────┴────┐
    │         │
┌───▼───┐ ┌──▼────┐
│OpenAI │ │高德地图│
│  API  │ │  API  │
└───────┘ └───────┘
```

---

## 开发步骤

### 阶段1：项目初始化（1-2小时）

#### 1.1 创建项目目录
```bash
mkdir travelpal
cd travelpal
mkdir -p backend/{agents,tools,models,api}
mkdir -p frontend/{templates,static/{css,js}}
```

#### 1.2 创建虚拟环境
```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

#### 1.3 创建 requirements.txt
```txt
fastapi>=0.100.0
uvicorn>=0.20.0
websockets>=11.0
langchain>=0.1.0
langchain-openai>=0.0.1
pydantic>=2.0.0
python-multipart>=0.0.5
jinja2>=3.0.0
python-dotenv>=1.0.0
httpx>=0.24.0
aiofiles>=23.0.0
```

#### 1.4 安装依赖
```bash
pip install -r requirements.txt
```

#### 1.5 创建环境变量文件
创建 `.env` 和 `env.example`：
```bash
# env.example
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_API_BASE=
AMAP_API_KEY=your_amap_api_key_here
AMAP_WEATHER_URL=https://restapi.amap.com/v3/weather/weatherInfo
AMAP_GEOCODE_URL=https://restapi.amap.com/v3/geocode/geo
AMAP_DRIVING_ROUTE_URL=https://restapi.amap.com/v3/direction/driving
AMAP_TRANSIT_ROUTE_URL=https://restapi.amap.com/v3/direction/transit/integrated
AMAP_WALKING_ROUTE_URL=https://restapi.amap.com/v3/direction/walking
AMAP_POI_TEXT_URL=https://restapi.amap.com/v3/place/text
AMAP_POI_AROUND_URL=https://restapi.amap.com/v3/place/around
PORT=8000
DEBUG=True
```

---

### 阶段2：数据模型设计（30分钟）

#### 2.1 创建 `backend/models/schemas.py`
定义所有数据模型：
- `ChatMessage`：聊天消息
- `ThinkingStep`：思考步骤
- `ToolCall`：工具调用
- `Task`：任务（用于LLM任务分解）
- `TravelPlan`：旅行计划
- `ChatRequest/Response`：API请求/响应

**设计要点**：
- 使用Pydantic进行数据验证
- 所有模型继承自`BaseModel`
- 使用类型提示（Type Hints）
- 时间戳自动生成

---

### 阶段3：工具层实现（2-3小时）

#### 3.1 创建 `backend/tools/travel_tools.py`
实现 `TravelTools` 类，包含所有工具方法：

**核心方法**：
1. `search_attractions(destination, days)` - 搜索景点
   - 使用OpenAI LLM推荐景点
   - 调用高德地图POI搜索获取坐标
   - 返回景点详细信息

2. `get_weather(destination, start_date, end_date)` - 获取天气
   - 调用高德地图天气API
   - 格式化天气数据

3. `geocode_address(address, city)` - 地理编码
   - 地址转坐标

4. `get_route_info(...)` - 路线规划
   - 调用驾车、公交、步行三种API
   - 比较选择最快方式
   - 返回推荐路线和比较过程

5. `search_nearby_restaurants(lng, lat, city, radius)` - 搜索附近餐厅
   - 使用POI周边搜索
   - 过滤餐饮类型
   - 返回餐厅信息

6. `search_nearby_hotels(lng, lat, city, travelers, radius)` - 搜索附近酒店
   - 使用POI周边搜索
   - 根据人数推荐房型
   - 估算价格

**实现要点**：
- 所有API调用使用`httpx.AsyncClient`（异步）
- 添加错误处理和降级方案
- 使用环境变量配置API URL
- 返回统一的数据格式

---

### 阶段4：AI Agent实现（3-4小时）

#### 4.1 创建 `backend/agents/travel_agent.py`
实现 `TravelAgent` 类，核心AI代理：

**核心流程**：
```
用户输入
  ↓
_analyze_request()      # 分析需求，提取信息
  ↓
_plan_travel()          # 创建TravelPlan对象
  ↓
_execute_tasks_with_llm_decomposition()  # LLM任务分解
  ├─ _decompose_tasks_with_llm()         # 使用LLM分解任务
  ├─ _get_executable_tasks()             # 获取可执行任务
  └─ _execute_task()                     # 执行任务
  ↓
_plan_detailed_itinerary()  # 规划详细行程
  ├─ _plan_itinerary_with_llm()          # LLM规划行程
  ├─ 搜索每个景点附近美食
  ├─ 计算景点间交通距离
  └─ 搜索酒店（如果天数>1）
  ↓
_generate_response()    # 生成最终回复
```

**关键方法**：

1. **`process_message()`** - 主入口
   - 管理会话状态
   - 协调整个流程
   - 返回ChatResponse

2. **`_decompose_tasks_with_llm()`** - LLM任务分解
   - 构建提示词，包含当前状态和可用工具
   - 调用LLM生成任务列表
   - 解析JSON返回Task对象列表

3. **`_execute_task()`** - 执行任务
   - 根据task.tool_name调用对应工具
   - 记录工具调用结果
   - 更新任务状态

4. **`_plan_detailed_itinerary()`** - 详细行程规划
   - 获取景点信息
   - 使用LLM规划每日行程
   - 为每个景点搜索美食
   - 计算交通距离
   - 搜索酒店（条件判断）

5. **`_build_travel_response()`** - 构建回复
   - 格式化详细行程
   - 包含时间、评分、描述
   - 添加美食、交通、酒店信息

**实现要点**：
- 使用状态字典（state）管理会话数据
- 实时发送思考步骤和工具调用（通过callback）
- 任务依赖管理（检查dependencies）
- 错误处理和降级方案

---

### 阶段5：API层实现（1-2小时）

#### 5.1 创建 `backend/api/websocket.py`
实现WebSocket端点：

**核心功能**：
- WebSocket连接管理
- 实时消息推送
- 会话管理

**实现要点**：
- 使用FastAPI的WebSocket
- 定义`send_realtime_message`回调函数
- 流式输出最终回复
- 错误处理和连接清理

#### 5.2 创建 `backend/api/chat.py`
实现HTTP API端点（可选，用于非实时场景）

---

### 阶段6：前端实现（2-3小时）

#### 6.1 创建 `frontend/templates/index.html`
- 聊天界面布局
- 消息显示区域
- 输入框和发送按钮
- 加载指示器

#### 6.2 创建 `frontend/static/css/style.css`
- 现代化UI设计
- 消息气泡样式
- 工具调用信息展示
- 响应式布局

#### 6.3 创建 `frontend/static/js/app.js`
**核心功能**：
- WebSocket连接管理
- 消息发送和接收
- 实时显示思考步骤
- 实时显示工具调用
- 流式显示回复内容
- UI交互（发送、清空等）

**关键方法**：
- `connectWebSocket()` - 建立连接
- `sendMessage()` - 发送消息
- `handleWebSocketMessage()` - 处理消息
- `showThinkingStep()` - 显示思考步骤
- `showToolCall()` - 显示工具调用
- `showAssistantMessageStream()` - 流式显示回复

---

### 阶段7：主应用入口（30分钟）

#### 7.1 创建 `main.py`
- 创建FastAPI应用
- 配置静态文件和模板
- 注册路由
- 启动服务器

---

## 核心模块实现

### 1. LLM任务分解实现

**设计思路**：
- 使用LLM分析当前状态
- 生成任务列表（JSON格式）
- 每个任务包含：ID、名称、工具、参数、优先级、依赖
- 根据依赖关系动态执行

**提示词设计**：
```
你是一个智能任务规划助手。
当前状态：{状态信息}
可用工具：{工具列表}
规则：{执行规则}
请返回任务列表（JSON格式）
```

### 2. 实时通信实现

**设计思路**：
- 后端：定义callback函数，在关键步骤调用
- 前端：WebSocket监听，实时更新UI
- 消息类型：thinking、tool_call、response_stream、response

### 3. 错误处理策略

**多层降级**：
1. LLM失败 → 使用默认任务列表
2. API失败 → 使用模拟数据
3. 解析失败 → 使用简单规划

---

## 测试与部署

### 测试步骤

1. **单元测试**
   - 测试每个工具方法
   - 测试数据模型验证

2. **集成测试**
   - 测试完整流程
   - 测试WebSocket通信

3. **端到端测试**
   - 模拟用户操作
   - 验证所有功能

### 部署

1. **环境配置**
   - 设置所有环境变量
   - 配置API密钥

2. **启动服务**
   ```bash
   python main.py
   # 或
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```

3. **访问应用**
   - 打开浏览器访问 `http://localhost:8000`

---

## 开发最佳实践

### 1. 代码组织
- 模块化设计，职责分离
- 使用类型提示
- 添加文档字符串

### 2. 错误处理
- 所有API调用添加try-except
- 提供降级方案
- 记录错误日志

### 3. 性能优化
- 使用异步编程（async/await）
- 并行执行无依赖任务
- 缓存重复请求

### 4. 可维护性
- 清晰的代码结构
- 详细的注释
- 统一的命名规范

---

## 关键决策点

### 1. 为什么使用LLM任务分解？
- **灵活性**：可以根据状态动态调整
- **智能性**：AI理解上下文，做出最佳决策
- **可扩展性**：添加新工具无需修改核心逻辑

### 2. 为什么使用WebSocket？
- **实时性**：用户可以立即看到处理过程
- **交互性**：双向通信，更好的用户体验
- **透明性**：展示AI的思考过程，增加信任

### 3. 为什么分离工具层和Agent层？
- **职责分离**：工具只负责API调用，Agent负责决策
- **可测试性**：可以单独测试工具
- **可复用性**：工具可以在其他地方使用

---

## 常见问题

### Q1: 如何处理LLM返回格式不一致？
A: 添加JSON解析的容错处理，支持多种格式（带/不带markdown代码块）

### Q2: 如何优化API调用速度？
A: 并行执行无依赖任务，使用异步HTTP客户端

### Q3: 如何处理API限流？
A: 添加重试机制，使用指数退避策略

### Q4: 如何扩展新功能？
A: 在TravelTools中添加新工具，在LLM提示词中说明，Agent会自动使用

---

## 总结

这个项目的核心是**AI Agent架构**，通过LLM进行智能任务分解和决策，结合多个外部API提供完整的旅行规划服务。

**开发顺序建议**：
1. 先实现数据模型（明确数据结构）
2. 再实现工具层（基础能力）
3. 然后实现Agent层（核心逻辑）
4. 最后实现API和前端（用户界面）

**关键成功因素**：
- 清晰的架构设计
- 完善的错误处理
- 良好的用户体验
- 详细的日志记录

祝你开发顺利！🚀

