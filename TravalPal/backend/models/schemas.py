from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str  # "user" 或 "assistant"
    content: str
    timestamp: datetime = datetime.now()
    message_type: str = "text"  # "text", "thinking", "tool_call", "result"

class ThinkingStep(BaseModel):
    """思考步骤模型"""
    step: str
    reasoning: str
    timestamp: datetime = datetime.now()

class ToolCall(BaseModel):
    """工具调用模型"""
    tool_name: str
    parameters: Dict[str, Any]
    result: Optional[Dict[str, Any]] = None
    timestamp: datetime = datetime.now()

class TravelPlan(BaseModel):
    """旅行计划模型"""
    destination: str
    duration: int  # 天数
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    budget: Optional[str] = None  # 改为字符串类型
    travelers: int = 1
    preferences: List[str] = []
    itinerary: List[Dict[str, Any]] = []

class DayPlan(BaseModel):
    """单日计划模型"""
    day: int
    date: str
    activities: List[Dict[str, Any]]
    accommodation: Optional[Dict[str, Any]] = None
    meals: List[Dict[str, Any]] = []
    transportation: List[Dict[str, Any]] = []

class Activity(BaseModel):
    """活动模型"""
    name: str
    type: str  # "attraction", "restaurant", "transport", "accommodation"
    location: str
    time: str
    duration: str
    cost: Optional[float] = None
    description: str
    rating: Optional[float] = None

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str
    session_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None

class Task(BaseModel):
    """任务模型（用于LLM任务分解）"""
    task_id: str
    task_name: str
    description: str
    tool_name: Optional[str] = None  # 如果使用工具，指定工具名称
    parameters: Dict[str, Any] = {}  # 工具参数
    priority: int = 1  # 优先级，数字越小优先级越高
    dependencies: List[str] = []  # 依赖的任务ID列表
    status: str = "pending"  # pending, executing, completed, failed
    result: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    """聊天响应模型"""
    message: str
    thinking_steps: List[ThinkingStep] = []
    tool_calls: List[ToolCall] = []
    travel_plan: Optional[TravelPlan] = None
    session_id: str
    timestamp: datetime = datetime.now()
