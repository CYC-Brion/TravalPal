// TravelPal 前端应用
class TravelPalApp {
    constructor() {
        this.ws = null;
        this.sessionId = this.generateSessionId();
        this.isConnected = false;
        this.messageQueue = [];
        
        this.initializeElements();
        this.setupEventListeners();
        this.setupWebSocket();
        this.updateWelcomeTime();
    }
    
    initializeElements() {
        this.messageInput = document.getElementById('messageInput');
        this.sendButton = document.getElementById('sendButton');
        this.chatMessages = document.getElementById('chatMessages');
        this.charCount = document.getElementById('charCount');
        this.loadingIndicator = document.getElementById('loadingIndicator');
    }
    
    setupEventListeners() {
        // 发送按钮点击事件
        this.sendButton.addEventListener('click', () => this.sendMessage());
        
        // 输入框事件
        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // 字符计数
        this.messageInput.addEventListener('input', () => {
            const count = this.messageInput.value.length;
            this.charCount.textContent = `${count}/1000`;
            
            // 自动调整高度
            this.autoResizeTextarea();
        });
        
        // 禁用发送按钮当输入为空
        this.messageInput.addEventListener('input', () => {
            const hasContent = this.messageInput.value.trim().length > 0;
            this.sendButton.disabled = !hasContent || !this.isConnected;
        });
    }
    
    setupWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/${this.sessionId}`;
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket连接已建立');
            this.isConnected = true;
            this.updateSendButtonState();
            this.processMessageQueue();
        };
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleWebSocketMessage(data);
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket连接已关闭');
            this.isConnected = false;
            this.updateSendButtonState();
            
            // 尝试重连
            setTimeout(() => this.setupWebSocket(), 3000);
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket错误:', error);
            this.showError('连接出现问题，请刷新页面重试');
        };
    }
    
    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'thinking':
                // 确保有助手消息容器
                this.ensureAssistantMessageContainer();
                this.showThinking(data.content);
                break;
            case 'thinking_step':
                // 确保有助手消息容器
                this.ensureAssistantMessageContainer();
                this.showThinkingStep(data.step, data.reasoning);
                break;
            case 'tool_call':
                // 确保有助手消息容器
                this.ensureAssistantMessageContainer();
                this.showToolCall(data.tool_name, data.parameters, data.result);
                break;
            case 'response_start':
                // 开始回复，创建消息容器并隐藏加载提示
                this.hideLoading();
                this.ensureAssistantMessageContainer();
                break;
            case 'response_stream':
                // 流式显示回复内容
                this.showAssistantMessageStream(data.content, false);
                break;
            case 'response':
                // 最终回复完成
                this.showAssistantMessageStream(data.content, true, data.travel_plan);
                this.hideLoading();
                break;
            case 'error':
                this.hideLoading();
                this.showError(data.content);
                break;
        }
    }
    
    ensureAssistantMessageContainer() {
        // 确保有一个助手消息容器用于显示思考过程
        const lastMessage = this.chatMessages.lastElementChild;
        if (!lastMessage || !lastMessage.classList.contains('assistant-message')) {
            const messageElement = this.createMessageElement('assistant', '');
            this.chatMessages.appendChild(messageElement);
        }
    }
    
    sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message || !this.isConnected) return;
        
        // 显示用户消息
        this.showUserMessage(message);
        
        // 清空输入框
        this.messageInput.value = '';
        this.charCount.textContent = '0/1000';
        this.autoResizeTextarea();
        
        // 不显示加载状态，让思考过程实时显示
        // this.showLoading();
        
        // 发送消息
        const messageData = {
            message: message,
            context: {}
        };
        
        if (this.isConnected) {
            this.ws.send(JSON.stringify(messageData));
        } else {
            this.messageQueue.push(messageData);
        }
    }
    
    showUserMessage(message) {
        const messageElement = this.createMessageElement('user', message);
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
    }
    
    showAssistantMessage(message, travelPlan = null) {
        const messageElement = this.createMessageElement('assistant', message);
        
        // 如果有旅行计划，添加特殊样式
        if (travelPlan) {
            messageElement.classList.add('travel-plan-message');
        }
        
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
    }
    
    showAssistantMessageStream(content, isComplete, travelPlan = null) {
        // 查找或创建助手消息容器（专门用于流式回复）
        let messageElement = null;
        let messageTextElement = null;
        
        // 查找最后一个助手消息（流式回复专用）
        const lastMessage = this.chatMessages.lastElementChild;
        if (lastMessage && lastMessage.classList.contains('assistant-message') && 
            lastMessage.hasAttribute('data-streaming')) {
            // 使用现有的流式消息容器
            messageElement = lastMessage;
            messageTextElement = lastMessage.querySelector('.message-text');
        } else {
            // 创建新的助手消息容器（用于流式回复）
            messageElement = this.createMessageElement('assistant', '');
            messageElement.setAttribute('data-streaming', 'true');
            if (travelPlan) {
                messageElement.classList.add('travel-plan-message');
            }
            this.chatMessages.appendChild(messageElement);
            messageTextElement = messageElement.querySelector('.message-text');
        }
        
        // 更新内容（流式显示）
        if (messageTextElement) {
            // 将内容按行分割，保持格式
            const formattedContent = content.split('\n').map(line => {
                if (line.trim() === '') {
                    return '<br>';
                }
                return this.escapeHtml(line);
            }).join('<br>');
            
            messageTextElement.innerHTML = formattedContent;
        }
        
        // 如果完成，移除流式标记
        if (isComplete && messageElement) {
            messageElement.removeAttribute('data-streaming');
        }
        
        // 滚动到底部
        this.scrollToBottom();
    }
    
    showThinking(content) {
        const thinkingElement = document.createElement('div');
        thinkingElement.className = 'thinking-step';
        thinkingElement.innerHTML = `
            <div class="step">🤔 思考中...</div>
            <div class="reasoning">${content}</div>
        `;
        
        // 添加到最后一个消息中
        const lastMessage = this.chatMessages.lastElementChild;
        if (lastMessage && lastMessage.classList.contains('assistant-message')) {
            lastMessage.querySelector('.message-content').appendChild(thinkingElement);
        } else {
            // 创建新的助手消息容器
            const messageElement = this.createMessageElement('assistant', '');
            messageElement.querySelector('.message-content').appendChild(thinkingElement);
            this.chatMessages.appendChild(messageElement);
        }
        
        this.scrollToBottom();
    }
    
    showThinkingStep(step, reasoning) {
        const thinkingElement = document.createElement('div');
        thinkingElement.className = 'thinking-step';
        thinkingElement.innerHTML = `
            <div class="step">${step}</div>
            <div class="reasoning">${reasoning}</div>
        `;
        
        // 添加到最后一个消息中
        const lastMessage = this.chatMessages.lastElementChild;
        if (lastMessage && lastMessage.classList.contains('assistant-message')) {
            lastMessage.querySelector('.message-content').appendChild(thinkingElement);
        }
        
        this.scrollToBottom();
    }
    
    showToolCall(toolName, parameters, result) {
        const toolElement = document.createElement('div');
        toolElement.className = 'tool-call';
        
        // 格式化工具名称
        const toolNameMap = {
            'search_attractions': '🔍 搜索景点',
            'search_nearby_hotels': '🏨 搜索附近酒店',
            'get_weather': '🌤️ 查询天气',
            'get_route_info': '🗺️ 路线规划',
            'geocode_address': '📍 地理编码',
            'search_restaurants': '🍽️ 搜索餐厅',
            'search_nearby_restaurants': '🍽️ 搜索附近美食',
            'search_transportation': '🚗 搜索交通'
        };
        
        const displayName = toolNameMap[toolName] || `🔧 ${toolName}`;
        
        // 格式化参数显示
        let paramsHtml = '';
        if (parameters && Object.keys(parameters).length > 0) {
            paramsHtml = '<div class="tool-section"><div class="tool-section-title">📥 输入参数：</div><pre class="tool-data">';
            for (const [key, value] of Object.entries(parameters)) {
                if (value !== null && value !== undefined) {
                    paramsHtml += `<span class="param-key">${key}:</span> ${this.formatToolValue(value)}\n`;
                }
            }
            paramsHtml += '</pre></div>';
        }
        
        // 格式化返回值显示
        let resultHtml = '';
        if (result) {
            resultHtml = '<div class="tool-section"><div class="tool-section-title">📤 返回结果：</div>';
            
            // 根据不同的工具类型，格式化显示结果
            if (toolName === 'search_attractions' && result.attractions) {
                resultHtml += `<div class="tool-result-summary">找到 ${result.total || result.attractions.length} 个景点</div>`;
                resultHtml += '<div class="tool-result-details"><details><summary>查看详细信息</summary><pre class="tool-data">';
                resultHtml += JSON.stringify(result, null, 2);
                resultHtml += '</pre></details></div>';
            } else if (toolName === 'search_nearby_hotels' && result.hotels) {
                resultHtml += `<div class="tool-result-summary">找到 ${result.total || result.hotels.length} 个附近酒店</div>`;
                resultHtml += '<div class="tool-result-info">';
                result.hotels.forEach((hotel, index) => {
                    resultHtml += `<div class="hotel-item">`;
                    resultHtml += `<strong>${index + 1}. ${hotel.name || '未知酒店'}</strong>`;
                    if (hotel.rating) {
                        resultHtml += ` <span class="rating">⭐${hotel.rating}</span>`;
                    }
                    if (hotel.price) {
                        resultHtml += ` <span class="price">¥${hotel.price}/晚</span>`;
                    }
                    if (hotel.room_type) {
                        resultHtml += ` <span class="room-type">${hotel.room_type}</span>`;
                    }
                    if (hotel.distance) {
                        resultHtml += ` <span class="distance">距离：${hotel.distance}</span>`;
                    }
                    if (hotel.address) {
                        resultHtml += `<div class="address">📍 ${hotel.address}</div>`;
                    }
                    if (hotel.transportation_from_attraction) {
                        const transport = hotel.transportation_from_attraction;
                        if (transport.mode) {
                            resultHtml += `<div class="transportation">🚗 从景点前往：${transport.mode}，距离${transport.distance || 'N/A'}，预计${transport.duration || 'N/A'}</div>`;
                        }
                    }
                    if (hotel.nearby_restaurants && hotel.nearby_restaurants.length > 0) {
                        resultHtml += `<div class="hotel-restaurants">🍽️ 附近美食：`;
                        hotel.nearby_restaurants.slice(0, 2).forEach((restaurant, idx) => {
                            resultHtml += `${idx > 0 ? '、' : ''}${restaurant.name || '未知餐厅'}`;
                            if (restaurant.distance) {
                                resultHtml += `(${restaurant.distance})`;
                            }
                        });
                        resultHtml += `</div>`;
                    }
                    resultHtml += `</div>`;
                });
                resultHtml += '</div>';
                resultHtml += '<div class="tool-result-details"><details><summary>查看完整JSON数据</summary><pre class="tool-data">';
                resultHtml += JSON.stringify(result, null, 2);
                resultHtml += '</pre></details></div>';
            } else if (toolName === 'get_route_info' && result.recommended) {
                const recommended = result.recommended;
                resultHtml += `<div class="tool-result-summary">推荐方案：${recommended.mode || '未知'}</div>`;
                resultHtml += `<div class="tool-result-info">`;
                resultHtml += `距离：${recommended.distance || 'N/A'} | `;
                resultHtml += `预计时间：${recommended.duration || 'N/A'}`;
                if (recommended.cost || recommended.toll_cost) {
                    resultHtml += ` | 费用：${recommended.cost || recommended.toll_cost || 0}元`;
                }
                resultHtml += `</div>`;
                
                // 显示比较过程
                if (result.comparison_steps && result.comparison_steps.length > 0) {
                    resultHtml += '<div class="tool-comparison"><details><summary>查看交通方式比较过程</summary><ul class="comparison-steps">';
                    result.comparison_steps.forEach(step => {
                        resultHtml += `<li>${this.escapeHtml(step)}</li>`;
                    });
                    resultHtml += '</ul></details></div>';
                }
                
                // 显示所有可选方案
                if (result.routes && result.routes.length > 1) {
                    resultHtml += '<div class="tool-routes"><details><summary>查看所有可选方案</summary><ul class="route-list">';
                    result.routes.forEach((route, index) => {
                        resultHtml += `<li>${index + 1}. ${route.mode}：距离 ${route.distance || 'N/A'}，预计 ${route.duration || 'N/A'}</li>`;
                    });
                    resultHtml += '</ul></details></div>';
                }
                
                resultHtml += '<div class="tool-result-details"><details><summary>查看完整JSON数据</summary><pre class="tool-data">';
                resultHtml += JSON.stringify(result, null, 2);
                resultHtml += '</pre></details></div>';
            } else if (toolName === 'get_weather' && result.weather) {
                resultHtml += '<div class="tool-result-summary">天气信息获取成功</div>';
                resultHtml += '<div class="tool-result-details"><details><summary>查看详细信息</summary><pre class="tool-data">';
                resultHtml += this.escapeHtml(result.weather);
                resultHtml += '</pre></details></div>';
            } else if (toolName === 'search_nearby_restaurants' && result.restaurants) {
                resultHtml += `<div class="tool-result-summary">找到 ${result.total || result.restaurants.length} 个附近美食</div>`;
                resultHtml += '<div class="tool-result-info">';
                result.restaurants.forEach((restaurant, index) => {
                    resultHtml += `<div class="restaurant-item">`;
                    resultHtml += `<strong>${index + 1}. ${restaurant.name || '未知餐厅'}</strong>`;
                    if (restaurant.distance) {
                        resultHtml += ` <span class="distance">距离：${restaurant.distance}</span>`;
                    }
                    if (restaurant.rating) {
                        resultHtml += ` <span class="rating">⭐${restaurant.rating}</span>`;
                    }
                    if (restaurant.price_range) {
                        resultHtml += ` <span class="price">${restaurant.price_range}</span>`;
                    }
                    if (restaurant.specialties && restaurant.specialties.length > 0) {
                        resultHtml += `<div class="specialties">特色：${restaurant.specialties.join(', ')}</div>`;
                    }
                    if (restaurant.address) {
                        resultHtml += `<div class="address">📍 ${restaurant.address}</div>`;
                    }
                    resultHtml += `</div>`;
                });
                resultHtml += '</div>';
                resultHtml += '<div class="tool-result-details"><details><summary>查看完整JSON数据</summary><pre class="tool-data">';
                resultHtml += JSON.stringify(result, null, 2);
                resultHtml += '</pre></details></div>';
            } else {
                // 默认显示JSON格式
                resultHtml += '<div class="tool-result-details"><details><summary>查看详细信息</summary><pre class="tool-data">';
                resultHtml += JSON.stringify(result, null, 2);
                resultHtml += '</pre></details></div>';
            }
            
            resultHtml += '</div>';
        }
        
        toolElement.innerHTML = `
            <div class="tool-header">
                <div class="tool-name">${displayName}</div>
                <div class="tool-timestamp">${new Date().toLocaleTimeString('zh-CN', {hour: '2-digit', minute: '2-digit'})}</div>
            </div>
            ${paramsHtml}
            ${resultHtml}
        `;
        
        // 添加到最后一个消息中
        const lastMessage = this.chatMessages.lastElementChild;
        if (lastMessage && lastMessage.classList.contains('assistant-message')) {
            lastMessage.querySelector('.message-content').appendChild(toolElement);
        } else {
            // 创建新的助手消息容器
            const messageElement = this.createMessageElement('assistant', '');
            messageElement.querySelector('.message-content').appendChild(toolElement);
            this.chatMessages.appendChild(messageElement);
        }
        
        this.scrollToBottom();
    }
    
    formatToolValue(value) {
        if (value === null || value === undefined) {
            return '<span class="null-value">null</span>';
        }
        if (typeof value === 'string') {
            return `<span class="string-value">"${this.escapeHtml(value)}"</span>`;
        }
        if (typeof value === 'number') {
            return `<span class="number-value">${value}</span>`;
        }
        if (typeof value === 'boolean') {
            return `<span class="boolean-value">${value}</span>`;
        }
        if (Array.isArray(value)) {
            return `<span class="array-value">[数组，${value.length}项]</span>`;
        }
        if (typeof value === 'object') {
            return `<span class="object-value">{对象，${Object.keys(value).length}个属性}</span>`;
        }
        return this.escapeHtml(String(value));
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    showLoading() {
        if (this.loadingIndicator) {
            this.loadingIndicator.style.display = 'block';
        }
    }
    
    hideLoading() {
        if (this.loadingIndicator) {
            this.loadingIndicator.style.display = 'none';
        }
    }
    
    showError(message) {
        const errorElement = this.createMessageElement('assistant', `❌ ${message}`);
        errorElement.classList.add('error-message');
        this.chatMessages.appendChild(errorElement);
        this.scrollToBottom();
    }
    
    createMessageElement(type, content) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}-message`;
        
