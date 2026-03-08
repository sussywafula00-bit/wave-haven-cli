#!/usr/bin/env python3
"""
Wave Model V2.0 - 增强版
新增功能：
1. 子任务支持 (SubTask)
2. 依赖关系 (Dependencies)
3. 自动化规则 (Auto Rules)
Version: 2.0.0
"""

import json
import uuid
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional, Any, Set

class WaveStatus(Enum):
    """Wave状态"""
    PENDING = "pending"      # 🟡 待处理
    RUNNING = "running"      # 🟢 进行中
    COMPLETED = "completed"  # ✅ 已完成
    FAILED = "failed"        # 🔴 失败
    CANCELLED = "cancelled"  # ⚪ 已取消
    BLOCKED = "blocked"      # ⛔ 被阻塞 (新增)

class WavePriority(Enum):
    """Wave优先级"""
    LOW = "low"      # 🔵 低
    MEDIUM = "medium"  # 🟢 中
    HIGH = "high"    # 🟠 高
    URGENT = "urgent"  # 🔴 紧急

class SubTaskStatus(Enum):
    """子任务状态"""
    TODO = "todo"           # ⬜ 待办
    IN_PROGRESS = "in_progress"  # 🟡 进行中
    DONE = "done"           # ✅ 已完成
    BLOCKED = "blocked"     # ⛔ 被阻塞

class SubTask:
    """子任务模型"""
    
    def __init__(
        self,
        title: str,
        description: str = "",
        assignee: str = None,
        estimated_hours: float = None,
        dependencies: List[str] = None
    ):
        self.id = f"ST-{uuid.uuid4().hex[:6].upper()}"
        self.title = title
        self.description = description
        self.assignee = assignee
        self.status = SubTaskStatus.TODO
        self.estimated_hours = estimated_hours
        self.dependencies = dependencies or []  # 依赖的其他子任务ID
        
        # 时间戳
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
        
        # 实际耗时
        self.actual_hours = 0.0
    
    def start(self):
        """开始子任务"""
        if self.status == SubTaskStatus.TODO:
            self.status = SubTaskStatus.IN_PROGRESS
            self.started_at = datetime.now()
    
    def complete(self):
        """完成子任务"""
        self.status = SubTaskStatus.DONE
        self.completed_at = datetime.now()
        if self.started_at:
            duration = self.completed_at - self.started_at
            self.actual_hours = duration.total_seconds() / 3600
    
    def block(self, reason: str = ""):
        """阻塞子任务"""
        self.status = SubTaskStatus.BLOCKED
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "assignee": self.assignee,
            "status": self.status.value,
            "estimated_hours": self.estimated_hours,
            "actual_hours": self.actual_hours,
            "dependencies": self.dependencies,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SubTask':
        st = cls.__new__(cls)
        st.id = data.get("id", "")
        st.title = data.get("title", "")
        st.description = data.get("description", "")
        st.assignee = data.get("assignee")
        st.status = SubTaskStatus(data.get("status", "todo"))
        st.estimated_hours = data.get("estimated_hours")
        st.actual_hours = data.get("actual_hours", 0.0)
        st.dependencies = data.get("dependencies", [])
        st.created_at = datetime.fromisoformat(data["created_at"])
        st.started_at = datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None
        st.completed_at = datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None
        return st
    
    def __str__(self) -> str:
        icons = {
            SubTaskStatus.TODO: "⬜",
            SubTaskStatus.IN_PROGRESS: "🟡",
            SubTaskStatus.DONE: "✅",
            SubTaskStatus.BLOCKED: "⛔"
        }
        return f"{icons.get(self.status, '❓')} {self.title}"


