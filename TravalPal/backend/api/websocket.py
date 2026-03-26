from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.agents.travel_agent import TravelAgent
import json
import uuid
from datetime import datetime

router = APIRouter()

# 存储活跃的WebSocket连接
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        self.active_connections[session_id] = websocket

    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]

    async def send_message(self, session_id: str, message: dict):
        if session_id in self.active_connections:
            websocket = self.active_connections[session_id]
            await websocket.send_text(json.dumps(message, ensure_ascii=False))

manager = ConnectionManager()
travel_agent = TravelAgent()

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket连接端点，用于实时对话
    """
    await manager.connect(websocket, session_id)
    
    try:
        while True:
            # 接收用户消息
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # 发送思考过程
            thinking_message = {
                "type": "thinking",
                "content": "正在分析您的旅行需求...",
                "timestamp": datetime.now().isoformat()
            }
            await manager.send_message(session_id, thinking_message)
            
            # 定义实时发送回调函数
            async def send_realtime_message(msg_type: str, data: dict):
                """实时发送消息的回调函数"""
                message = {
                    "type": msg_type,
                    **data,
                    "timestamp": datetime.now().isoformat()
                }
                await manager.send_message(session_id, message)
            
            # 处理消息（会实时发送思考步骤和工具调用）
            response = await travel_agent.process_message(
                message=message_data["message"],
                session_id=session_id,
                context=message_data.get("context", {}),
                send_callback=send_realtime_message
            )
            
            # 发送开始回复的信号，让前端创建消息容器
            start_message = {
                "type": "response_start",
                "timestamp": datetime.now().isoformat()
            }
            await manager.send_message(session_id, start_message)
            
            # 流式发送最终回复（逐句发送，实现打字机效果）
            response_text = response.message
            travel_plan_data = response.travel_plan.model_dump() if response.travel_plan and hasattr(response.travel_plan, 'model_dump') else None
            
            # 按行分割，逐行发送（更细粒度的流式输出）
            lines = response_text.split('\n')
            accumulated_content = ""
            
            import asyncio
            for i, line in enumerate(lines):
                accumulated_content += line + '\n'
                
                # 每几行发送一次，或者遇到空行时发送
                if i % 3 == 0 or line.strip() == '' or i == len(lines) - 1:
                    # 发送流式内容
                    stream_message = {
                        "type": "response_stream",
                        "content": accumulated_content,
                        "is_complete": False,
                        "timestamp": datetime.now().isoformat()
                    }
                    await manager.send_message(session_id, stream_message)
                    
                    # 添加小延迟，实现流式效果
                    await asyncio.sleep(0.05)
            
            # 发送完成消息
            final_message = {
                "type": "response",
                "content": response_text,
                "travel_plan": travel_plan_data,
                "timestamp": response.timestamp.isoformat()
            }
            await manager.send_message(session_id, final_message)
            
    except WebSocketDisconnect:
        manager.disconnect(session_id)
    except Exception as e:
        error_message = {
            "type": "error",
            "content": f"处理消息时出错: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }
        await manager.send_message(session_id, error_message)
        manager.disconnect(session_id)
