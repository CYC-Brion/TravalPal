import asyncio
import random
import os
import httpx
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

class TravelTools:
    """旅行相关工具集合（集成高德地图API）"""
    
    def __init__(self):
        # 高德地图API配置
        self.amap_api_key = os.getenv("AMAP_API_KEY")
        self.amap_weather_url = os.getenv("AMAP_WEATHER_URL", "https://restapi.amap.com/v3/weather/weatherInfo")
        self.use_real_weather = bool(self.amap_api_key and self.amap_api_key != "your_amap_api_key_here")
        self.use_real_route = bool(self.amap_api_key and self.amap_api_key != "your_amap_api_key_here")
        
        # 高德地图路径规划API URL配置
        self.amap_geocode_url = os.getenv("AMAP_GEOCODE_URL", "https://restapi.amap.com/v3/geocode/geo")
        self.amap_driving_route_url = os.getenv("AMAP_DRIVING_ROUTE_URL", "https://restapi.amap.com/v3/direction/driving")
        self.amap_transit_route_url = os.getenv("AMAP_TRANSIT_ROUTE_URL", "https://restapi.amap.com/v3/direction/transit/integrated")
        self.amap_walking_route_url = os.getenv("AMAP_WALKING_ROUTE_URL", "https://restapi.amap.com/v3/direction/walking")
        
        # 高德地图POI搜索API URL配置
        self.amap_poi_text_url = os.getenv("AMAP_POI_TEXT_URL", "https://restapi.amap.com/v3/place/text")
        self.amap_poi_around_url = os.getenv("AMAP_POI_AROUND_URL", "https://restapi.amap.com/v3/place/around")
        self.amap_poi_polygon_url = os.getenv("AMAP_POI_POLYGON_URL", "https://restapi.amap.com/v3/place/polygon")
        self.amap_poi_detail_url = os.getenv("AMAP_POI_DETAIL_URL", "https://restapi.amap.com/v3/place/detail")
        
        # OpenAI配置
        api_key = os.getenv("OPENAI_API_KEY")
        api_base = os.getenv("OPENAI_API_BASE")
        if api_key and api_key != "your_openai_api_key_here":
            llm_params = {
                "model": "gpt-4",
                "temperature": 0.7,
                "api_key": api_key
            }
            if api_base:
                llm_params["base_url"] = api_base
            self.llm = ChatOpenAI(**llm_params)
            self.use_real_llm = True
        else:
            self.llm = None
            self.use_real_llm = False
        
        if self.use_real_weather:
            print("✅ 高德地图API Key 已设置，使用真实天气数据")
        else:
            print("⚠️  高德地图API Key 未设置，使用模拟天气数据")
        
        if self.use_real_route:
            print("✅ 高德地图API Key 已设置，使用真实路线规划")
        else:
            print("⚠️  高德地图API Key 未设置，使用模拟路线数据")
        # 模拟数据
        self.attractions_data = {
            "茂名": [
                {
                    "name": "放鸡岛",
                    "description": "南海上的生态宝岛，以清澈海水和原始森林闻名，是潜水、海钓的绝佳地点。",
                    "rating": 4.5,
                    "type": "自然景观",
                    "cost": 120
                },
                {
                    "name": "浪漫海岸",
                    "description": "茂名最负盛名的滨海度假区，拥有5.3公里生态海岸线，沙滩细腻，海水清澈。",
                    "rating": 4.8,
                    "type": "海滩度假",
                    "cost": 80
                },
                {
                    "name": "高州冼太庙",
                    "description": "纪念岭南巾帼英雄冼夫人的重要文化遗址，建筑古朴庄严，历史底蕴深厚。",
                    "rating": 4.3,
                    "type": "历史文化",
                    "cost": 30
                },
                {
                    "name": "茂名森林公园",
                    "description": "被誉为'城市绿肺'，占地4500亩，拥有珍稀植物和观鸟区，适合亲子自然教育。",
                    "rating": 4.2,
                    "type": "自然生态",
                    "cost": 25
                }
            ],
            "杭州": [
                {
                    "name": "西湖",
                    "description": "中国著名的风景名胜区，以秀丽的湖光山色和众多的名胜古迹闻名中外。",
                    "rating": 4.7,
                    "type": "自然景观",
                    "cost": 0
                },
                {
                    "name": "灵隐寺",
                    "description": "中国佛教著名寺院，也是江南著名古刹之一，历史悠久，文化底蕴深厚。",
                    "rating": 4.4,
                    "type": "宗教文化",
                    "cost": 45
                },
                {
                    "name": "雷峰塔",
                    "description": "西湖十景之一，因白娘子的传说而闻名，是杭州的标志性建筑。",
                    "rating": 4.3,
                    "type": "历史文化",
                    "cost": 40
                }
            ]
        }
        
        self.hotels_data = {
            "茂名": [
                {
                    "name": "维多利亚国际酒店(茂名高铁站嘉燕店)",
                    "rating": 4.9,
                    "price": 249,
                    "facilities": ["免费Wi-Fi", "停车场", "餐厅", "茶室"],
                    "location": "距茂名高铁站8分钟车程"
                },
                {
                    "name": "茂名浪漫海岸温德姆酒店",
                    "rating": 4.8,
                    "price": 913,
                    "facilities": ["海景房", "私人海滩", "无边际泳池", "免费停车"],
                    "location": "浪漫海岸度假区"
                }
            ],
            "杭州": [
                {
                    "name": "杭州西湖国宾馆",
                    "rating": 4.6,
                    "price": 1200,
                    "facilities": ["湖景房", "SPA", "健身房", "商务中心"],
                    "location": "西湖景区内"
                },
                {
                    "name": "杭州香格里拉大酒店",
                    "rating": 4.5,
                    "price": 800,
                    "facilities": ["江景房", "游泳池", "多个餐厅", "会议设施"],
                    "location": "钱塘江畔"
                }
            ]
        }
        
        self.weather_data = {
            "茂名": "茂名近期天气晴朗，气温25-30°C，适合户外活动。建议携带防晒用品。",
            "杭州": "杭州天气多云转晴，气温20-25°C，早晚温差较大，建议携带薄外套。"
        }
    
    async def search_attractions(self, destination: str, days: int = 3) -> Dict[str, Any]:
        """搜索景点信息（使用OpenAI搜索推荐景点）"""
        if self.use_real_llm:
            return await self._search_attractions_with_llm(destination, days)
        else:
            return await self._search_attractions_fallback(destination)
    
    async def _search_attractions_with_llm(self, destination: str, days: int) -> Dict[str, Any]:
        """使用OpenAI搜索推荐景点"""
        try:
            prompt = f"""
请为{destination}推荐{days}天游玩的景点，要求：
1. 推荐{days * 2}到{days * 3}个热门景点（根据天数合理推荐）
2. 每个景点需要包含以下信息：
   - 景点名称（准确的中文名称）
   - 景点描述（50-100字）
   - 推荐游玩时长（小时，如：2-3小时）
   - 景点类型（如：自然景观、历史文化、主题公园等）
   - 门票价格（元，如果是免费则写0）
   - 评分（1-5分，保留1位小数）
   - 开放时间（如：08:00-18:00）

3. 请以JSON格式返回，格式如下：
{{
    "attractions": [
        {{
            "name": "景点名称",
            "description": "景点描述",
            "duration": "2-3小时",
            "type": "景点类型",
            "cost": 门票价格,
            "rating": 4.5,
            "open_time": "08:00-18:00"
        }}
    ]
}}

请确保返回的是有效的JSON格式，只返回JSON，不要有其他文字。
"""
            
            messages = [
                SystemMessage(content="你是一个专业的旅行规划专家，熟悉中国各地的旅游景点。"),
                HumanMessage(content=prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            content = response.content if hasattr(response, 'content') else str(response)
            
            # 尝试解析JSON
            try:
                # 移除可能的markdown代码块标记
                content = content.strip()
                if content.startswith("```json"):
                    content = content[7:]
                if content.startswith("```"):
                    content = content[3:]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()
                
                data = json.loads(content)
                attractions = data.get("attractions", [])
                
                # 为每个景点获取坐标
                for attraction in attractions:
                    location_info = await self._get_attraction_location(
                        destination, attraction.get("name", "")
                    )
                    attraction.update(location_info)
                
                return {
                    "destination": destination,
                    "attractions": attractions,
                    "total": len(attractions),
                    "source": "OpenAI推荐",
                    "timestamp": datetime.now().isoformat()
                }
            except json.JSONDecodeError as e:
                print(f"解析OpenAI返回的JSON失败: {e}")
                print(f"返回内容: {content[:200]}")
                return await self._search_attractions_fallback(destination)
                
        except Exception as e:
            print(f"使用OpenAI搜索景点失败: {e}")
            return await self._search_attractions_fallback(destination)
    
    async def _search_attractions_fallback(self, destination: str) -> Dict[str, Any]:
        """备用方案：使用预设数据"""
        await asyncio.sleep(0.5)
        
        attractions = self.attractions_data.get(destination, [])
        if not attractions:
            attractions = [
                {
                    "name": f"{destination}著名景点1",
                    "description": f"这是{destination}的一个著名景点，值得一游。",
                    "rating": 4.0,
                    "type": "景点",
                    "cost": 50,
                    "duration": "2-3小时",
                    "open_time": "08:00-18:00"
                },
                {
                    "name": f"{destination}著名景点2", 
                    "description": f"这是{destination}的另一个热门景点，风景优美。",
                    "rating": 4.2,
                    "type": "景点",
                    "cost": 60,
                    "duration": "1-2小时",
                    "open_time": "09:00-17:00"
                }
            ]
        
        # 为每个景点获取坐标
        for attraction in attractions:
            location_info = await self._get_attraction_location(
                destination, attraction.get("name", "")
            )
            attraction.update(location_info)
        
        return {
            "destination": destination,
            "attractions": attractions,
            "total": len(attractions),
            "source": "预设数据",
            "timestamp": datetime.now().isoformat()
        }
    
    async def _get_attraction_location(self, city: str, attraction_name: str) -> Dict[str, Any]:
        """获取景点坐标"""
        if not self.use_real_route:
            return {
                "location": f"{city}{attraction_name}",
                "longitude": None,
                "latitude": None
            }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 使用高德地图POI搜索API
                poi_url = "https://restapi.amap.com/v3/place/text"
                params = {
                    "key": self.amap_api_key,
                    "keywords": f"{city}{attraction_name}",
                    "city": city,
                    "types": "风景名胜|公园广场",
                    "output": "json"
                }
                
                response = await client.get(poi_url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "1" and data.get("pois"):
                        poi = data["pois"][0]
                        location_str = poi.get("location", "")
                        if location_str:
                            lon, lat = location_str.split(",")
                            return {
                                "location": poi.get("address", f"{city}{attraction_name}"),
                                "longitude": float(lon),
                                "latitude": float(lat)
                            }
                
                return {
                    "location": f"{city}{attraction_name}",
                    "longitude": None,
                    "latitude": None
                }
        except Exception as e:
            print(f"获取景点坐标失败: {e}")
            return {
                "location": f"{city}{attraction_name}",
                "longitude": None,
                "latitude": None
            }
    
    async def search_hotels(self, destination: str) -> Dict[str, Any]:
        """搜索酒店信息"""
        await asyncio.sleep(0.5)  # 模拟API调用延迟
        
        hotels = self.hotels_data.get(destination, [])
        if not hotels:
            # 如果没有预设数据，生成通用酒店
            hotels = [
                {
                    "name": f"{destination}商务酒店",
                    "rating": 4.0,
                    "price": 200,
                    "facilities": ["免费Wi-Fi", "停车场"],
                    "location": f"{destination}市中心"
                },
                {
                    "name": f"{destination}度假酒店",
                    "rating": 4.3,
                    "price": 400,
                    "facilities": ["游泳池", "餐厅", "SPA"],
                    "location": f"{destination}景区附近"
                }
            ]
        
        return {
            "destination": destination,
            "hotels": hotels,
            "total": len(hotels),
            "timestamp": datetime.now().isoformat()
        }
    
    async def get_weather(self, destination: str) -> Dict[str, Any]:
        """获取天气信息（集成高德地图API）"""
        if self.use_real_weather:
            return await self._get_real_weather(destination)
        else:
            return await self._get_simulated_weather(destination)
    
    async def _get_real_weather(self, destination: str) -> Dict[str, Any]:
        """调用高德地图API获取真实天气信息"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 首先获取城市编码
                city_code = await self._get_city_code(destination, client)
                if not city_code:
                    return await self._get_simulated_weather(destination)
                
                # 获取天气信息
                params = {
                    "key": self.amap_api_key,
                    "city": city_code,
                    "extensions": "all"  # 获取详细天气信息
                }
                
                response = await client.get(self.amap_weather_url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"高德地图API响应: {data}")  # 调试信息
                    
                    if data.get("status") == "1" and data.get("forecasts"):
                        forecasts = data["forecasts"]
                        if forecasts and len(forecasts) > 0:
                            forecast = forecasts[0]
                            print(f"forecast数据类型: {type(forecast)}")
                            print(f"forecast内容: {forecast}")
                            weather_info = self._format_weather_data(forecast, destination)
                            
                            return {
                                "destination": destination,
                                "weather": weather_info,
                                "source": "高德地图API",
                                "timestamp": datetime.now().isoformat()
                            }
                        else:
                            print("高德地图API返回的forecasts为空")
                            return await self._get_simulated_weather(destination)
                    else:
                        print(f"高德地图API返回错误: {data.get('info', '未知错误')}")
                        print(f"API响应状态: {data.get('status')}")
                        return await self._get_simulated_weather(destination)
                else:
                    print(f"高德地图API调用失败: HTTP {response.status_code}")
                    return await self._get_simulated_weather(destination)
                    
        except Exception as e:
            print(f"获取天气信息异常: {e}")
            return await self._get_simulated_weather(destination)
    
    async def _get_city_code(self, city_name: str, client: httpx.AsyncClient) -> str:
        """获取城市编码"""
        try:
            # 高德地图地理编码API
            geocode_url = "https://restapi.amap.com/v3/geocode/geo"
            params = {
                "key": self.amap_api_key,
                "address": city_name
            }
            
            response = await client.get(geocode_url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1" and data.get("geocodes"):
                    geocode = data["geocodes"][0]
                    adcode = geocode.get("adcode")
                    if adcode:
                        return adcode
            
            # 如果无法获取城市编码，尝试使用城市名称
            return city_name
            
        except Exception as e:
            print(f"获取城市编码异常: {e}")
            return city_name
    
    def _format_weather_data(self, forecast: Dict[str, Any], destination: str) -> str:
        """格式化天气数据"""
        try:
            # 检查数据类型
            if not isinstance(forecast, dict):
                print(f"警告: forecast不是字典类型，实际类型: {type(forecast)}")
                return f"{destination}天气信息获取中..."
            
            city_info = forecast.get("city", {})
            casts = forecast.get("casts", [])
            
            # 检查casts是否为列表
            if not isinstance(casts, list):
                print(f"警告: casts不是列表类型，实际类型: {type(casts)}")
                return f"{destination}天气信息获取中..."
            
            if not casts:
                return f"{destination}天气信息获取中..."
            
            # 获取今天和明天的天气
            today = casts[0]
            tomorrow = casts[1] if len(casts) > 1 else None
            
            # 检查today是否为字典
            if not isinstance(today, dict):
                print(f"警告: today不是字典类型，实际类型: {type(today)}")
                return f"{destination}天气信息获取中..."
            
            weather_text = f"🌤️ {destination}天气信息\n\n"
            weather_text += f"📍 城市：{city_info.get('city', destination) if isinstance(city_info, dict) else destination}\n"
            weather_text += f"📅 日期：{today.get('date', '今天')}\n"
            weather_text += f"🌡️ 温度：{today.get('daytemp', 'N/A')}°C - {today.get('nighttemp', 'N/A')}°C\n"
            weather_text += f"☁️ 天气：{today.get('dayweather', 'N/A')}\n"
            weather_text += f"💨 风向：{today.get('daywind', 'N/A')} {today.get('daywind_force', 'N/A')}级\n"
            weather_text += f"🌧️ 降雨概率：{today.get('dayrain', 'N/A')}%\n"
            
            if tomorrow and isinstance(tomorrow, dict):
                weather_text += f"\n📅 明天({tomorrow.get('date', '明天')})：\n"
                weather_text += f"🌡️ 温度：{tomorrow.get('daytemp', 'N/A')}°C - {tomorrow.get('nighttemp', 'N/A')}°C\n"
                weather_text += f"☁️ 天气：{tomorrow.get('dayweather', 'N/A')}\n"
            
            # 添加出行建议
            weather_text += "\n💡 出行建议：\n"
            day_temp_str = today.get('daytemp', '0')
            try:
                day_temp = int(day_temp_str) if str(day_temp_str).isdigit() else 0
            except (ValueError, TypeError):
                day_temp = 0
                
            if day_temp > 30:
                weather_text += "- 天气炎热，注意防晒和补水\n"
            elif day_temp < 10:
                weather_text += "- 天气较冷，注意保暖\n"
            else:
                weather_text += "- 天气适宜，适合户外活动\n"
            
            day_weather = today.get('dayweather', '')
            if day_weather in ['雨', '雷阵雨', '暴雨']:
                weather_text += "- 有降雨，建议携带雨具\n"
            
            return weather_text
            
        except Exception as e:
            print(f"格式化天气数据异常: {e}")
            print(f"forecast数据类型: {type(forecast)}")
            print(f"forecast内容: {forecast}")
            return f"{destination}天气信息获取中..."
    
    async def _get_simulated_weather(self, destination: str) -> Dict[str, Any]:
        """获取模拟天气信息（备用方案）"""
        await asyncio.sleep(0.3)  # 模拟API调用延迟
        
        weather_info = self.weather_data.get(destination, f"{destination}天气信息获取中...")
        
        return {
            "destination": destination,
            "weather": weather_info,
            "source": "模拟数据",
            "timestamp": datetime.now().isoformat()
        }
    
    async def search_transportation(self, origin: str, destination: str, date: str) -> Dict[str, Any]:
        """搜索交通信息"""
        await asyncio.sleep(0.8)  # 模拟API调用延迟
        
        # 模拟航班信息
        flights = [
            {
                "type": "航班",
                "airline": "中国南方航空",
                "flight_number": "CZ1234",
                "departure_time": "08:30",
                "arrival_time": "10:45",
                "price": 800,
                "duration": "2小时15分钟"
            },
            {
                "type": "航班", 
                "airline": "中国东方航空",
                "flight_number": "MU5678",
                "departure_time": "14:20",
                "arrival_time": "16:35",
                "price": 750,
                "duration": "2小时15分钟"
            }
        ]
        
        # 模拟高铁信息
        trains = [
            {
                "type": "高铁",
                "train_number": "G1234",
                "departure_time": "09:00",
                "arrival_time": "12:30",
                "price": 300,
                "duration": "3小时30分钟"
            }
        ]
        
        return {
            "origin": origin,
            "destination": destination,
            "date": date,
            "flights": flights,
            "trains": trains,
            "timestamp": datetime.now().isoformat()
        }
    
    async def search_restaurants(self, destination: str) -> Dict[str, Any]:
        """搜索餐厅信息"""
        await asyncio.sleep(0.4)  # 模拟API调用延迟
        
        restaurants = [
            {
                "name": f"{destination}特色餐厅",
                "cuisine": "本地菜",
                "rating": 4.2,
                "price_range": "¥50-100",
                "specialties": ["特色菜1", "特色菜2"]
            },
            {
                "name": f"{destination}海鲜餐厅",
                "cuisine": "海鲜",
                "rating": 4.5,
                "price_range": "¥100-200",
                "specialties": ["新鲜海鲜", "特色料理"]
            }
        ]
        
        return {
            "destination": destination,
            "restaurants": restaurants,
            "total": len(restaurants),
            "timestamp": datetime.now().isoformat()
        }
    
    async def search_nearby_hotels(self, location_lng: float, location_lat: float, 
                                  city: str, travelers: int = 2, radius: int = 3000, 
                                  check_in_date: Optional[str] = None) -> Dict[str, Any]:
        """使用POI周边搜索API搜索景点附近的酒店"""
        if not self.use_real_route:
            # 返回模拟数据
            room_type = "双床房" if travelers >= 2 else "大床房"
            return {
                "location": {"longitude": location_lng, "latitude": location_lat},
                "hotels": [
                    {
                        "name": f"{city}商务酒店",
                        "rating": 4.2,
                        "price": random.randint(200, 500),
                        "room_type": room_type,
                        "distance": f"{random.randint(500, 1500)}米",
                        "address": f"{city}某街道",
                        "facilities": ["免费Wi-Fi", "停车场", "餐厅"]
                    }
                ],
                "total": 1,
                "source": "模拟数据",
                "timestamp": datetime.now().isoformat()
            }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                params = {
                    "key": self.amap_api_key,
                    "location": f"{location_lng},{location_lat}",
                    "radius": radius,
                    "types": "100000",  # 住宿服务
                    "city": city,
                    "sortrule": "distance",  # 按距离排序
                    "offset": 10,  # 每页10条
                    "page": 1,
                    "extensions": "all"  # 返回详细信息
                }
                
                response = await client.get(self.amap_poi_around_url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "1" and data.get("pois"):
                        pois = data.get("pois", [])
                        hotels = []
                        
                        for poi in pois[:5]:  # 最多返回5个
                            hotel = {
                                "name": poi.get("name", ""),
                                "type": poi.get("type", ""),
                                "address": poi.get("address", ""),
                                "distance": f"{poi.get('distance', 0)}米" if poi.get("distance") else "未知",
                                "location": {
                                    "longitude": None,
                                    "latitude": None
                                }
                            }
                            
                            # 处理坐标信息
                            location = poi.get("location", "")
                            if location:
                                try:
                                    if isinstance(location, str):
                                        lon, lat = location.split(",")
                                        hotel["location"] = {
                                            "longitude": float(lon.strip()),
                                            "latitude": float(lat.strip())
                                        }
                                    elif isinstance(location, list) and len(location) >= 2:
                                        hotel["location"] = {
                                            "longitude": float(location[0]),
                                            "latitude": float(location[1])
                                        }
                                except (ValueError, IndexError, TypeError):
                                    pass
                            
                            # 提取评分和价格（如果存在）
                            biz_ext = poi.get("biz_ext", {})
                            if biz_ext and isinstance(biz_ext, dict):
                                # 处理评分
                                if "rating" in biz_ext:
                                    rating = biz_ext.get("rating", 0)
                                    try:
                                        if isinstance(rating, (int, float)):
                                            hotel["rating"] = float(rating)
                                        elif isinstance(rating, str):
                                            hotel["rating"] = float(rating)
                                        elif isinstance(rating, list) and len(rating) > 0:
                                            hotel["rating"] = float(rating[0])
                                    except (ValueError, TypeError, IndexError):
                                        pass
                                
                                # 处理价格（人均消费或最低价格）
                                if "cost" in biz_ext:
                                    cost = biz_ext.get("cost", "")
                                    try:
                                        if isinstance(cost, (int, float)):
                                            hotel["price"] = int(cost)
                                        elif isinstance(cost, str) and cost:
                                            hotel["price"] = int(float(cost))
                                        elif isinstance(cost, list) and len(cost) > 0:
                                            hotel["price"] = int(float(cost[0]))
                                    except (ValueError, TypeError, IndexError):
                                        pass
                            
                            # 如果没有价格信息，根据评分估算价格
                            if "price" not in hotel:
                                rating = hotel.get("rating", 4.0)
                                # 根据评分估算价格（评分越高，价格越高）
                                base_price = 150
                                price_multiplier = rating * 50
                                hotel["price"] = int(base_price + price_multiplier + random.randint(-50, 100))
                            
                            # 根据人数确定房型
                            if travelers >= 3:
                                hotel["room_type"] = "家庭房/三人间"
                            elif travelers == 2:
                                hotel["room_type"] = "双床房/大床房"
                            else:
                                hotel["room_type"] = "大床房"
                            
                            # 提取设施信息
                            tel = poi.get("tel", "")
                            if tel:
                                hotel["phone"] = tel
                            
                            hotels.append(hotel)
                        
                        return {
                            "location": {"longitude": location_lng, "latitude": location_lat},
                            "hotels": hotels,
                            "total": len(hotels),
                            "travelers": travelers,
                            "check_in_date": check_in_date,
                            "source": "高德地图POI搜索",
                            "timestamp": datetime.now().isoformat()
                        }
                
                # 如果API调用失败，返回空结果
                return {
                    "location": {"longitude": location_lng, "latitude": location_lat},
                    "hotels": [],
                    "total": 0,
                    "source": "API调用失败",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"搜索附近酒店失败: {e}")
            return {
                "location": {"longitude": location_lng, "latitude": location_lat},
                "hotels": [],
                "total": 0,
                "source": f"异常: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    async def search_nearby_restaurants(self, location_lng: float, location_lat: float, 
                                       city: str, radius: int = 2000, keywords: str = "特色美食") -> Dict[str, Any]:
        """使用POI周边搜索API搜索景点附近的美食"""
        if not self.use_real_route:
            # 返回模拟数据
            return {
                "location": {"longitude": location_lng, "latitude": location_lat},
                "restaurants": [
                    {
                        "name": f"{city}特色餐厅",
                        "cuisine": "本地菜",
                        "rating": 4.2,
                        "price_range": "¥50-100",
                        "distance": f"{random.randint(100, 500)}米",
                        "address": f"{city}某街道"
                    }
                ],
                "total": 1,
                "source": "模拟数据",
                "timestamp": datetime.now().isoformat()
            }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                params = {
                    "key": self.amap_api_key,
                    "location": f"{location_lng},{location_lat}",
                    "radius": radius,
                    "keywords": keywords,
                    "types": "050000",  # 餐饮服务
                    "city": city,
                    "sortrule": "distance",  # 按距离排序
                    "offset": 10,  # 每页10条
                    "page": 1,
                    "extensions": "all"  # 返回详细信息
                }
                
                response = await client.get(self.amap_poi_around_url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "1" and data.get("pois"):
                        pois = data.get("pois", [])
                        restaurants = []
                        
                        for poi in pois[:5]:  # 最多返回5个
                            restaurant = {
                                "name": poi.get("name", ""),
                                "type": poi.get("type", ""),
                                "address": poi.get("address", ""),
                                "distance": f"{poi.get('distance', 0)}米" if poi.get("distance") else "未知"
                            }
                            
                            # 处理坐标信息（可能返回字符串或列表）
                            location = poi.get("location", "")
                            if location:
                                try:
                                    if isinstance(location, str):
                                        # 字符串格式：经度,纬度
                                        lon, lat = location.split(",")
                                        restaurant["location"] = {
                                            "longitude": float(lon.strip()),
                                            "latitude": float(lat.strip())
                                        }
                                    elif isinstance(location, list) and len(location) >= 2:
                                        # 列表格式：[经度, 纬度]
                                        restaurant["location"] = {
                                            "longitude": float(location[0]),
                                            "latitude": float(location[1])
                                        }
                                    else:
                                        restaurant["location"] = {"longitude": None, "latitude": None}
                                except (ValueError, IndexError, TypeError) as e:
                                    print(f"解析坐标失败: {location}, 错误: {e}")
                                    restaurant["location"] = {"longitude": None, "latitude": None}
                            else:
                                restaurant["location"] = {"longitude": None, "latitude": None}
                            
                            # 提取评分和人均消费（如果存在）
                            biz_ext = poi.get("biz_ext", {})
                            if biz_ext and isinstance(biz_ext, dict):
                                # 处理评分
                                if "rating" in biz_ext:
                                    rating = biz_ext.get("rating", 0)
                                    try:
                                        if isinstance(rating, (int, float)):
                                            restaurant["rating"] = float(rating)
                                        elif isinstance(rating, str):
                                            restaurant["rating"] = float(rating)
                                        elif isinstance(rating, list) and len(rating) > 0:
                                            restaurant["rating"] = float(rating[0])
                                    except (ValueError, TypeError, IndexError):
                                        pass  # 如果转换失败，跳过评分
                                
                                # 处理人均消费
                                if "cost" in biz_ext:
                                    cost = biz_ext.get("cost", "")
                                    try:
                                        if isinstance(cost, (int, float)):
                                            restaurant["price_range"] = f"¥{int(cost)}"
                                        elif isinstance(cost, str) and cost:
                                            restaurant["price_range"] = f"¥{cost}"
                                        elif isinstance(cost, list) and len(cost) > 0:
                                            restaurant["price_range"] = f"¥{cost[0]}"
                                    except (ValueError, TypeError, IndexError):
                                        pass  # 如果转换失败，跳过价格
                            
                            # 提取特色标签
                            tag = poi.get("tag", "")
                            if tag:
                                if isinstance(tag, str):
                                    restaurant["specialties"] = [t.strip() for t in tag.split(",") if t.strip()]
                                elif isinstance(tag, list):
                                    restaurant["specialties"] = [str(t).strip() for t in tag if t]
                            
                            restaurants.append(restaurant)
                        
                        return {
                            "location": {"longitude": location_lng, "latitude": location_lat},
                            "restaurants": restaurants,
                            "total": len(restaurants),
                            "source": "高德地图POI搜索",
                            "timestamp": datetime.now().isoformat()
                        }
                
                # 如果API调用失败，返回空结果
                return {
                    "location": {"longitude": location_lng, "latitude": location_lat},
                    "restaurants": [],
                    "total": 0,
                    "source": "API调用失败",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"搜索附近美食失败: {e}")
            return {
                "location": {"longitude": location_lng, "latitude": location_lat},
                "restaurants": [],
                "total": 0,
                "source": f"异常: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }
    
    async def geocode_address(self, address: str, city: Optional[str] = None) -> Optional[Dict[str, float]]:
        """使用地理编码API将地址转换为坐标"""
        if not self.use_real_route:
            return None
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                params = {
                    "key": self.amap_api_key,
                    "address": address
                }
                if city:
                    params["city"] = city
                
                response = await client.get(self.amap_geocode_url, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("status") == "1" and data.get("geocodes"):
                        geocode = data["geocodes"][0]
                        location_str = geocode.get("location", "")
                        if location_str:
                            lon, lat = location_str.split(",")
                            return {
                                "longitude": float(lon),
                                "latitude": float(lat)
                            }
        except Exception as e:
            print(f"地理编码失败 {address}: {e}")
        
        return None
    
    async def get_route_info(self, origin: str, destination: str, 
                            origin_lng: Optional[float] = None, origin_lat: Optional[float] = None,
                            dest_lng: Optional[float] = None, dest_lat: Optional[float] = None,
                            city: Optional[str] = None, geocode_calls: Optional[List] = None) -> Dict[str, Any]:
        """获取路线信息（支持高德地图API，自动进行地理编码）"""
        # 如果没有坐标，先进行地理编码
        if self.use_real_route:
            if not origin_lng or not origin_lat:
                origin_coords = await self.geocode_address(origin, city)
                if origin_coords:
                    origin_lng = origin_coords["longitude"]
                    origin_lat = origin_coords["latitude"]
                    # 记录地理编码调用
                    if geocode_calls is not None:
                        geocode_calls.append({
                            "address": origin,
                            "result": origin_coords
                        })
            
            if not dest_lng or not dest_lat:
                dest_coords = await self.geocode_address(destination, city)
                if dest_coords:
                    dest_lng = dest_coords["longitude"]
                    dest_lat = dest_coords["latitude"]
                    # 记录地理编码调用
                    if geocode_calls is not None:
                        geocode_calls.append({
                            "address": destination,
                            "result": dest_coords
                        })
        
        if self.use_real_route and origin_lng and origin_lat and dest_lng and dest_lat:
            return await self._get_real_route_info(origin, destination, origin_lng, origin_lat, dest_lng, dest_lat)
        else:
            return await self._get_simulated_route_info(origin, destination)
    
    async def _get_real_route_info(self, origin: str, destination: str,
                                  origin_lng: float, origin_lat: float,
                                  dest_lng: float, dest_lat: float) -> Dict[str, Any]:
        """调用高德地图API获取真实路线信息，比较三种交通方式，选择最快的"""
        comparison_steps = []  # 记录比较过程
        routes = []
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 1. 获取驾车路线
                try:
                    comparison_steps.append(f"正在查询从 {origin} 到 {destination} 的驾车路线...")
                    driving_route = await self._get_driving_route(
                        client, origin_lng, origin_lat, dest_lng, dest_lat
                    )
                    if driving_route:
                        routes.append(driving_route)
                        comparison_steps.append(
                            f"✅ 驾车路线：距离 {driving_route.get('distance', 'N/A')}，"
                            f"预计 {driving_route.get('duration', 'N/A')}"
                        )
                    else:
                        comparison_steps.append("❌ 驾车路线：查询失败")
                except Exception as e:
                    print(f"获取驾车路线异常: {e}")
                    comparison_steps.append(f"❌ 驾车路线：查询异常 - {str(e)}")
                
                # 2. 获取公交路线
                try:
                    comparison_steps.append(f"正在查询从 {origin} 到 {destination} 的公共交通路线...")
                    transit_route = await self._get_transit_route(
                        client, origin_lng, origin_lat, dest_lng, dest_lat
                    )
                    if transit_route:
                        routes.append(transit_route)
                        comparison_steps.append(
                            f"✅ 公共交通路线：距离 {transit_route.get('distance', 'N/A')}，"
                            f"预计 {transit_route.get('duration', 'N/A')}"
                        )
                    else:
                        comparison_steps.append("❌ 公共交通路线：查询失败")
                except Exception as e:
                    print(f"获取公交路线异常: {e}")
                    comparison_steps.append(f"❌ 公共交通路线：查询异常 - {str(e)}")
                
                # 3. 获取步行路线（如果距离较近）
                try:
                    distance_km = self._calculate_distance(origin_lat, origin_lng, dest_lat, dest_lng)
                    if distance_km < 5:  # 5公里内才推荐步行
                        comparison_steps.append(f"正在查询从 {origin} 到 {destination} 的步行路线...")
                        walking_route = await self._get_walking_route(
                            client, origin_lng, origin_lat, dest_lng, dest_lat
                        )
                        if walking_route:
                            routes.append(walking_route)
                            comparison_steps.append(
                                f"✅ 步行路线：距离 {walking_route.get('distance', 'N/A')}，"
                                f"预计 {walking_route.get('duration', 'N/A')}"
                            )
                        else:
                            comparison_steps.append("❌ 步行路线：查询失败")
                    else:
                        comparison_steps.append(f"⏭️  步行路线：距离 {distance_km:.1f}公里，超过5公里，跳过步行查询")
                except Exception as e:
                    print(f"获取步行路线异常: {e}")
                    comparison_steps.append(f"❌ 步行路线：查询异常 - {str(e)}")
                
                # 如果没有获取到任何路线，使用模拟数据
                if not routes:
                    print(f"未获取到任何路线，使用模拟数据: {origin} -> {destination}")
                    comparison_steps.append("⚠️  所有路线查询失败，使用模拟数据")
                    result = await self._get_simulated_route_info(origin, destination)
                    result["comparison_steps"] = comparison_steps
                    return result
                
                # 按时间排序，推荐最快的
                routes.sort(key=lambda x: x.get("duration_minutes", 9999))
                recommended = routes[0] if routes else None
                
                # 添加比较结果
                if recommended:
                    comparison_steps.append(
                        f"\n🏆 推荐方案：{recommended.get('mode', '未知')} "
                        f"（最快，预计 {recommended.get('duration', 'N/A')}）"
                    )
                    
                    # 显示所有可选方案
                    if len(routes) > 1:
                        comparison_steps.append("\n📊 所有可选方案对比：")
                        for i, route in enumerate(routes, 1):
                            comparison_steps.append(
                                f"  {i}. {route.get('mode', '未知')}："
                                f"距离 {route.get('distance', 'N/A')}，"
                                f"预计 {route.get('duration', 'N/A')}"
                            )
                
                return {
                    "origin": origin,
                    "destination": destination,
                    "routes": routes,
                    "recommended": recommended,
                    "comparison_steps": comparison_steps,
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"获取路线信息异常: {e}")
            import traceback
            traceback.print_exc()
            comparison_steps.append(f"❌ 路线查询异常: {str(e)}")
            result = await self._get_simulated_route_info(origin, destination)
            result["comparison_steps"] = comparison_steps
            return result
    
    async def _get_driving_route(self, client: httpx.AsyncClient,
                                origin_lng: float, origin_lat: float,
                                dest_lng: float, dest_lat: float) -> Optional[Dict[str, Any]]:
        """获取驾车路线"""
        try:
            params = {
                "key": self.amap_api_key,
                "origin": f"{origin_lng},{origin_lat}",
                "destination": f"{dest_lng},{dest_lat}",
                "strategy": 2,  # 2=最短时间，0=速度优先，1=费用优先，3=距离优先
                "extensions": "all"
            }
            
            response = await client.get(self.amap_driving_route_url, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1" and data.get("route"):
                    route = data["route"]
                    paths = route.get("paths", [])
                    if paths:
                        path = paths[0]
                        distance = int(path.get("distance", 0))  # 米
                        duration = int(path.get("duration", 0))  # 秒
                        
                        return {
                            "mode": "驾车",
                            "distance": f"{distance / 1000:.1f}公里",
                            "distance_meters": distance,
                            "duration": f"{duration // 60}分钟",
                            "duration_minutes": duration // 60,
                            "toll_distance": int(path.get("tolls_distance", 0)),
                            "toll_cost": float(path.get("tolls", 0)),
                            "traffic_lights": int(path.get("traffic_lights", 0))
                        }
        except Exception as e:
            print(f"获取驾车路线失败: {e}")
        return None
    
    async def _get_transit_route(self, client: httpx.AsyncClient,
                                origin_lng: float, origin_lat: float,
                                dest_lng: float, dest_lat: float) -> Optional[Dict[str, Any]]:
        """获取公交路线"""
        try:
            params = {
                "key": self.amap_api_key,
                "origin": f"{origin_lng},{origin_lat}",
                "destination": f"{dest_lng},{dest_lat}",
                "city": "",
                "extensions": "all"
            }
            
            response = await client.get(self.amap_transit_route_url, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1" and data.get("route"):
                    route = data["route"]
                    transits = route.get("transits", [])
                    if transits:
                        transit = transits[0]
                        distance = int(transit.get("distance", 0))  # 米
                        duration = int(transit.get("duration", 0))  # 秒
                        cost = float(transit.get("cost", 0))
                        
                        # 获取换乘信息（计算公交/地铁段数，减去1就是换乘次数）
                        segments = transit.get("segments", [])
                        # 统计公交/地铁段数
                        transit_segments = [s for s in segments if s.get("walking") is None or not s.get("walking")]
                        transfer_count = max(0, len(transit_segments) - 1) if len(transit_segments) > 1 else 0
                        
                        return {
                            "mode": "公共交通",
                            "distance": f"{distance / 1000:.1f}公里",
                            "distance_meters": distance,
                            "duration": f"{duration // 60}分钟",
                            "duration_minutes": duration // 60,
                            "cost": cost if cost > 0 else None,
                            "transfer_count": transfer_count
                        }
        except Exception as e:
            print(f"获取公交路线失败: {e}")
        return None
    
    async def _get_walking_route(self, client: httpx.AsyncClient,
                                origin_lng: float, origin_lat: float,
                                dest_lng: float, dest_lat: float) -> Optional[Dict[str, Any]]:
        """获取步行路线"""
        try:
            params = {
                "key": self.amap_api_key,
                "origin": f"{origin_lng},{origin_lat}",
                "destination": f"{dest_lng},{dest_lat}",
                "extensions": "all"
            }
            
            response = await client.get(self.amap_walking_route_url, params=params)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "1" and data.get("route"):
                    route = data["route"]
                    paths = route.get("paths", [])
                    if paths:
                        path = paths[0]
                        distance = int(path.get("distance", 0))  # 米
                        duration = int(path.get("duration", 0))  # 秒
                        
                        return {
                            "mode": "步行",
                            "distance": f"{distance / 1000:.2f}公里",
                            "distance_meters": distance,
                            "duration": f"{duration // 60}分钟",
                            "duration_minutes": duration // 60,
                            "cost": 0
                        }
        except Exception as e:
            print(f"获取步行路线失败: {e}")
        return None
    
    def _calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """计算两点间距离（公里）"""
        from math import radians, cos, sin, asin, sqrt
        
        # 将十进制度数转化为弧度
        lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
        
        # haversine公式
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # 地球平均半径，单位为公里
        return c * r
    
    async def _get_simulated_route_info(self, origin: str, destination: str) -> Dict[str, Any]:
        """获取模拟路线信息"""
        await asyncio.sleep(0.3)
        
        routes = [
            {
                "mode": "驾车",
                "distance": f"{random.randint(5, 20)}公里",
                "duration": f"{random.randint(15, 45)}分钟",
                "duration_minutes": random.randint(15, 45),
                "toll_cost": random.randint(0, 20)
            },
            {
                "mode": "公共交通",
                "distance": f"{random.randint(5, 25)}公里",
                "duration": f"{random.randint(30, 90)}分钟",
                "duration_minutes": random.randint(30, 90),
                "cost": random.randint(2, 10)
            }
        ]
        
        # 按时间排序
        routes.sort(key=lambda x: x.get("duration_minutes", 9999))
        
        return {
            "origin": origin,
            "destination": destination,
            "routes": routes,
            "recommended": routes[0] if routes else None,
            "comparison_steps": [
                f"模拟数据：从 {origin} 到 {destination}",
                f"✅ 驾车：预计 {routes[0].get('duration', 'N/A')}",
                f"✅ 公共交通：预计 {routes[1].get('duration', 'N/A')}",
                f"🏆 推荐方案：{routes[0].get('mode', '未知')}（最快）"
            ],
            "timestamp": datetime.now().isoformat()
        }