class Wave:
    """Wave任务模型 V2"""
    
    def __init__(
        self,
        name: str,
        description: str = "",
        agents: List[str] = None,
        priority: WavePriority = WavePriority.MEDIUM,
        deadline: Optional[datetime] = None,
        dependencies: List[str] = None,  # 依赖的其他Wave ID
        metadata: Dict[str, Any] = None
    ):
        self.id = self._generate_id()
        self.name = name
        self.description = description
        self.agents = agents or []
        self.priority = priority
        self.status = WaveStatus.PENDING
        self.progress = 0.0  # 0-100
        self.deadline = deadline
        self.dependencies = dependencies or []  # Wave 依赖
        self.metadata = metadata or {}
        
        # 子任务列表
        self.subtasks: List[SubTask] = []
        
        # 时间戳
        self.created_at = datetime.now()
        self.started_at = None
        self.completed_at = None
        
        # 事件日志
        self.events = []
        self._add_event("Wave created", "system")
        
        # 自动化规则触发记录
        self.auto_rules_triggered = []
    
    def _generate_id(self) -> str:
        """生成Wave ID"""
        return f"W{datetime.now().strftime('%y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
    
    def _add_event(self, message: str, agent: str = "system"):
        """添加事件日志"""
        self.events.append({
            "timestamp": datetime.now().isoformat(),
            "agent": agent,
            "message": message
        })
    
    # ========== 子任务管理 ==========
    
    def add_subtask(
        self,
        title: str,
        description: str = "",
        assignee: str = None,
        estimated_hours: float = None,
        dependencies: List[str] = None
    ) -> SubTask:
        """添加子任务"""
        subtask = SubTask(
            title=title,
            description=description,
            assignee=assignee,
            estimated_hours=estimated_hours,
            dependencies=dependencies
        )
        self.subtasks.append(subtask)
        self._add_event(f"Subtask added: {title}", "system")
        self._update_progress_from_subtasks()
        return subtask
    
    def get_subtask(self, subtask_id: str) -> Optional[SubTask]:
        """获取子任务"""
        for st in self.subtasks:
            if st.id == subtask_id:
                return st
        return None
    
    def _update_progress_from_subtasks(self):
        """根据子任务更新进度"""
        if not self.subtasks:
            return
        
        completed = sum(1 for st in self.subtasks if st.status == SubTaskStatus.DONE)
        total = len(self.subtasks)
        self.progress = (completed / total) * 100
        
        # 自动状态流转
        if self.progress > 0 and self.status == WaveStatus.PENDING:
            self.start()
        if self.progress == 100 and self.status == WaveStatus.RUNNING:
            pass  # 不自动完成，等待显式调用
    
    def check_dependencies(self) -> bool:
        """检查依赖是否满足"""
        # 检查子任务依赖
        for st in self.subtasks:
            if st.dependencies:
                for dep_id in st.dependencies:
                    dep_st = self.get_subtask(dep_id)
                    if dep_st and dep_st.status != SubTaskStatus.DONE:
                        return False
        return True
    
    def get_blocked_subtasks(self) -> List[SubTask]:
        """获取被阻塞的子任务"""
        blocked = []
        for st in self.subtasks:
            if st.dependencies:
                is_blocked = False
                for dep_id in st.dependencies:
                    dep_st = self.get_subtask(dep_id)
                    if dep_st and dep_st.status != SubTaskStatus.DONE:
                        is_blocked = True
                        break
                if is_blocked and st.status != SubTaskStatus.DONE:
                    st.block()
                    blocked.append(st)
        return blocked
    
    # ========== Wave 生命周期 ==========
    
    def start(self):
        """开始Wave"""
        if self.status == WaveStatus.PENDING:
            self.status = WaveStatus.RUNNING
            self.started_at = datetime.now()
            self._add_event("Wave started")
    
    def update_progress(self, progress: float, agent: str = "system"):
        """更新进度"""
        self.progress = max(0.0, min(100.0, progress))
        if self.progress > 0 and self.status == WaveStatus.PENDING:
            self.start()
        self._add_event(f"Progress updated to {progress}%", agent)
    
    def complete(self, success: bool = True):
        """完成Wave"""
        if success:
            self.status = WaveStatus.COMPLETED
            self.progress = 100.0
            # 自动完成所有子任务
            for st in self.subtasks:
                if st.status != SubTaskStatus.DONE:
                    st.complete()
        else:
            self.status = WaveStatus.FAILED
        self.completed_at = datetime.now()
        self._add_event(f"Wave {'completed' if success else 'failed'}")
    
    def cancel(self):
        """取消Wave"""
        if self.status in [WaveStatus.PENDING, WaveStatus.RUNNING]:
            self.status = WaveStatus.CANCELLED
            self.completed_at = datetime.now()
            self._add_event("Wave cancelled")
    
    # ========== 序列化 ==========
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "agents": self.agents,
            "priority": self.priority.value,
            "status": self.status.value,
            "progress": self.progress,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "dependencies": self.dependencies,
            "subtasks": [st.to_dict() for st in self.subtasks],
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "events": self.events,
            "auto_rules_triggered": self.auto_rules_triggered
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Wave':
        """从字典创建"""
        wave = cls.__new__(cls)
        wave.id = data.get("id", "")
        wave.name = data.get("name", "")
        wave.description = data.get("description", "")
        wave.agents = data.get("agents", [])
        wave.priority = WavePriority(data.get("priority", "medium"))
        wave.status = WaveStatus(data.get("status", "pending"))
        wave.progress = data.get("progress", 0.0)
        wave.dependencies = data.get("dependencies", [])
        wave.metadata = data.get("metadata", {})
        wave.events = data.get("events", [])
        wave.auto_rules_triggered = data.get("auto_rules_triggered", [])
        
        # 解析子任务
        wave.subtasks = [SubTask.from_dict(st) for st in data.get("subtasks", [])]
        
        # 解析时间
        if data.get("deadline"):
            wave.deadline = datetime.fromisoformat(data["deadline"])
        else:
            wave.deadline = None
        
        wave.created_at = datetime.fromisoformat(data["created_at"])
        wave.started_at = datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None
        wave.completed_at = datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None
        
        return wave
    
    def get_status_icon(self) -> str:
        """获取状态图标"""
        icons = {
            WaveStatus.PENDING: "🟡",
            WaveStatus.RUNNING: "🔵",
            WaveStatus.COMPLETED: "✅",
            WaveStatus.FAILED: "🔴",
            WaveStatus.CANCELLED: "⚪",
            WaveStatus.BLOCKED: "⛔"
        }
        return icons.get(self.status, "❓")
    
    def get_priority_icon(self) -> str:
        """获取优先级图标"""
        icons = {
            WavePriority.LOW: "🔵",
            WavePriority.MEDIUM: "🟢",
            WavePriority.HIGH: "🟠",
            WavePriority.URGENT: "🔴"
        }
        return icons.get(self.priority, "⚪")
    
    def is_overdue(self) -> bool:
        """检查是否逾期"""
        if self.deadline and self.status in [WaveStatus.PENDING, WaveStatus.RUNNING]:
            return datetime.now() > self.deadline
        return False
    
    def get_duration(self) -> Optional[timedelta]:
        """获取持续时间"""
        if self.started_at:
            end = self.completed_at or datetime.now()
            return end - self.started_at
        return None
    
    def get_subtask_summary(self) -> Dict[str, int]:
        """获取子任务统计"""
        return {
            "total": len(self.subtasks),
            "todo": sum(1 for st in self.subtasks if st.status == SubTaskStatus.TODO),
            "in_progress": sum(1 for st in self.subtasks if st.status == SubTaskStatus.IN_PROGRESS),
            "done": sum(1 for st in self.subtasks if st.status == SubTaskStatus.DONE),
            "blocked": sum(1 for st in self.subtasks if st.status == SubTaskStatus.BLOCKED)
        }
    
    def __str__(self) -> str:
        subtask_info = ""
        if self.subtasks:
            summary = self.get_subtask_summary()
            subtask_info = f" [{summary['done']}/{summary['total']}]"
        return f"{self.get_status_icon()} {self.id}: {self.name}{subtask_info} ({self.progress:.0f}%)"