        const timestamp = new Date().toLocaleTimeString('zh-CN', {
            hour: '2-digit',
            minute: '2-digit'
        });
        
        const icon = type === 'user' ? 'fas fa-user' : 'fas fa-robot';
        const name = type === 'user' ? '您' : 'TravelPal';
        
        messageDiv.innerHTML = `
            <div class="message-content">
                <div class="message-header">
                    <i class="${icon}"></i>
                    <span>${name}</span>
                    <span class="timestamp">${timestamp}</span>
                </div>
                <div class="message-text">${this.formatMessage(content)}</div>
            </div>
        `;
        
        return messageDiv;
    }
    
    formatMessage(content) {
        if (!content) return '';
        
        // 简单的Markdown格式化
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>')
            .replace(/🌴|🌊|🏨|🍴|🚗|⛰️|🌤️|💡/g, '<span class="emoji">$&</span>');
    }
    
    autoResizeTextarea() {
        this.messageInput.style.height = 'auto';
        this.messageInput.style.height = Math.min(this.messageInput.scrollHeight, 120) + 'px';
    }
    
    updateSendButtonState() {
        const hasContent = this.messageInput.value.trim().length > 0;
        this.sendButton.disabled = !hasContent || !this.isConnected;
    }
    
    processMessageQueue() {
        while (this.messageQueue.length > 0 && this.isConnected) {
            const message = this.messageQueue.shift();
            this.ws.send(JSON.stringify(message));
        }
    }
    
    scrollToBottom() {
        setTimeout(() => {
            this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        }, 100);
    }
    
    updateWelcomeTime() {
        const welcomeTimeElement = document.getElementById('welcomeTime');
        if (welcomeTimeElement) {
            welcomeTimeElement.textContent = new Date().toLocaleTimeString('zh-CN', {
                hour: '2-digit',
                minute: '2-digit'
            });
        }
    }
    
    generateSessionId() {
        return 'session_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now();
    }
}

// 初始化应用
document.addEventListener('DOMContentLoaded', () => {
    new TravelPalApp();
});
