from langchain_openai import ChatOpenAI

from langchain_core.messages import HumanMessage, SystemMessage
from typing import Dict, List, Any, Optional
import json
import os
import re
from datetime import datetime
import uuid

from backend.models.schemas import (
    ChatResponse, ThinkingStep, ToolCall, TravelPlan, 
    DayPlan, Activity, ChatMessage, Task
)
from backend.tools.travel_tools import TravelTools

class TravelAgent:
    """TravelPal AI旅行规划助手"""
    
    def __init__(self):
        # 初始化OpenAI模型
        api_key = os.getenv("OPENAI_API_KEY")
        api_base = os.getenv("OPENAI_API_BASE")
        
        if api_key and api_key != "your_openai_api_key_here":
            # 构建ChatOpenAI参数
            llm_params = {
                "model": "gpt-4",
                "temperature": 0.7,
                "api_key": api_key
            }
            
            # 如果设置了自定义API Base，则添加
            if api_base:
                llm_params["base_url"] = api_base
                print(f"✅ 使用自定义API端点: {api_base}")
            
            self.llm = ChatOpenAI(**llm_params)
            self.use_real_llm = True
            print("✅ OpenAI API Key 已设置，使用真实LLM模式")
        else:
            self.llm = None
            self.use_real_llm = False
            print("⚠️  OpenAI API Key 未设置，使用模拟模式")
        
        # 初始化工具
        self.tools = TravelTools()
        
        # 会话存储
        self.sessions: Dict[str, Dict[str, Any]] = {}
    
    async def _send_thinking_step_realtime(self, state: Dict[str, Any], thinking_step: ThinkingStep):
        """添加思考步骤并实时发送"""
        state["thinking_steps"].append(thinking_step)
        
        # 实时发送思考步骤
        send_callback = state.get("send_callback")
        if send_callback:
            await send_callback("thinking_step", {
                "step": thinking_step.step,
                "reasoning": thinking_step.reasoning,
                "timestamp": thinking_step.timestamp.isoformat()
            })
    
    async def _send_tool_call_realtime(self, state: Dict[str, Any], tool_call: ToolCall):
        """添加工具调用并实时发送"""
        state["tool_calls"].append(tool_call)
        
        # 实时发送工具调用
        send_callback = state.get("send_callback")
        if send_callback:
            await send_callback("tool_call", {
                "tool_name": tool_call.tool_name,
                "parameters": tool_call.parameters,
                "result": tool_call.result,
                "timestamp": tool_call.timestamp.isoformat()
            })
    
    async def process_message(self, message: str, session_id: str, context: Dict[str, Any], 
                             send_callback: Optional[callable] = None) -> ChatResponse:
        """处理用户消息
        
        Args:
            message: 用户消息
            session_id: 会话ID
            context: 上下文信息
            send_callback: 实时发送消息的回调函数，用于WebSocket实时推送
        """
        # 获取或创建会话状态
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "messages": [],
                "thinking_steps": [],
                "tool_calls": [],
                "travel_plan": None,
                "context": {},
                "session_id": session_id,
                "tasks": [],  # 任务列表
                "completed_tasks": []  # 已完成的任务ID
            }
        
        state = self.sessions[session_id]
        state["session_id"] = session_id
        state["context"] = context
        state["send_callback"] = send_callback  # 保存回调函数
        
        # 添加用户消息
        user_message = ChatMessage(
            role="user",
            content=message,
            timestamp=datetime.now()
        )
        state["messages"].append(user_message)
        
        # 执行处理流程（会实时发送思考步骤和工具调用）
        await self._analyze_request(state, message)
        await self._plan_travel(state)
        
        # 使用LLM进行任务分解并动态执行
        await self._execute_tasks_with_llm_decomposition(state)
        
        await self._generate_response(state)
        
        # 生成响应
        response = ChatResponse(
            message=state["messages"][-1].content if state["messages"] else "抱歉，我无法处理您的请求。",
            thinking_steps=state["thinking_steps"],
            tool_calls=state["tool_calls"],
            travel_plan=state["travel_plan"],
            session_id=session_id,
            timestamp=datetime.now()
        )
        
        return response
    
    async def _analyze_request(self, state: Dict[str, Any], user_message: str):
        """分析用户请求"""
        thinking_step = ThinkingStep(
            step="分析用户需求",
            reasoning=f"用户说：{user_message}。我需要理解用户的旅行需求，包括目的地、时间、预算、人数等信息。"
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        # 使用LLM分析请求（如果有的话）
        if self.use_real_llm:
            analysis_prompt = f"""
            请分析以下用户的旅行请求，提取关键信息：
            用户请求：{user_message}
            
            请仔细识别用户提到的城市名称，这是最重要的信息！
            
            请提取以下信息（如果用户没有明确说明，请合理推断）：
            1. 目的地（城市名称）- 这是最重要的，请仔细识别用户提到的具体城市
            2. 旅行天数
            3. 出发时间
            4. 预算范围
            5. 旅行人数
            6. 特殊偏好或需求
            
            请以JSON格式返回分析结果，格式如下：
            {{
                "目的地": "具体城市名",
                "旅行天数": 数字,
                "出发时间": "时间描述",
                "预算范围": "预算描述",
                "旅行人数": 数字,
                "特殊偏好": ["偏好1", "偏好2"]
            }}
            
            注意：请确保"目的地"字段准确反映用户提到的城市名称！
            """
            
            messages = [
                SystemMessage(content="你是一个专业的旅行需求分析师。"),
                HumanMessage(content=analysis_prompt)
            ]
            
            try:
                response = await self.llm.ainvoke(messages)
                
                # 处理不同的响应格式
                if hasattr(response, 'content'):
                    content = response.content
                else:
                    content = str(response)
                
                try:
                    # 尝试直接解析JSON
                    analysis = json.loads(content)
                    state["context"].update(analysis)
                    
                    thinking_step = ThinkingStep(
                        step="需求分析完成",
                        reasoning=f"已提取关键信息：{analysis}"
                    )
                    await self._send_thinking_step_realtime(state, thinking_step)
                    
                except json.JSONDecodeError:
                    # 如果不是纯JSON格式，尝试提取JSON部分
                    import re
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        try:
                            json_str = json_match.group(0)
                            analysis = json.loads(json_str)
                            state["context"].update(analysis)
                            
                            thinking_step = ThinkingStep(
                                step="需求分析完成",
                                reasoning=f"已提取关键信息：{analysis}"
                            )
                            await self._send_thinking_step_realtime(state, thinking_step)
                        except json.JSONDecodeError:
                            # 如果还是解析失败，使用基础分析
                            thinking_step = ThinkingStep(
                                step="需求分析完成",
                                reasoning=f"LLM响应：{content[:100]}...，使用基础分析"
                            )
                            await self._send_thinking_step_realtime(state, thinking_step)
                            # 使用基础分析作为备用
                            analysis = self._simulate_analysis(user_message)
                            state["context"].update(analysis)
                    else:
                        # 如果没有找到JSON，使用基础分析
                        thinking_step = ThinkingStep(
                            step="需求分析完成",
                            reasoning=f"LLM响应：{content[:100]}...，使用基础分析"
                        )
                        await self._send_thinking_step_realtime(state, thinking_step)
                        # 使用基础分析作为备用
                        analysis = self._simulate_analysis(user_message)
                        state["context"].update(analysis)
                    
            except Exception as e:
                print(f"LLM调用出错: {e}")
                thinking_step = ThinkingStep(
                    step="需求分析",
                    reasoning="LLM调用失败，使用基础分析"
                )
                await self._send_thinking_step_realtime(state, thinking_step)
        else:
            # 模拟分析
            analysis = self._simulate_analysis(user_message)
            state["context"].update(analysis)
            
            thinking_step = ThinkingStep(
                step="需求分析完成（模拟模式）",
                reasoning=f"已提取关键信息：{analysis}"
            )
            await self._send_thinking_step_realtime(state, thinking_step)
    
    async def _plan_travel(self, state: Dict[str, Any]):
        """制定旅行计划"""
        thinking_step = ThinkingStep(
            step="制定旅行计划",
            reasoning="基于用户需求，开始制定详细的旅行计划，包括景点、住宿、餐饮、交通等安排。"
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        # 清理和验证数据
        context = state["context"]
        
        # 处理目的地
        destination = context.get("目的地", "未知")
        if not destination or destination == "未提及":
            destination = "未知"
        
        # 处理旅行天数 - 确保是整数
        duration = context.get("旅行天数", 3)
        if isinstance(duration, str):
            # 尝试从字符串中提取数字
            numbers = re.findall(r'\d+', duration)
            duration = int(numbers[0]) if numbers else 3
        elif not isinstance(duration, int):
            duration = 3
        
        # 处理旅行人数 - 确保是整数
        travelers = context.get("旅行人数", 1)
        if isinstance(travelers, str):
            # 如果包含"未提及"等文本，使用默认值
            if "未提及" in travelers or "未" in travelers or travelers.strip() == "":
                travelers = 1
            else:
                # 尝试从字符串中提取数字
                numbers = re.findall(r'\d+', travelers)
                travelers = int(numbers[0]) if numbers else 1
        elif not isinstance(travelers, int):
            travelers = 1
        
        # 确保travelers至少为1
        travelers = max(1, int(travelers))
        
        # 处理预算
        budget = context.get("预算范围")
        if budget and isinstance(budget, str) and ("未提及" in budget or budget.strip() == ""):
            budget = None
        
        # 处理偏好
        preferences = context.get("特殊偏好", [])
        if not isinstance(preferences, list):
            preferences = []
        
        # 创建基础旅行计划
        travel_plan = TravelPlan(
            destination=destination,
            duration=duration,
            budget=budget,
            travelers=travelers,
            preferences=preferences
        )
        
        state["travel_plan"] = travel_plan
        
        thinking_step = ThinkingStep(
            step="计划框架建立",
            reasoning=f"已建立旅行计划框架：{travel_plan.destination} {travel_plan.duration}天行程"
        )
        await self._send_thinking_step_realtime(state, thinking_step)
    
    async def _call_tools(self, state: Dict[str, Any]):
        """调用相关工具获取信息"""
        thinking_step = ThinkingStep(
            step="调用工具获取信息",
            reasoning="开始调用各种工具API获取景点、酒店、交通、天气等详细信息。"
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        plan = state["travel_plan"]
        destination = plan.destination
        days = plan.duration
        
        # 调用景点搜索工具（传递天数）
        thinking_step = ThinkingStep(
            step="搜索推荐景点",
            reasoning=f"正在使用OpenAI搜索{destination}的推荐景点，根据{days}天行程合理推荐..."
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        attractions_result = await self.tools.search_attractions(destination, days)
        tool_call = ToolCall(
            tool_name="search_attractions",
            parameters={"destination": destination, "days": days},
            result=attractions_result
        )
        await self._send_tool_call_realtime(state, tool_call)
        
        # 调用酒店搜索工具
        hotels_result = await self.tools.search_hotels(destination)
        tool_call = ToolCall(
            tool_name="search_hotels",
            parameters={"destination": destination},
            result=hotels_result
        )
        await self._send_tool_call_realtime(state, tool_call)
        
        # 调用天气查询工具
        weather_result = await self.tools.get_weather(destination)
        tool_call = ToolCall(
            tool_name="get_weather",
            parameters={"destination": destination},
            result=weather_result
        )
        await self._send_tool_call_realtime(state, tool_call)
        
        # 生成详细日程安排
        thinking_step = ThinkingStep(
            step="规划详细日程",
            reasoning="正在根据景点信息和游玩时间，合理安排每日行程，并计算景点间的交通方式..."
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        await self._plan_detailed_itinerary(state)
        
        thinking_step = ThinkingStep(
            step="工具调用完成",
            reasoning="已获取景点、酒店、天气等信息，并完成详细行程规划。"
        )
        await self._send_thinking_step_realtime(state, thinking_step)
    
    async def _execute_tasks_with_llm_decomposition(self, state: Dict[str, Any]):
        """使用LLM进行任务分解并动态执行任务"""
        thinking_step = ThinkingStep(
            step="任务分解",
            reasoning="正在使用AI分析当前状态，动态分解任务并决定执行顺序..."
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        plan = state.get("travel_plan")
        if not plan:
            return
        
        # 初始任务分解
        initial_tasks = await self._decompose_tasks_with_llm(state)
        state["tasks"] = initial_tasks
        
        # 动态执行任务
        max_iterations = 20  # 防止无限循环
        iteration = 0
        
        while state["tasks"] and iteration < max_iterations:
            iteration += 1
            
            # 获取可执行的任务（依赖已满足）
            executable_tasks = self._get_executable_tasks(state["tasks"], state["completed_tasks"])
            
            if not executable_tasks:
                # 如果没有可执行的任务，使用LLM重新规划
                thinking_step = ThinkingStep(
                    step="重新规划任务",
                    reasoning="当前没有可执行的任务，正在重新分析并规划..."
                )
                await self._send_thinking_step_realtime(state, thinking_step)
                
                new_tasks = await self._decompose_tasks_with_llm(state)
                if new_tasks:
                    state["tasks"] = new_tasks
                    executable_tasks = self._get_executable_tasks(state["tasks"], state["completed_tasks"])
                else:
                    break
            
            # 执行所有可执行的任务（可以并行，但这里顺序执行）
            for task in executable_tasks:
                await self._execute_task(task, state)
            
            # 检查是否所有任务都完成
            if all(task.status == "completed" or task.status == "failed" 
                   for task in state["tasks"]):
                break
            
            # 如果还有未完成的任务，让LLM决定下一步
            if any(task.status == "pending" for task in state["tasks"]):
                additional_tasks = await self._decompose_tasks_with_llm(state)
                if additional_tasks:
                    # 合并新任务（避免重复）
                    existing_task_ids = {task.task_id for task in state["tasks"]}
                    for new_task in additional_tasks:
                        if new_task.task_id not in existing_task_ids:
                            state["tasks"].append(new_task)
    
    async def _decompose_tasks_with_llm(self, state: Dict[str, Any]) -> List[Task]:
        """使用LLM动态分解任务"""
        if not self.use_real_llm:
            # 如果没有LLM，使用默认任务列表
            return self._get_default_tasks(state)
        
        plan = state.get("travel_plan")
        if not plan:
            return []
        
        # 获取当前状态信息
        completed_tasks = state.get("completed_tasks", [])
        existing_tasks = state.get("tasks", [])
        tool_calls = state.get("tool_calls", [])
        
        # 检查已完成的工具调用
        completed_tools = []
        for tool_call in tool_calls:
            completed_tools.append(tool_call.tool_name)
        
        # 构建提示词
        prompt = f"""
你是一个智能任务规划助手。当前需要为旅行规划任务分解子任务。

当前状态：
- 目的地：{plan.destination}
- 旅行天数：{plan.duration}天
- 旅行人数：{plan.travelers}人
- 预算：{plan.budget if plan.budget else '未指定'}
- 偏好：{', '.join(plan.preferences) if plan.preferences else '无特殊偏好'}

已完成的工具调用：{', '.join(completed_tools) if completed_tools else '无'}

可用工具列表：
1. search_attractions - 搜索推荐景点（参数：destination, days）
2. get_weather - 获取天气信息（参数：destination, start_date, end_date）
3. plan_itinerary - 规划详细行程（参数：attractions, days, destination）
4. search_nearby_restaurants - 搜索附近餐厅（参数：location_lng, location_lat, city, radius）
5. search_nearby_hotels - 搜索附近酒店（参数：location_lng, location_lat, city, travelers, radius）
6. get_route_info - 获取路线信息（参数：origin, destination, origin_lng, origin_lat, dest_lng, dest_lat, city）

请分析当前状态，决定下一步需要执行哪些任务。考虑任务之间的依赖关系。

请以JSON格式返回任务列表：
{{
    "tasks": [
        {{
            "task_id": "task_1",
            "task_name": "任务名称",
            "description": "任务描述",
            "tool_name": "工具名称（如果需要调用工具）",
            "parameters": {{"参数名": "参数值"}},
            "priority": 1,
            "dependencies": ["依赖的任务ID"]
        }}
    ]
}}

规则：
1. 如果search_attractions未完成，必须首先执行它
2. **如果已有景点信息，必须执行plan_itinerary任务规划详细行程**（包括时间安排、评分、描述等详细信息，无论天数多少都必须执行）
3. 规划行程后，必须为每个景点搜索附近美食（无论天数）
4. **如果旅行天数大于1天，才需要搜索酒店**；如果只玩1天，不需要搜索酒店
5. **必须执行get_weather任务获取天气信息**，天气查询可以与其他任务并行，优先级为2
6. plan_itinerary任务会自动为每个景点搜索美食、计算交通距离，并生成包含时间、评分、描述的详细行程
7. 任务ID必须唯一
8. priority越小优先级越高（1最高）
9. dependencies是依赖的任务ID列表，如果为空表示无依赖

只返回JSON，不要有其他文字。
"""
        
        try:
            messages = [
                SystemMessage(content="你是一个专业的任务规划专家，擅长将复杂任务分解为可执行的子任务。"),
                HumanMessage(content=prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            content = response.content if hasattr(response, 'content') else str(response)
            
            # 解析JSON
            content = content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            data = json.loads(content)
            tasks_data = data.get("tasks", [])
            
            # 转换为Task对象
            tasks = []
            for task_data in tasks_data:
                task = Task(
                    task_id=task_data.get("task_id", f"task_{len(tasks) + 1}"),
                    task_name=task_data.get("task_name", ""),
                    description=task_data.get("description", ""),
                    tool_name=task_data.get("tool_name"),
                    parameters=task_data.get("parameters", {}),
                    priority=task_data.get("priority", 1),
                    dependencies=task_data.get("dependencies", []),
                    status="pending"
                )
                tasks.append(task)
            
            # 按优先级排序
            tasks.sort(key=lambda x: x.priority)
            
            return tasks
            
        except Exception as e:
            print(f"LLM任务分解失败: {e}")
            # 失败时使用默认任务列表
            return self._get_default_tasks(state)
    
    def _get_default_tasks(self, state: Dict[str, Any]) -> List[Task]:
        """获取默认任务列表（当LLM不可用时）"""
        plan = state.get("travel_plan")
        if not plan:
            return []
        
        tasks = []
        task_id = 1
        
        # 检查是否已搜索景点
        has_attractions = any(
            tool_call.tool_name == "search_attractions" 
            for tool_call in state.get("tool_calls", [])
        )
        
        if not has_attractions:
            tasks.append(Task(
                task_id=f"task_{task_id}",
                task_name="搜索推荐景点",
                description=f"搜索{plan.destination}的推荐景点",
                tool_name="search_attractions",
                parameters={"destination": plan.destination, "days": plan.duration},
                priority=1,
                dependencies=[],
                status="pending"
            ))
            task_id += 1
        
        # 检查是否已获取天气
        has_weather = any(
            tool_call.tool_name == "get_weather" 
            for tool_call in state.get("tool_calls", [])
        )
        
        if not has_weather:
            tasks.append(Task(
                task_id=f"task_{task_id}",
                task_name="获取天气信息",
                description=f"获取{plan.destination}的天气预报",
                tool_name="get_weather",
                parameters={
                    "destination": plan.destination,
                    "start_date": plan.start_date,
                    "end_date": plan.end_date
                },
                priority=2,
                dependencies=[],
                status="pending"
            ))
            task_id += 1
        
        # 规划详细行程（依赖景点搜索）
        has_itinerary = state.get("detailed_itinerary")
        if not has_itinerary and has_attractions:
            tasks.append(Task(
                task_id=f"task_{task_id}",
                task_name="规划详细行程",
                description="根据景点信息规划每日详细行程",
                tool_name="plan_itinerary",
                parameters={"destination": plan.destination, "days": plan.duration},
                priority=3,
                dependencies=[f"task_1"] if not has_attractions else [],
                status="pending"
            ))
        
        return tasks
    
    def _get_executable_tasks(self, tasks: List[Task], completed_tasks: List[str]) -> List[Task]:
        """获取可执行的任务（依赖已满足且状态为pending）"""
        executable = []
        completed_set = set(completed_tasks)
        
        for task in tasks:
            if task.status == "pending":
                # 检查依赖是否都满足
                deps_met = all(dep in completed_set for dep in task.dependencies)
                if deps_met:
                    executable.append(task)
        
        # 按优先级排序
        executable.sort(key=lambda x: x.priority)
        return executable
    
    async def _execute_task(self, task: Task, state: Dict[str, Any]):
        """执行单个任务"""
        thinking_step = ThinkingStep(
            step=f"执行任务：{task.task_name}",
            reasoning=task.description
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        task.status = "executing"
        
        try:
            # 根据工具名称调用相应的工具
            if task.tool_name == "search_attractions":
                result = await self.tools.search_attractions(
                    task.parameters.get("destination"),
                    task.parameters.get("days", 3)
                )
                tool_call = ToolCall(
                    tool_name="search_attractions",
                    parameters=task.parameters,
                    result=result
                )
                await self._send_tool_call_realtime(state, tool_call)
                
            elif task.tool_name == "get_weather":
                result = await self.tools.get_weather(
                    task.parameters.get("destination"),
                    task.parameters.get("start_date"),
                    task.parameters.get("end_date")
                )
                tool_call = ToolCall(
                    tool_name="get_weather",
                    parameters=task.parameters,
                    result=result
                )
                await self._send_tool_call_realtime(state, tool_call)
                
            elif task.tool_name == "plan_itinerary":
                # 规划详细行程
                await self._plan_detailed_itinerary(state)
                result = {"status": "completed", "itinerary": state.get("detailed_itinerary")}
                
            elif task.tool_name == "search_nearby_restaurants":
                result = await self.tools.search_nearby_restaurants(
                    task.parameters.get("location_lng"),
                    task.parameters.get("location_lat"),
                    task.parameters.get("city"),
                    task.parameters.get("radius", 2000),
                    task.parameters.get("keywords", "特色美食")
                )
                tool_call = ToolCall(
                    tool_name="search_nearby_restaurants",
                    parameters=task.parameters,
                    result=result
                )
                await self._send_tool_call_realtime(state, tool_call)
                
            elif task.tool_name == "search_nearby_hotels":
                result = await self.tools.search_nearby_hotels(
                    task.parameters.get("location_lng"),
                    task.parameters.get("location_lat"),
                    task.parameters.get("city"),
                    task.parameters.get("travelers", 1),
                    task.parameters.get("radius", 3000),
                    task.parameters.get("check_in_date")
                )
                tool_call = ToolCall(
                    tool_name="search_nearby_hotels",
                    parameters=task.parameters,
                    result=result
                )
                await self._send_tool_call_realtime(state, tool_call)
                
            elif task.tool_name == "get_route_info":
                result = await self.tools.get_route_info(
                    task.parameters.get("origin"),
                    task.parameters.get("destination"),
                    task.parameters.get("origin_lng"),
                    task.parameters.get("origin_lat"),
                    task.parameters.get("dest_lng"),
                    task.parameters.get("dest_lat"),
                    task.parameters.get("city")
                )
                tool_call = ToolCall(
                    tool_name="get_route_info",
                    parameters=task.parameters,
                    result=result
                )
                await self._send_tool_call_realtime(state, tool_call)
            else:
                # 未知工具，标记为失败
                result = {"status": "failed", "error": f"未知工具：{task.tool_name}"}
            
            task.result = result
            task.status = "completed"
            state["completed_tasks"].append(task.task_id)
            
            thinking_step = ThinkingStep(
                step=f"任务完成：{task.task_name}",
                reasoning=f"任务执行成功"
            )
            await self._send_thinking_step_realtime(state, thinking_step)
            
        except Exception as e:
            task.status = "failed"
            task.result = {"status": "failed", "error": str(e)}
            
            thinking_step = ThinkingStep(
                step=f"任务失败：{task.task_name}",
                reasoning=f"任务执行失败：{str(e)}"
            )
            await self._send_thinking_step_realtime(state, thinking_step)
            
            print(f"执行任务失败 {task.task_name}: {e}")
    
    async def _generate_response(self, state: Dict[str, Any]):
        """生成最终回复"""
        thinking_step = ThinkingStep(
            step="生成详细回复",
            reasoning="基于获取的信息，生成包含详细行程的完整回复。"
        )
        await self._send_thinking_step_realtime(state, thinking_step)
        
        # 构建回复内容
        response_content = self._build_travel_response(state)
        
        # 添加助手消息
        assistant_message = ChatMessage(
            role="assistant",
            content=response_content,
            timestamp=datetime.now()
        )
        state["messages"].append(assistant_message)
    
    async def _plan_detailed_itinerary(self, state: Dict[str, Any]):
        """规划详细日程安排"""
        plan = state["travel_plan"]
        attractions_result = None
        
        # 获取景点信息
        for tool_call in state["tool_calls"]:
            if tool_call.tool_name == "search_attractions":
                attractions_result = tool_call.result
                break
        
        if not attractions_result or not attractions_result.get("attractions"):
            print("警告：没有找到景点信息，无法规划详细行程")
            return
        
        # 确保有景点信息
        if len(attractions_result.get("attractions", [])) == 0:
            print("警告：景点列表为空，无法规划详细行程")
            return
        
        attractions = attractions_result["attractions"]
        days = plan.duration
        
        # 使用LLM规划每日行程
        if self.use_real_llm:
            itinerary = await self._plan_itinerary_with_llm(attractions, days, plan.destination)
        else:
            itinerary = self._plan_itinerary_simple(attractions, days)
        
        # 为每个景点搜索附近美食并添加交通信息
        for day_plan in itinerary:
            activities = day_plan.get("activities", [])
            
            # 为每个景点搜索附近美食（无论天数，都需要搜索美食）
            for activity in activities:
                activity_lng = activity.get("longitude")
                activity_lat = activity.get("latitude")
                
                # 如果没有坐标，尝试从景点名称获取坐标
                if not activity_lng or not activity_lat:
                    attraction_name = activity.get("name")
                    if attraction_name:
                        try:
                            location_info = await self.tools._get_attraction_location(
                                plan.destination, attraction_name
                            )
                            activity_lng = location_info.get("longitude")
                            activity_lat = location_info.get("latitude")
                            activity["longitude"] = activity_lng
                            activity["latitude"] = activity_lat
                        except Exception as e:
                            print(f"获取景点{attraction_name}坐标失败: {e}")
                
                # 如果有坐标，搜索附近美食
                if activity_lng and activity_lat:
                    try:
                        thinking_step = ThinkingStep(
                            step=f"搜索附近美食：{activity.get('name', '未知景点')}",
                            reasoning=f"正在搜索{activity.get('name', '未知景点')}附近2公里内的特色美食..."
                        )
                        await self._send_thinking_step_realtime(state, thinking_step)
                        
                        # 搜索附近美食
                        nearby_restaurants = await self.tools.search_nearby_restaurants(
                            activity_lng,
                            activity_lat,
                            plan.destination,
                            radius=2000,  # 2公里范围内
                            keywords="特色美食"
                        )
                        
                        # 记录工具调用
                        tool_call = ToolCall(
                            tool_name="search_nearby_restaurants",
                            parameters={
                                "location_lng": activity_lng,
                                "location_lat": activity_lat,
                                "city": plan.destination,
                                "radius": 2000,
                                "keywords": "特色美食"
                            },
                            result=nearby_restaurants
                        )
                        await self._send_tool_call_realtime(state, tool_call)
                        
                        # 将美食信息保存到活动信息中
                        if nearby_restaurants and nearby_restaurants.get("restaurants"):
                            activity["nearby_restaurants"] = nearby_restaurants["restaurants"]
                    except Exception as e:
                        print(f"搜索景点附近美食失败: {e}")
            
            # 为每天最后一个景点搜索附近酒店（只在旅行天数大于1天时搜索）
            if activities and plan.duration > 1:
                last_activity = activities[-1]
                last_lng = last_activity.get("longitude")
                last_lat = last_activity.get("latitude")
                
                if last_lng and last_lat:
                    try:
                        thinking_step = ThinkingStep(
                            step=f"搜索附近酒店：{last_activity.get('name', '未知景点')}",
                            reasoning=f"正在搜索{last_activity.get('name', '未知景点')}附近3公里内的酒店，根据{plan.travelers}人推荐合适房型..."
                        )
                        await self._send_thinking_step_realtime(state, thinking_step)
                        
                        # 搜索附近酒店
                        nearby_hotels = await self.tools.search_nearby_hotels(
                            last_lng,
                            last_lat,
                            plan.destination,
                            travelers=plan.travelers,
                            radius=3000,  # 3公里范围内
                            check_in_date=plan.start_date if hasattr(plan, 'start_date') else None
                        )
                        
                        # 记录工具调用
                        tool_call = ToolCall(
                            tool_name="search_nearby_hotels",
                            parameters={
                                "location_lng": last_lng,
                                "location_lat": last_lat,
                                "city": plan.destination,
                                "travelers": plan.travelers,
                                "radius": 3000,
                                "check_in_date": plan.start_date if hasattr(plan, 'start_date') else None
                            },
                            result=nearby_hotels
                        )
                        await self._send_tool_call_realtime(state, tool_call)
                        
                        # 为每个酒店计算从最后一个景点到酒店的交通方式
                        if nearby_hotels and nearby_hotels.get("hotels"):
                            for hotel in nearby_hotels["hotels"]:
                                hotel_lng = hotel.get("location", {}).get("longitude")
                                hotel_lat = hotel.get("location", {}).get("latitude")
                                
                                if hotel_lng and hotel_lat:
                                    try:
                                        thinking_step = ThinkingStep(
                                            step=f"计算交通方式：{last_activity.get('name', '未知')} → {hotel.get('name', '未知酒店')}",
                                            reasoning=f"正在比较驾车、公共交通和步行三种交通方式，选择最快的方案..."
                                        )
                                        await self._send_thinking_step_realtime(state, thinking_step)
                                        
                                        # 记录地理编码调用
                                        geocode_calls = []
                                        
                                        # 调用路线规划
                                        route_info = await self.tools.get_route_info(
                                            last_activity["name"],
                                            hotel["name"],
                                            last_lng,
                                            last_lat,
                                            hotel_lng,
                                            hotel_lat,
                                            city=plan.destination,
                                            geocode_calls=geocode_calls
                                        )
                                        
                                        # 记录地理编码工具调用
                                        for geocode_call in geocode_calls:
                                            tool_call = ToolCall(
                                                tool_name="geocode_address",
                                                parameters={"address": geocode_call["address"], "city": plan.destination},
                                                result=geocode_call["result"]
                                            )
                                            await self._send_tool_call_realtime(state, tool_call)
                                        
                                        # 记录路线规划工具调用
                                        tool_call = ToolCall(
                                            tool_name="get_route_info",
                                            parameters={
                                                "origin": last_activity["name"],
                                                "destination": hotel["name"],
                                                "origin_lng": last_lng,
                                                "origin_lat": last_lat,
                                                "dest_lng": hotel_lng,
                                                "dest_lat": hotel_lat,
                                                "city": plan.destination
                                            },
                                            result=route_info
                                        )
                                        await self._send_tool_call_realtime(state, tool_call)
                                        
                                        # 保存推荐的交通方式
                                        if route_info and route_info.get("recommended"):
                                            hotel["transportation_from_attraction"] = route_info["recommended"]
                                        
                                        # 保存比较过程到思考步骤
                                        comparison_steps = route_info.get("comparison_steps", []) if route_info else []
                                        if comparison_steps:
                                            for step in comparison_steps:
                                                thinking_step = ThinkingStep(
                                                    step="交通方式比较",
                                                    reasoning=step
                                                )
                                                await self._send_thinking_step_realtime(state, thinking_step)
                                        
                                        # 搜索酒店附近的美食
                                        try:
                                            thinking_step = ThinkingStep(
                                                step=f"搜索酒店附近美食：{hotel.get('name', '未知酒店')}",
                                                reasoning=f"正在搜索{hotel.get('name', '未知酒店')}附近2公里内的特色美食..."
                                            )
                                            await self._send_thinking_step_realtime(state, thinking_step)
                                            
                                            hotel_restaurants = await self.tools.search_nearby_restaurants(
                                                hotel_lng,
                                                hotel_lat,
                                                plan.destination,
                                                radius=2000,
                                                keywords="特色美食"
                                            )
                                            
                                            # 记录工具调用
                                            tool_call = ToolCall(
                                                tool_name="search_nearby_restaurants",
                                                parameters={
                                                    "location_lng": hotel_lng,
                                                    "location_lat": hotel_lat,
                                                    "city": plan.destination,
                                                    "radius": 2000,
                                                    "keywords": "特色美食"
                                                },
                                                result=hotel_restaurants
                                            )
                                            await self._send_tool_call_realtime(state, tool_call)
                                            
                                            # 保存酒店附近美食
                                            if hotel_restaurants and hotel_restaurants.get("restaurants"):
                                                hotel["nearby_restaurants"] = hotel_restaurants["restaurants"]
                                        except Exception as e:
                                            print(f"搜索酒店附近美食失败: {e}")
                                    
                                    except Exception as e:
                                        print(f"计算景点到酒店交通方式失败: {e}")
                        
                        # 将酒店信息保存到日程中
                        if nearby_hotels and nearby_hotels.get("hotels"):
                            day_plan["hotels"] = nearby_hotels["hotels"]
                    except Exception as e:
                        print(f"搜索景点附近酒店失败: {e}")
            
            # 为每个景点间添加交通信息
            for i in range(len(activities) - 1):
                current = activities[i]
                next_attraction = activities[i + 1]
                
                # 获取交通信息（自动进行地理编码）
                current_lng = current.get("longitude")
                current_lat = current.get("latitude")
                next_lng = next_attraction.get("longitude")
                next_lat = next_attraction.get("latitude")
                
                # 添加思考步骤：计算交通方式
                thinking_step = ThinkingStep(
                    step=f"计算交通方式：{current.get('name', '未知')} → {next_attraction.get('name', '未知')}",
                    reasoning=f"正在比较驾车、公共交通和步行三种交通方式，选择最快的方案..."
                )
                await self._send_thinking_step_realtime(state, thinking_step)
                
                try:
                    # 记录地理编码调用
                    geocode_calls = []
                    
                    # 调用路线规划（会自动进行地理编码）
                    route_info = await self.tools.get_route_info(
                        current["name"],
                        next_attraction["name"],
                        current_lng,
                        current_lat,
                        next_lng,
                        next_lat,
                        city=plan.destination,  # 传递城市参数用于地理编码
                        geocode_calls=geocode_calls  # 传递列表用于记录地理编码调用
                    )
                    
                    # 记录地理编码工具调用
                    for geocode_call in geocode_calls:
                        tool_call = ToolCall(
                            tool_name="geocode_address",
                            parameters={"address": geocode_call["address"], "city": plan.destination},
                            result=geocode_call["result"]
                        )
                        await self._send_tool_call_realtime(state, tool_call)
                    
                    # 记录路线规划工具调用
                    tool_call = ToolCall(
                        tool_name="get_route_info",
                        parameters={
                            "origin": current["name"],
                            "destination": next_attraction["name"],
                            "origin_lng": current_lng,
                            "origin_lat": current_lat,
                            "dest_lng": next_lng,
                            "dest_lat": next_lat,
                            "city": plan.destination
                        },
                        result=route_info
                    )
                    await self._send_tool_call_realtime(state, tool_call)
                    
                    if route_info:
                        # 保存推荐的交通方式
                        if route_info.get("recommended"):
                            current["transportation_to_next"] = route_info["recommended"]
                        
                        # 保存比较过程到思考步骤
                        comparison_steps = route_info.get("comparison_steps", [])
                        if comparison_steps:
                            for step in comparison_steps:
                                thinking_step = ThinkingStep(
                                    step="交通方式比较",
                                    reasoning=step
                                )
                                await self._send_thinking_step_realtime(state, thinking_step)
                except Exception as e:
                    print(f"获取交通信息失败: {e}")
                    thinking_step = ThinkingStep(
                        step="交通方式计算",
                        reasoning=f"获取交通信息时出错: {str(e)}，使用备用方案"
                    )
                    await self._send_thinking_step_realtime(state, thinking_step)
        
        # 保存到state
        state["detailed_itinerary"] = itinerary
        plan.itinerary = itinerary
    
    async def _plan_itinerary_with_llm(self, attractions: List[Dict], days: int, destination: str) -> List[Dict]:
        """使用LLM规划详细行程"""
        try:
            attractions_json = json.dumps(attractions, ensure_ascii=False, indent=2)
            
            prompt = f"""
请为{destination}的{days}天旅行制定详细的每日行程安排。

可用景点列表：
{attractions_json}

要求：
1. 根据{days}天时间，合理分配景点到每一天
2. 每天安排2-4个景点，考虑游玩时长和地理位置
3. 每个景点需要包含：
   - 景点名称
   - 建议到达时间（如：09:00）
   - 游玩时长（从景点信息中获取）
   - 离开时间
4. 考虑景点的开放时间，合理安排顺序
5. 相近的景点安排在同一天，减少交通时间

请以JSON格式返回，格式如下：
{{
    "itinerary": [
        {{
            "day": 1,
            "date": "第一天",
            "activities": [
                {{
                    "name": "景点名称",
                    "arrival_time": "09:00",
                    "duration": "2-3小时",
                    "departure_time": "12:00",
                    "description": "景点描述",
                    "cost": 门票价格,
                    "rating": 评分,
                    "longitude": 经度（如果有）,
                    "latitude": 纬度（如果有）
                }}
            ]
        }}
    ]
}}

请确保返回的是有效的JSON格式，只返回JSON，不要有其他文字。
"""
            
            messages = [
                SystemMessage(content="你是一个专业的旅行规划专家，擅长制定合理的旅行日程安排。"),
                HumanMessage(content=prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            content = response.content if hasattr(response, 'content') else str(response)
            
            # 解析JSON
            try:
                content = content.strip()
                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()
                
                data = json.loads(content)
                itinerary = data.get("itinerary", [])
                
                # 确保景点信息完整
                for day_plan in itinerary:
                    for activity in day_plan.get("activities", []):
                        # 从原始景点列表中补充信息
                        for att in attractions:
                            if att.get("name") == activity.get("name"):
                                activity.update({
                                    "description": att.get("description", ""),
                                    "cost": att.get("cost", 0),
                                    "rating": att.get("rating", 0),
                                    "type": att.get("type", ""),
                                    "open_time": att.get("open_time", ""),
                                    "longitude": att.get("longitude"),
                                    "latitude": att.get("latitude"),
                                    "location": att.get("location", "")
                                })
                                break
                
                return itinerary
            except json.JSONDecodeError as e:
                print(f"解析行程规划JSON失败: {e}")
                return self._plan_itinerary_simple(attractions, days)
        except Exception as e:
            print(f"使用LLM规划行程失败: {e}")
            return self._plan_itinerary_simple(attractions, days)
    
    def _plan_itinerary_simple(self, attractions: List[Dict], days: int) -> List[Dict]:
        """简单规划行程（备用方案）"""
        itinerary = []
        attractions_per_day = max(1, len(attractions) // days) if days > 0 else len(attractions)
        
        for day in range(1, days + 1):
            start_idx = (day - 1) * attractions_per_day
            end_idx = start_idx + attractions_per_day if day < days else len(attractions)
            day_attractions = attractions[start_idx:end_idx]
            
            activities = []
            current_time = 9  # 从9点开始
            
            for i, att in enumerate(day_attractions):
                # 解析游玩时长
                duration_str = att.get("duration", "2-3小时")
                duration_hours = 2.5  # 默认2.5小时
                if "小时" in duration_str:
                    match = re.search(r'(\d+)-?(\d+)?', duration_str)
                    if match:
                        if match.group(2):
                            duration_hours = (float(match.group(1)) + float(match.group(2))) / 2
                        else:
                            duration_hours = float(match.group(1))
                
                arrival_time = f"{int(current_time):02d}:00"
                departure_time = f"{int(current_time + duration_hours):02d}:00"
                
                activities.append({
                    "name": att.get("name", ""),
                    "arrival_time": arrival_time,
                    "duration": duration_str,
                    "departure_time": departure_time,
                    "description": att.get("description", ""),
                    "cost": att.get("cost", 0),
                    "rating": att.get("rating", 0),
                    "type": att.get("type", ""),
                    "open_time": att.get("open_time", ""),
                    "longitude": att.get("longitude"),
                    "latitude": att.get("latitude"),
                    "location": att.get("location", "")
                })
                
                # 下一个景点时间（加上交通时间，假设30分钟）
                current_time += duration_hours + 0.5
                if current_time >= 18:  # 如果超过18点，停止安排
                    break
            
            itinerary.append({
                "day": day,
                "date": f"第{day}天",
                "activities": activities
            })
        
        return itinerary
    
    def _build_travel_response(self, state: Dict[str, Any]) -> str:
        """构建旅行回复内容"""
        plan = state["travel_plan"]
        if not plan:
            return "抱歉，我无法为您制定旅行计划。"
        
        response = f"""
🌴 {plan.destination} {plan.duration}日旅行攻略 🌊

📅 行程概览：
- 目的地：{plan.destination}
- 旅行天数：{plan.duration}天
- 旅行人数：{plan.travelers}人
- 预算：{plan.budget if plan.budget else '待定'}

"""
        
        # 添加详细日程安排
        itinerary = state.get("detailed_itinerary", [])
        if itinerary:
            response += "\n📋 详细行程安排：\n\n"
            for day_plan in itinerary:
                response += f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                response += f"📅 {day_plan.get('date', f'第{day_plan.get("day", 1)}天')}\n"
                response += f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                
                activities = day_plan.get("activities", [])
                for i, activity in enumerate(activities):
                    response += f"📍 {i+1}. {activity.get('name', '未知景点')}\n"
                    response += f"   ⏰ 到达时间：{activity.get('arrival_time', 'N/A')}\n"
                    response += f"   ⏱️  游玩时长：{activity.get('duration', 'N/A')}\n"
                    response += f"   ⏰ 离开时间：{activity.get('departure_time', 'N/A')}\n"
                    
                    if activity.get('cost', 0) > 0:
                        response += f"   💰 门票：{activity.get('cost')}元\n"
                    else:
                        response += f"   💰 门票：免费\n"
                    
                    if activity.get('rating'):
                        response += f"   ⭐ 评分：{activity.get('rating')}/5.0\n"
                    
                    if activity.get('description'):
                        response += f"   📝 {activity.get('description')}\n"
                    
                    # 添加附近美食信息
                    if activity.get('nearby_restaurants'):
                        restaurants = activity['nearby_restaurants']
                        if restaurants:
                            response += f"   🍽️  附近美食推荐（2公里内）：\n"
                            for j, restaurant in enumerate(restaurants[:3], 1):  # 最多显示3个
                                response += f"      {j}. {restaurant.get('name', '未知餐厅')}"
                                if restaurant.get('distance'):
                                    response += f"（距离{restaurant.get('distance')}）"
                                if restaurant.get('rating'):
                                    response += f" ⭐{restaurant.get('rating')}"
                                if restaurant.get('price_range'):
                                    response += f" 💰{restaurant.get('price_range')}"
                                if restaurant.get('specialties'):
                                    specialties = restaurant.get('specialties', [])
                                    if specialties:
                                        response += f" 特色：{', '.join(specialties[:3])}"
                                response += "\n"
                    
                    # 添加交通信息（只在不是最后一个景点时显示）
                    if i < len(activities) - 1 and activity.get('transportation_to_next'):
                        transport = activity['transportation_to_next']
                        if isinstance(transport, dict):
                            mode = transport.get('mode', '未知')
                            distance = transport.get('distance', 'N/A')
                            duration = transport.get('duration', 'N/A')
                            
                            response += f"   🚗 前往下一景点：{mode}"
                            if distance and distance != 'N/A':
                                response += f"，距离{distance}"
                            if duration and duration != 'N/A':
                                response += f"，预计{duration}"
                            
                            # 费用信息（不同交通方式字段可能不同）
                            cost = transport.get('cost') or transport.get('toll_cost')
                            if cost and cost > 0:
                                response += f"，费用约{cost}元"
                            response += "\n"
                        else:
                            response += f"   🚗 前往下一景点：交通信息获取中...\n"
                
                # 添加酒店推荐（每天最后一个景点后）
                if day_plan.get('hotels'):
                    hotels = day_plan['hotels']
                    if hotels:
                        response += f"\n🏨 附近酒店推荐（距离最后一个景点3公里内）：\n"
                        for j, hotel in enumerate(hotels[:3], 1):  # 最多显示3个
                            response += f"   {j}. {hotel.get('name', '未知酒店')}\n"
                            
                            if hotel.get('rating'):
                                response += f"      ⭐ 评分：{hotel.get('rating')}/5.0\n"
                            
                            if hotel.get('price'):
                                response += f"      💰 价格：¥{hotel.get('price')}/晚（{hotel.get('room_type', '标准间')}）\n"
                            
                            if hotel.get('distance'):
                                response += f"      📍 距离景点：{hotel.get('distance')}\n"
                            
                            if hotel.get('address'):
                                response += f"      📍 地址：{hotel.get('address')}\n"
                            
                            # 显示从景点到酒店的交通方式
                            if hotel.get('transportation_from_attraction'):
                                transport = hotel['transportation_from_attraction']
                                if isinstance(transport, dict):
                                    mode = transport.get('mode', '未知')
                                    distance = transport.get('distance', 'N/A')
                                    duration = transport.get('duration', 'N/A')
                                    response += f"      🚗 从景点前往：{mode}，距离{distance}，预计{duration}\n"
                            
                            # 显示酒店附近美食
                            if hotel.get('nearby_restaurants'):
                                restaurants = hotel['nearby_restaurants']
                                if restaurants:
                                    response += f"      🍽️  附近美食（2公里内）：\n"
                                    for k, restaurant in enumerate(restaurants[:2], 1):  # 最多显示2个
                                        response += f"         {k}. {restaurant.get('name', '未知餐厅')}"
                                        if restaurant.get('distance'):
                                            response += f"（距离{restaurant.get('distance')}）"
                                        if restaurant.get('rating'):
                                            response += f" ⭐{restaurant.get('rating')}"
                                        response += "\n"
                            
                            response += "\n"
                    
                    response += "\n"
        else:
            # 如果没有详细行程，显示景点列表
            for tool_call in state["tool_calls"]:
                if tool_call.tool_name == "search_attractions" and tool_call.result:
                    response += "\n🏛️ 推荐景点：\n"
                    for attraction in tool_call.result.get("attractions", [])[:5]:
                        response += f"- {attraction['name']}: {attraction.get('description', '')}\n"
                    break
        
        # 添加天气信息
        for tool_call in state["tool_calls"]:
            if tool_call.tool_name == "get_weather" and tool_call.result:
                response += f"\n🌤️ 天气信息：\n{tool_call.result.get('weather', '天气信息获取中...')}\n"
                break
        
        response += "\n💡 温馨提示：\n- 建议提前预订住宿和交通\n- 注意当地天气变化\n- 携带必要的旅行用品\n- 根据实际情况调整行程时间\n\n如需调整行程或有其他问题，请随时告诉我！"
        
        return response
    
    async def get_chat_history(self, session_id: str) -> List[Dict[str, Any]]:
        """获取聊天历史"""
        if session_id in self.sessions:
            state = self.sessions[session_id]
            result = []
            for msg in state["messages"]:
                if hasattr(msg, 'model_dump'):
                    result.append(msg.model_dump())
                else:
                    # 如果是字符串或其他类型，直接添加
                    result.append(msg)
            return result
        return []
    
    async def clear_session(self, session_id: str):
        """清除会话"""
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def _simulate_analysis(self, user_message: str) -> Dict[str, Any]:
        """模拟需求分析"""
        analysis = {
            "目的地": "茂名",
            "旅行天数": 3,
            "出发时间": "下周末",
            "预算范围": "中等",
            "旅行人数": 2,
            "特殊偏好": ["放松", "文化体验"]
        }
        
        # 简单的关键词匹配
        if "深圳" in user_message:
            analysis["目的地"] = "深圳"
        elif "杭州" in user_message:
            analysis["目的地"] = "杭州"
        elif "北京" in user_message:
            analysis["目的地"] = "北京"
        elif "上海" in user_message:
            analysis["目的地"] = "上海"
        elif "广州" in user_message:
            analysis["目的地"] = "广州"
        elif "成都" in user_message:
            analysis["目的地"] = "成都"
        elif "重庆" in user_message:
            analysis["目的地"] = "重庆"
        elif "西安" in user_message:
            analysis["目的地"] = "西安"
        elif "南京" in user_message:
            analysis["目的地"] = "南京"
        elif "苏州" in user_message:
            analysis["目的地"] = "苏州"
        elif "厦门" in user_message:
            analysis["目的地"] = "厦门"
        elif "青岛" in user_message:
            analysis["目的地"] = "青岛"
        elif "大连" in user_message:
            analysis["目的地"] = "大连"
        elif "三亚" in user_message:
            analysis["目的地"] = "三亚"
        elif "昆明" in user_message:
            analysis["目的地"] = "昆明"
        elif "长沙" in user_message:
            analysis["目的地"] = "长沙"
        elif "武汉" in user_message:
            analysis["目的地"] = "武汉"
        elif "郑州" in user_message:
            analysis["目的地"] = "郑州"
        elif "济南" in user_message:
            analysis["目的地"] = "济南"
        elif "石家庄" in user_message:
            analysis["目的地"] = "石家庄"
        elif "太原" in user_message:
            analysis["目的地"] = "太原"
        elif "沈阳" in user_message:
            analysis["目的地"] = "沈阳"
        elif "哈尔滨" in user_message:
            analysis["目的地"] = "哈尔滨"
        elif "长春" in user_message:
            analysis["目的地"] = "长春"
        elif "南昌" in user_message:
            analysis["目的地"] = "南昌"
        elif "合肥" in user_message:
            analysis["目的地"] = "合肥"
        elif "福州" in user_message:
            analysis["目的地"] = "福州"
        elif "南宁" in user_message:
            analysis["目的地"] = "南宁"
        elif "海口" in user_message:
            analysis["目的地"] = "海口"
        elif "贵阳" in user_message:
            analysis["目的地"] = "贵阳"
        elif "兰州" in user_message:
            analysis["目的地"] = "兰州"
        elif "西宁" in user_message:
            analysis["目的地"] = "西宁"
        elif "银川" in user_message:
            analysis["目的地"] = "银川"
        elif "乌鲁木齐" in user_message:
            analysis["目的地"] = "乌鲁木齐"
        elif "拉萨" in user_message:
            analysis["目的地"] = "拉萨"
        elif "茂名" in user_message:
            analysis["目的地"] = "茂名"
        
        if "天" in user_message:
            import re
            days_match = re.search(r'(\d+)天', user_message)
            if days_match:
                analysis["旅行天数"] = int(days_match.group(1))
        
        if "父母" in user_message or "家人" in user_message:
            analysis["旅行人数"] = 3
            analysis["特殊偏好"] = ["家庭旅行", "轻松"]
        
        return analysis
