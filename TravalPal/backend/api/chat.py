from fastapi import APIRouter, HTTPException
from backend.models.schemas import ChatRequest, ChatResponse
from backend.agents.travel_agent import TravelAgent
import uuid
from datetime import datetime

router = APIRouter()

# 初始化AI Agent
travel_agent = TravelAgent()

@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    """
    与TravelPal AI助手对话
    """
    try:
        # 生成会话ID（如果没有提供）
        session_id = request.session_id or str(uuid.uuid4())
        
        # 调用AI Agent处理用户消息
        response = await travel_agent.process_message(
            message=request.message,
            session_id=session_id,
            context=request.context or {}
        )
        
        return response
        
    except Exception as e:
        import traceback
        error_detail = f"处理消息时出错: {str(e)}\n{traceback.format_exc()}"
        raise HTTPException(status_code=500, detail=error_detail)

@router.get("/sessions/{session_id}/history")
async def get_chat_history(session_id: str):
    """
    获取聊天历史记录
    """
    try:
        history = await travel_agent.get_chat_history(session_id)
        return {"session_id": session_id, "history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取聊天历史失败: {str(e)}")

@router.delete("/sessions/{session_id}")
async def clear_session(session_id: str):
    """
    清除会话历史
    """
    try:
        await travel_agent.clear_session(session_id)
        return {"message": "会话已清除", "session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清除会话失败: {str(e)}")
