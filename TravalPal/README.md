# TravelPal - AI旅行规划助手

一个基于AI的智能旅行规划系统，使用OpenAI GPT-4进行智能分析和推荐，集成高德地图API提供真实的天气、路线规划和POI搜索功能。

## 📋 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [项目结构](#项目结构)
- [技术栈](#技术栈)
- [环境要求](#环境要求)
- [安装配置](#安装配置)
- [运行项目](#运行项目)
- [使用说明](#使用说明)
- [API文档](#api文档)
- [核心功能说明](#核心功能说明)
- [开发说明](#开发说明)

## 🎯 项目简介

TravelPal是一个智能旅行规划助手，能够：
- 理解用户的自然语言旅行需求
- 使用AI推荐合适的景点和行程安排
- 集成高德地图API获取真实的地理信息、天气、路线规划
- 提供详细的每日行程安排，包括景点、美食、酒店推荐
- 实时显示AI的思考过程和工具调用过程
- 支持流式输出，提供流畅的用户体验

## ✨ 功能特性

### 核心功能

1. **智能需求分析**
   - 使用GPT-4分析用户的自然语言输入
   - 自动提取目的地、旅行天数、人数、预算、偏好等信息
   - 实时显示AI的思考过程

2. **景点推荐**
   - 基于目的地和旅行天数，使用AI推荐合适的景点
   - 包含景点描述、游玩时长、门票价格、评分等信息
   - 自动获取景点的地理位置坐标

3. **智能行程规划**
   - 根据景点信息生成合理的每日行程安排
   - 考虑景点开放时间、地理位置、游玩时长
   - 自动安排到达时间、游玩时长、离开时间

4. **交通方式分析**
   - 自动计算景点之间的最佳交通方式
   - 比较驾车、公共交通、步行三种方式
   - 选择耗时最短的交通方式
   - 显示详细的路线信息和费用

5. **美食推荐**
   - 为每个景点搜索附近2公里内的特色餐厅
   - 显示餐厅名称、距离、评分、价格、特色菜品

6. **酒店推荐**
   - 为每天最后一个景点推荐附近3公里内的酒店
   - 根据旅行人数推荐合适的房型
   - 显示酒店价格、评分、地址
   - 计算从景点到酒店的交通方式
   - 推荐酒店附近的美食

7. **天气信息**
   - 获取旅行期间的天气预报
   - 支持多种日期格式识别（如"11.11"、"下周三"等）
   - 显示温度、天气状况、风向等信息

8. **实时交互**
   - WebSocket实时通信
   - 流式输出对话内容
   - 实时显示AI思考步骤和工具调用
   - 透明的加载提示，不遮挡对话内容

## 📁 项目结构

```
cursor/
├── main.py                 # FastAPI应用入口
├── requirements.txt        # Python依赖包
├── env.example            # 环境变量配置示例
├── README.md              # 项目文档
│
├── backend/               # 后端代码
│   ├── __init__.py
│   ├── agents/            # AI代理
│   │   ├── __init__.py
│   │   └── travel_agent.py    # 旅行规划代理（核心逻辑）
│   │
│   ├── api/               # API路由
│   │   ├── __init__.py
│   │   ├── chat.py        # 聊天API（REST）
│   │   └── websocket.py   # WebSocket实时通信
│   │
│   ├── models/            # 数据模型
│   │   ├── __init__.py
│   │   └── schemas.py     # Pydantic数据模型定义
│   │
│   ├── tools/             # 工具集合
│   │   ├── __init__.py
│   │   └── travel_tools.py    # 旅行相关工具（高德地图API集成）
│   │
│   └── services/          # 服务层
│       ├── __init__.py
│       └── (预留PDF生成等服务)
│
└── frontend/              # 前端代码
    ├── static/            # 静态资源
    │   ├── css/
    │   │   └── style.css  # 样式文件
    │   └── js/
    │       └── app.js      # 前端应用逻辑
    └── templates/         # HTML模板
        └── index.html     # 主页面
```

## 🛠 技术栈

### 后端技术

- **FastAPI**: 现代、快速的Web框架，用于构建API
- **WebSocket**: 实时双向通信
- **LangChain**: AI应用开发框架
- **LangChain OpenAI**: OpenAI GPT-4集成
- **Pydantic**: 数据验证和序列化
- **httpx**: 异步HTTP客户端，用于调用高德地图API
- **Uvicorn**: ASGI服务器
- **python-dotenv**: 环境变量管理

### 前端技术

- **原生JavaScript**: 前端应用逻辑
- **HTML5/CSS3**: 页面结构和样式
- **WebSocket API**: 实时通信
- **Font Awesome**: 图标库

### 第三方API

- **OpenAI GPT-4**: AI智能分析和推荐
- **高德地图API**: 
  - 天气查询API
  - 地理编码API
  - 路径规划API（驾车、公交、步行）
  - POI搜索API（文本搜索、周边搜索、详情查询）

## 📦 环境要求

- Python 3.8+
- Node.js (可选，用于前端开发)
- OpenAI API Key
- 高德地图API Key

## ⚙️ 安装配置

### 1. 克隆项目

```bash
git clone <repository-url>
cd cursor
```

### 2. 创建虚拟环境

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

复制 `env.example` 为 `.env` 并填写配置：

```bash
cp env.example .env
```

编辑 `.env` 文件：

```env
# OpenAI配置
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_API_BASE=https://api.openai.com/v1  # 可选，自定义API端点

# 高德地图API配置
AMAP_API_KEY=your_amap_api_key_here

# 高德地图API URL配置（通常不需要修改）
AMAP_WEATHER_URL=https://restapi.amap.com/v3/weather/weatherInfo
AMAP_GEOCODE_URL=https://restapi.amap.com/v3/geocode/geo
AMAP_DRIVING_ROUTE_URL=https://restapi.amap.com/v3/direction/driving
AMAP_TRANSIT_ROUTE_URL=https://restapi.amap.com/v3/direction/transit/integrated
AMAP_WALKING_ROUTE_URL=https://restapi.amap.com/v3/direction/walking
AMAP_POI_TEXT_URL=https://restapi.amap.com/v3/place/text
AMAP_POI_AROUND_URL=https://restapi.amap.com/v3/place/around
AMAP_POI_POLYGON_URL=https://restapi.amap.com/v3/place/polygon
AMAP_POI_DETAIL_URL=https://restapi.amap.com/v3/place/detail

# 应用配置
DEBUG=True
PORT=8000
```

### 5. 获取API密钥

#### OpenAI API Key
1. 访问 [OpenAI Platform](https://platform.openai.com/)
2. 注册/登录账号
3. 创建API Key
4. 将Key填入 `.env` 文件

#### 高德地图API Key
1. 访问 [高德开放平台](https://lbs.amap.com/)
2. 注册/登录账号
3. 创建应用，获取API Key
4. 确保开通以下服务：
   - Web服务API
   - 天气查询
   - 地理编码
   - 路径规划
   - POI搜索
5. 将Key填入 `.env` 文件

## 🚀 运行项目

### 启动服务器

```bash
python main.py
```

或者使用uvicorn直接启动：

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 访问应用

打开浏览器访问：`http://localhost:8000`

### 健康检查

访问：`http://localhost:8000/health`

## 📖 使用说明

### 基本使用流程

1. **打开应用**
   - 在浏览器中访问 `http://localhost:8000`
   - 看到TravelPal聊天界面

2. **输入旅行需求**
   - 在输入框中描述你的旅行需求
   - 例如："我想在11月11日和12日去杭州玩2天，3个人，预算5000元"
   - 支持自然语言，可以包含：
     - 目的地
     - 旅行日期（支持多种格式：11.11、下周三、今天等）
     - 旅行天数
     - 旅行人数
     - 预算范围
     - 特殊偏好（如：喜欢历史文化、喜欢自然风光等）

3. **查看实时处理过程**
   - AI会实时显示思考步骤
   - 显示调用的工具和返回结果
   - 包括：景点搜索、路线规划、天气查询等

4. **获取旅行计划**
   - 系统会生成详细的每日行程安排
   - 包含景点信息、时间安排、交通方式
   - 包含美食推荐和酒店推荐
   - 包含天气信息

### 输入示例

```
我想在11月11日和12日去杭州玩2天，3个人，预算5000元，喜欢历史文化景点
```

```
下周三去北京玩3天，2个人
```

```
这个周末去上海，4个人，预算8000，喜欢美食和购物
```

## 📡 API文档

### REST API

#### 健康检查
```
GET /health
```

#### 聊天接口
```
POST /api/chat
Content-Type: application/json

{
  "message": "用户消息",
  "session_id": "会话ID（可选）",
  "context": {}  // 上下文信息（可选）
}
```

### WebSocket API

#### 连接
```
WS /ws/{session_id}
```

#### 消息格式

**客户端发送：**
```json
{
  "message": "用户消息",
  "context": {}
}
```

**服务端发送：**

1. **思考步骤**
```json
{
  "type": "thinking_step",
  "step": "步骤名称",
  "reasoning": "思考内容",
  "timestamp": "2024-01-01T00:00:00"
}
```

2. **工具调用**
```json
{
  "type": "tool_call",
  "tool_name": "工具名称",
  "parameters": {},
  "result": {},
  "timestamp": "2024-01-01T00:00:00"
}
```

3. **流式回复**
```json
{
  "type": "response_stream",
  "content": "部分内容",
  "is_complete": false,
  "timestamp": "2024-01-01T00:00:00"
}
```

4. **最终回复**
```json
{
  "type": "response",
  "content": "完整回复内容",
  "travel_plan": {},
  "timestamp": "2024-01-01T00:00:00"
}
```

## 🔧 核心功能说明

### 1. 需求分析 (`travel_agent.py`)

使用GPT-4分析用户输入，提取关键信息：
- 目的地
- 旅行天数
- 旅行人数
- 预算范围
- 特殊偏好
- 出发时间

### 2. 景点搜索 (`travel_tools.py`)

- 使用GPT-4基于目的地和天数推荐景点
- 通过高德地图POI文本搜索获取景点坐标
- 返回景点详细信息（名称、描述、时长、价格、评分等）

### 3. 行程规划 (`travel_agent.py`)

- 使用GPT-4规划每日行程
- 考虑景点地理位置、开放时间、游玩时长
- 合理安排到达和离开时间

### 4. 路线规划 (`travel_tools.py`)

- 地理编码：将地址转换为坐标
- 路径规划：调用高德地图API获取三种交通方式
  - 驾车路线
  - 公共交通路线
  - 步行路线
- 比较分析：选择耗时最短的方式作为推荐

### 5. 美食搜索 (`travel_tools.py`)

- 使用高德地图POI周边搜索
- 搜索景点附近2公里内的餐厅
- 过滤餐饮服务类型
- 返回餐厅信息（名称、距离、评分、价格、特色）

### 6. 酒店搜索 (`travel_tools.py`)

- 使用高德地图POI周边搜索
- 搜索每天最后一个景点附近3公里内的酒店
- 根据旅行人数推荐房型
- 计算从景点到酒店的交通方式
- 搜索酒店附近的美食

### 7. 天气查询 (`travel_tools.py`)

- 支持多种日期格式识别
- 调用高德地图天气API
- 返回指定日期范围的天气预报

### 8. 实时通信 (`websocket.py`)

- WebSocket双向通信
- 实时发送思考步骤和工具调用
- 流式输出回复内容
- 支持多会话管理

## 💻 开发说明

### 代码结构说明

#### `backend/agents/travel_agent.py`
- **TravelAgent类**: 核心AI代理
- **主要方法**:
  - `process_message()`: 处理用户消息的主入口
  - `_analyze_request()`: 分析用户需求
  - `_plan_travel()`: 制定旅行计划
  - `_plan_detailed_itinerary()`: 规划详细行程
  - `_build_travel_response()`: 构建回复内容
  - `_parse_travel_dates()`: 解析日期格式

#### `backend/tools/travel_tools.py`
- **TravelTools类**: 工具集合
- **主要方法**:
  - `search_attractions()`: 搜索景点
  - `get_route_info()`: 获取路线信息
  - `search_nearby_restaurants()`: 搜索附近餐厅
  - `search_nearby_hotels()`: 搜索附近酒店
  - `get_weather()`: 获取天气信息
  - `geocode_address()`: 地理编码

#### `backend/api/websocket.py`
- WebSocket连接管理
- 实时消息发送
- 会话管理

#### `frontend/static/js/app.js`
- **TravelPalApp类**: 前端应用主类
- WebSocket连接管理
- 消息显示和流式输出
- UI交互处理

### 扩展开发

#### 添加新工具

1. 在 `travel_tools.py` 中添加新方法
2. 在 `travel_agent.py` 中调用新工具
3. 在前端 `app.js` 中添加工具调用的显示逻辑

#### 添加新功能

1. 在 `travel_agent.py` 中添加新的处理方法
2. 更新 `schemas.py` 中的数据模型（如需要）
3. 更新前端UI和交互逻辑

### 调试技巧

1. **查看控制台日志**
   - 后端：查看终端输出
   - 前端：打开浏览器开发者工具（F12）

2. **检查API调用**
   - 查看网络请求（浏览器开发者工具 -> Network）
   - 检查WebSocket消息（浏览器开发者工具 -> Network -> WS）

3. **测试工具**
   - 可以直接调用 `TravelTools` 的方法进行测试
   - 使用 `curl` 或 Postman 测试REST API

## 🐛 常见问题

### 1. OpenAI API调用失败
- 检查API Key是否正确
- 检查网络连接
- 检查API额度是否充足

### 2. 高德地图API调用失败
- 检查API Key是否正确
- 检查是否开通了相应的服务
- 检查API调用频率是否超限

### 3. WebSocket连接失败
- 检查服务器是否正常运行
- 检查端口是否被占用
- 检查防火墙设置

### 4. 前端页面无法加载
- 检查静态文件路径是否正确
- 检查浏览器控制台是否有错误
- 清除浏览器缓存

## 📝 许可证

本项目采用 MIT 许可证。

## 👥 贡献

欢迎提交Issue和Pull Request！

## 📧 联系方式

如有问题或建议，请通过Issue联系。

---

**TravelPal** - 让AI帮你规划完美的旅行 ✈️

