#!/usr/bin/env python3
"""
Agent 协作协议 2.0
去中心化协作
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict

@dataclass
class Message:
    """Agent 间消息"""
    from_agent: str
    to_agent: str
    msg_type: str  # query, notify, broadcast, response
    content: str
    timestamp: str
    msg_id: str
    in_reply_to: Optional[str] = None


class AgentBus:
    """Agent 消息总线"""
    
    def __init__(self):
        self.messages: List[Message] = []
        self.handlers: Dict[str, List[Callable]] = {}
        self.storage = Path.home() / ".openclaw/shared/SYSTEM/agent_bus"
        self.storage.mkdir(parents=True, exist_ok=True)
    
    def register_handler(self, agent: str, handler: Callable):
        """注册消息处理器"""
        if agent not in self.handlers:
            self.handlers[agent] = []
        self.handlers[agent].append(handler)
    
    def send(self, msg: Message) -> bool:
        """发送消息"""
        self.messages.append(msg)
        
        # 保存到存储
        msg_file = self.storage / f"{msg.msg_id}.json"
        json.dump(asdict(msg), open(msg_file, 'w'), indent=2)
        
        # 触发处理器
        if msg.to_agent in self.handlers:
            for handler in self.handlers[msg.to_agent]:
                try:
                    handler(msg)
                except Exception as e:
                    print(f"Handler error: {e}")
        
        return True
    
    def broadcast(self, from_agent: str, content: str, msg_type: str = "broadcast"):
        """广播消息给所有 Agent"""
        msg = Message(
            from_agent=from_agent,
            to_agent="*",
            msg_type=msg_type,
            content=content,
            timestamp=datetime.now().isoformat(),
            msg_id=f"MSG-{datetime.now().strftime('%y%m%d%H%M%S')}"
        )
        return self.send(msg)
    
    def query(self, from_agent: str, to_agent: str, content: str) -> Optional[Message]:
        """同步查询（简化版）"""
        msg = Message(
            from_agent=from_agent,
            to_agent=to_agent,
            msg_type="query",
            content=content,
            timestamp=datetime.now().isoformat(),
            msg_id=f"Q-{datetime.now().strftime('%y%m%d%H%M%S')}"
        )
        self.send(msg)
        return msg
    
    def get_messages_for(self, agent: str, since: Optional[str] = None) -> List[Message]:
        """获取 Agent 的消息"""
        msgs = []
        for m in self.messages:
            if m.to_agent == agent or m.to_agent == "*":
                if since is None or m.timestamp > since:
                    msgs.append(m)
        return msgs


class CollaborationProtocol:
    """协作协议实现"""
    
    def __init__(self):
        self.bus = AgentBus()
        self._setup_handlers()
    
    def _setup_handlers(self):
        """设置默认处理器"""
        # Luna 处理记忆查询
        self.bus.register_handler("luna", self._luna_handler)
        # Nova 处理协调请求
        self.bus.register_handler("nova", self._nova_handler)
    
    def _luna_handler(self, msg: Message):
        """Luna 处理器"""
        if msg.msg_type == "query":
            if "记忆" in msg.content or "知识" in msg.content:
                print(f"[Luna] Processing memory query from {msg.from_agent}: {msg.content}")
    
    def _nova_handler(self, msg: Message):
        """Nova 处理器"""
        if msg.msg_type == "broadcast":
            print(f"[Nova] Received broadcast from {msg.from_agent}: {msg.content}")
    
    def agent_need_memory(self, agent: str, query: str):
        """Agent 需要记忆时直接查询 Luna"""
        return self.bus.query(agent, "luna", f"查询记忆: {query}")
    
    def agent_task_complete(self, agent: str, task: str):
        """Agent 完成任务时广播"""
        return self.bus.broadcast(agent, f"Completed: {task}", "task_complete")


if __name__ == "__main__":
    # 演示
    protocol = CollaborationProtocol()
    
    print("=== Agent 协作协议 2.0 演示 ===\n")
    
    # Coco 需要记忆，直接查询 Luna
    print("1. Coco 查询记忆:")
    protocol.agent_need_memory("coco", "之前的部署脚本")
    
    # Kiki 完成任务，广播给所有人
    print("\n2. Kiki 广播任务完成:")
    protocol.agent_task_complete("kiki", "代码优化")
    
    # 查看消息
    print("\n3. Luna 收到的消息:")
    for m in protocol.bus.get_messages_for("luna"):
        print(f"   From {m.from_agent}: {m.content}")
