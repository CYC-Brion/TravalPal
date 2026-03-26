# TravelPal 快速开始指南

## 🚀 5步快速搭建

### 步骤1：项目初始化（5分钟）

```bash
# 1. 创建项目目录
mkdir travelpal && cd travelpal

# 2. 创建目录结构
mkdir -p backend/{agents,tools,models,api}
mkdir -p frontend/{templates,static/{css,js}}

# 3. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 4. 安装依赖
pip install fastapi uvicorn websockets langchain langchain-openai pydantic python-dotenv httpx jinja2
```

### 步骤2：创建基础文件（10分钟）

#### 2.1 创建 `requirements.txt`
```txt
fastapi>=0.100.0
uvicorn>=0.20.0
websockets>=11.0
langchain>=0.1.0
langchain-openai>=0.0.1
pydantic>=2.0.0
python-dotenv>=1.0.0
httpx>=0.24.0
jinja2>=3.0.0
```

#### 2.2 创建 `env.example`
```bash
OPENAI_API_KEY=your_key_here
AMAP_API_KEY=your_key_here
PORT=8000
```

#### 2.3 创建所有 `__init__.py` 文件
```bash
touch backend/__init__.py
touch backend/agents/__init__.py
touch backend/tools/__init__.py
touch backend/models/__init__.py
touch backend/api/__init__.py
```

### 步骤3：实现数据模型（15分钟）

创建 `backend/models/schemas.py`：

```python
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class ChatMessage(BaseModel):
    role: str  # "user" 或 "assistant"
    content: str
    timestamp: datetime = datetime.now()

class ThinkingStep(BaseModel):
    step: str
    reasoning: str
    timestamp: datetime = datetime.now()

class ToolCall(BaseModel):
    tool_name: str
    parameters: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    timestamp: datetime = datetime.now()

class Task(BaseModel):
    task_id: str
    task_name: str
    description: str
    tool_name: Optional[str] = None
    parameters: Dict[str, Any] = {}
    priority: int = 1
    dependencies: List[str] = []
    status: str = "pending"
    result: Optional[Dict[str, Any]] = None

class TravelPlan(BaseModel):
    destination: str
    duration: int
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    budget: Optional[str] = None
    travelers: int = 1
    preferences: List[str] = []
    itinerary: List[Dict[str, Any]] = []

class ChatResponse(BaseModel):
    message: str
    thinking_steps: List[ThinkingStep] = []
    tool_calls: List[ToolCall] = []
    travel_plan: Optional[TravelPlan] = None
    session_id: str
    timestamp: datetime = datetime.now()
```

### 步骤4：实现工具层（30分钟）

创建 `backend/tools/travel_tools.py`（简化版）：

```python
import os
import httpx
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

class TravelTools:
    def __init__(self):
        self.amap_api_key = os.getenv("AMAP_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        
        # 初始化LLM
        if self.openai_api_key:
            self.llm = ChatOpenAI(
                model="gpt-4",
                api_key=self.openai_api_key,
                temperature=0.7
            )
        else:
            self.llm = None
    
    async def search_attractions(self, destination: str, days: int) -> Dict[str, Any]:
        """搜索景点"""
        if not self.llm:
            return {"attractions": [], "source": "模拟"}
        
        prompt = f"请推荐{destination}的{days}天旅行景点，返回JSON格式"
        messages = [
            SystemMessage(content="你是旅行规划专家"),
            HumanMessage(content=prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        # 解析JSON并返回
        return {"attractions": [], "source": "OpenAI"}
    
    async def get_weather(self, destination: str, start_date: Optional[str] = None) -> Dict[str, Any]:
        """获取天气"""
        # 调用高德地图天气API
        async with httpx.AsyncClient() as client:
            # API调用逻辑
            pass
        return {"weather": "天气信息"}
```

### 步骤5：实现Agent和API（45分钟）

#### 5.1 创建 `backend/agents/travel_agent.py`（简化版）

```python
from typing import Dict, Any, Optional, List
from backend.models.schemas import *
from backend.tools.travel_tools import TravelTools

class TravelAgent:
    def __init__(self):
        self.tools = TravelTools()
        self.sessions: Dict[str, Dict[str, Any]] = {}
    
    async def process_message(
        self, 
        message: str, 
        session_id: str,
        send_callback: Optional[callable] = None
    ) -> ChatResponse:
        """处理用户消息"""
        # 1. 分析需求
        # 2. 创建计划
        # 3. 执行任务
        # 4. 生成回复
        return ChatResponse(
            message="回复内容",
            session_id=session_id
        )
```

#### 5.2 创建 `backend/api/websocket.py`

```python
from fastapi import WebSocket, WebSocketDisconnect
from backend.agents.travel_agent import TravelAgent

agent = TravelAgent()

async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            # 处理消息并调用agent
            response = await agent.process_message(
                data["message"],
                data.get("session_id", "default"),
                send_callback=lambda msg: websocket.send_json(msg)
            )
            await websocket.send_json({"type": "response", "data": response.dict()})
    except WebSocketDisconnect:
        pass
```

#### 5.3 创建 `main.py`

```python
from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from backend.api import websocket

app = FastAPI()
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")

@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket_endpoint(websocket)

@app.get("/")
async def index():
    return templates.TemplateResponse("index.html", {"request": {}})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

### 步骤6：创建前端（20分钟）

#### 6.1 `frontend/templates/index.html`

```html
<!DOCTYPE html>
<html>
<head>
    <title>TravelPal</title>
    <link rel="stylesheet" href="/static/css/style.css">
</head>
<body>
    <div class="chat-container">
        <div id="chatMessages"></div>
        <div class="input-area">
            <input type="text" id="messageInput" placeholder="输入你的旅行需求...">
            <button onclick="sendMessage()">发送</button>
        </div>
    </div>
    <script src="/static/js/app.js"></script>
</body>
</html>
```

#### 6.2 `frontend/static/js/app.js`（简化版）

```javascript
let ws = null;

function connectWebSocket() {
    ws = new WebSocket('ws://localhost:8000/ws');
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'response') {
            displayMessage(data.data.message);
        }
    };
}

function sendMessage() {
    const input = document.getElementById('messageInput');
    if (ws && input.value) {
        ws.send(JSON.stringify({
            message: input.value,
            session_id: 'default'
        }));
        input.value = '';
    }
}

function displayMessage(message) {
    const messagesDiv = document.getElementById('chatMessages');
    messagesDiv.innerHTML += `<div class="message">${message}</div>`;
}

// 页面加载时连接
window.onload = connectWebSocket;
```

## 🎯 测试运行

```bash
# 1. 设置环境变量
cp env.example .env
# 编辑 .env 填入API密钥

# 2. 启动服务
python main.py

# 3. 打开浏览器
# 访问 http://localhost:8000
```

## 📝 后续完善

1. **完善工具层**：实现所有API调用
2. **完善Agent**：实现LLM任务分解
3. **完善前端**：美化UI，添加实时显示
4. **添加错误处理**：完善异常处理
5. **添加日志**：记录关键操作

## 💡 关键提示

- **先实现最小可用版本（MVP）**，再逐步完善
- **使用异步编程**（async/await）提高性能
- **添加错误处理**，确保系统稳定
- **实时显示处理过程**，提升用户体验