class WaveManager:
    """Wave管理器 V2"""
    
    def __init__(self, storage_dir: Path = None):
        if storage_dir is None:
            storage_dir = Path.home() / ".openclaw/shared/SYSTEM/waves"
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.waves: Dict[str, Wave] = {}
        self._load_waves()
    
    def _get_wave_path(self, wave_id: str) -> Path:
        """获取Wave文件路径"""
        return self.storage_dir / f"{wave_id}.json"
    
    def _load_waves(self):
        """加载所有Wave"""
        for wave_file in self.storage_dir.glob("*.json"):
            try:
                with open(wave_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    wave = Wave.from_dict(data)
                    self.waves[wave.id] = wave
            except Exception as e:
                print(f"Warning: Failed to load {wave_file}: {e}")
    
    def create_wave(
        self,
        name: str,
        description: str = "",
        agents: List[str] = None,
        priority: str = "medium",
        deadline: Optional[datetime] = None,
        dependencies: List[str] = None
    ) -> Wave:
        """创建新Wave"""
        priority_enum = WavePriority(priority.lower())
        wave = Wave(
            name=name,
            description=description,
            agents=agents,
            priority=priority_enum,
            deadline=deadline,
            dependencies=dependencies
        )
        self.waves[wave.id] = wave
        self._save_wave(wave)
        return wave
    
    def get_wave(self, wave_id: str) -> Optional[Wave]:
        """获取Wave"""
        return self.waves.get(wave_id)
    
    def list_waves(
        self,
        status: Optional[WaveStatus] = None,
        agent: Optional[str] = None,
        limit: int = 100
    ) -> List[Wave]:
        """列出Waves"""
        waves = list(self.waves.values())
        
        # 过滤
        if status:
            waves = [w for w in waves if w.status == status]
        if agent:
            waves = [w for w in waves if agent in w.agents]
        
        # 排序：按创建时间倒序
        waves.sort(key=lambda w: w.created_at, reverse=True)
        
        return waves[:limit]
    
    def update_wave(self, wave: Wave):
        """更新Wave"""
        self.waves[wave.id] = wave
        self._save_wave(wave)
    
    def _save_wave(self, wave: Wave):
        """保存Wave到文件"""
        wave_path = self._get_wave_path(wave.id)
        with open(wave_path, 'w', encoding='utf-8') as f:
            json.dump(wave.to_dict(), f, indent=2, ensure_ascii=False)
    
    def delete_wave(self, wave_id: str) -> bool:
        """删除Wave"""
        if wave_id in self.waves:
            wave_path = self._get_wave_path(wave_id)
            if wave_path.exists():
                wave_path.unlink()
            del self.waves[wave_id]
            return True
        return False
    
    def check_dependencies(self, wave_id: str) -> bool:
        """检查Wave依赖是否满足"""
        wave = self.get_wave(wave_id)
        if not wave:
            return False
        
        for dep_id in wave.dependencies:
            dep_wave = self.get_wave(dep_id)
            if not dep_wave or dep_wave.status != WaveStatus.COMPLETED:
                return False
        return True
    
    def get_blocked_waves(self) -> List[Wave]:
        """获取被阻塞的Wave"""
        blocked = []
        for wave in self.waves.values():
            if wave.dependencies and not self.check_dependencies(wave.id):
                blocked.append(wave)
        return blocked
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = {
            "total": len(self.waves),
            "pending": 0,
            "running": 0,
            "completed": 0,
            "failed": 0,
            "cancelled": 0,
            "blocked": 0,
            "with_subtasks": 0,
            "total_subtasks": 0
        }
        for wave in self.waves.values():
            stats[wave.status.value] += 1
            if wave.subtasks:
                stats["with_subtasks"] += 1
                stats["total_subtasks"] += len(wave.subtasks)
        return stats


# ========== 自动化规则 ==========

class AutoRule:
    """自动化规则"""
    
    TRIGGERS = {
        "wave_overdue": "Wave逾期",
        "wave_stalled": "Wave停滞",
        "subtask_blocked": "子任务阻塞",
        "high_priority": "高优先级",
        "daily_missing": "DailyNote缺失"
    }
    
    def __init__(self, trigger: str, condition: Dict, action: str, delay: int = 0):
        self.trigger = trigger
        self.condition = condition
        self.action = action
        self.delay = delay  # 延迟分钟数
        self.id = f"RULE-{uuid.uuid4().hex[:6]}"
        self.enabled = True
    
    def check(self, context: Dict) -> bool:
        """检查规则是否触发"""
        if not self.enabled:
            return False
        # 具体检查逻辑...
        return True


if __name__ == "__main__":
    # 测试
    manager = WaveManager()
    
    # 创建测试Wave带子任务
    wave = manager.create_wave(
        name="开发新功能",
        description="包含子任务的测试",
        agents=["nova", "kiki"],
        priority="high"
    )
    
    # 添加子任务
    st1 = wave.add_subtask("设计API", assignee="nova", estimated_hours=2)
    st2 = wave.add_subtask("实现代码", assignee="kiki", estimated_hours=4, dependencies=[st1.id])
    st3 = wave.add_subtask("编写测试", assignee="kiki", estimated_hours=2)
    
    print(f"Created: {wave}")
    print(f"Subtasks: {wave.get_subtask_summary()}")
    
    # 完成第一个子任务
    st1.complete()
    wave._update_progress_from_subtasks()
    manager.update_wave(wave)
    
    print(f"After ST1 complete: {wave}")
    print(f"Subtasks: {wave.get_subtask_summary()}")
    
    # 列出所有
    print("\nAll waves:")
    for w in manager.list_waves():
        print(f"  {w}")
    
    print(f"\nStats: {manager.get_stats()}")
