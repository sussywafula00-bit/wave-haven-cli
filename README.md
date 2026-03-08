# Wave-Haven 技术文档 v2.0

> 多Agent任务编排与知识管理系统

## 系统架构

```
Wave-Haven/
├── 🌊 Wave 浪潮系统 (任务管理)
├── 🏝️ Haven 归藏系统 (知识管理)
├── 📝 DailyNote (每日笔记)
├── 🔔 智能通知
├── 🖥️ Web UI 控制台
└── 🤖 5 Agents 协作网络
```

## 核心功能 (11项)

### 阶段一：基础升级 ✅

| 功能 | 说明 | 命令/路径 |
|------|------|-----------|
| 1. DailyNote V6 | 标准化触发点，自动Tag提取 | `~/.openclaw/workspace_shared/skills/daily-note/agent.py` |
| 2. Wave子任务 | 支持依赖关系，自动进度计算 | `wave-haven wave subtask add/list/done` |
| 3. 智能通知 | 5种规则，静默时段支持 | `~/.openclaw/config/notifications.json` |

### 阶段二：体验增强 ✅

| 功能 | 说明 | 命令/路径 |
|------|------|-----------|
| 4. Web UI | Streamlit控制台 | `~/.openclaw/workspace_shared/skills/wave-haven-web/app.py` |
| 5. TagMemo向量搜索 | TF-IDF + Cosine Similarity | `tagmemo-memory/vector_search.py` |
| 6. 记忆衰减 | 自动归档旧记忆 | `tagmemo-memory/memory_decay.py` |
| 7. Wave-Agent自动绑定 | 智能推荐Agents | `wave-haven-cli/agent_router.py` |

### 阶段三：智能进化 ✅

| 功能 | 说明 | 命令/路径 |
|------|------|-----------|
| 8. 多模态记忆 | 支持图片/音频/PDF | `shared/SYSTEM/multimodal/multimodal_memory.py` |
| 9. 智能摘要/周报 | 自动生成周报 | `wave-haven-cli/weekly_digest.py` |
| 10. Agent协作协议2.0 | 去中心化消息总线 | `wave-haven-cli/collaboration_v2.py` |
| 11. 预测性任务 | 基于模式自动创建 | `wave-haven-cli/predictive_tasks.py` |

## 快速开始

### 1. CLI使用

```bash
# 系统状态
wave-haven status

# 创建Wave
wave-haven wave create "新任务" --agents nova,kiki --priority high

# 管理子任务
wave-haven wave subtask add W260308-XXX "设计API" --assignee kiki
wave-haven wave subtask list W260308-XXX
wave-haven wave subtask done W260308-XXX ST-XXXXXX

# 查看Wave
wave-haven wave list
wave-haven wave show W260308-XXX

# Haven知识
wave-haven haven stats
wave-haven haven recent --days 7
```

### 2. DailyNote

```bash
# 添加任务启动记录
cd ~/.openclaw/workspace_shared/skills/daily-note
python3 agent.py task_start "新任务" WAVE_ID

# 添加里程碑
python3 agent.py milestone "关键突破" WAVE_ID

# 添加任务完成
python3 agent.py task_complete "完成任务" WAVE_ID
```

### 3. Web UI

```bash
cd ~/.openclaw/workspace_shared/skills/wave-haven-web
streamlit run app.py
```

### 4. 智能通知检查

```bash
cd ~/.openclaw/workspace_shared/skills/wave-haven-cli
python3 notification_system.py check
```

### 5. 周报生成

```bash
cd ~/.openclaw/workspace_shared/skills/wave-haven-cli
python3 weekly_digest.py
```

## 系统配置

### 通知配置
`~/.openclaw/config/notifications.json`

```json
{
  "enabled": true,
  "channels": {
    "telegram": {"enabled": true},
    "desktop": {"enabled": true}
  },
  "rules": [
    {"id": "wave_overdue", "enabled": true},
    {"id": "wave_stalled", "enabled": true},
    {"id": "daily_missing", "enabled": true}
  ],
  "quiet_hours": {"enabled": true, "start": "23:00", "end": "08:00"}
}
```

### Agent配置
每个Agent的配置位于：`~/.openclaw/agents/{agent}/config/wave_config.json`

## API参考

### WaveModel V2

```python
from wave_model import WaveManager, Wave, SubTask

# 创建Wave
manager = WaveManager()
wave = manager.create_wave("任务名", agents=["nova"], priority="high")

# 添加子任务
subtask = wave.add_subtask("子任务", assignee="kiki", estimated_hours=2)

# 检查依赖
wave.check_dependencies()
wave.get_blocked_subtasks()

# 完成子任务
subtask.complete()
wave._update_progress_from_subtasks()
manager.update_wave(wave)
```

### AgentRouter

```python
from agent_router import AgentRouter

router = AgentRouter()
result = router.auto_assign("优化数据库查询")
# -> {"agents": ["luna", "kiki"], "confidence": 2.5}
```

### Collaboration Bus

```python
from collaboration_v2 import CollaborationProtocol

protocol = CollaborationProtocol()
protocol.agent_need_memory("coco", "部署脚本")
protocol.agent_task_complete("kiki", "代码优化")
```

## 文件结构

```
~/.openclaw/
├── config/
│   ├── wave-haven.yaml
│   ├── notifications.json
│   └── predictive_patterns.json
├── agents/
│   ├── nova/config/wave_config.json
│   ├── luna/workspace/skills/tagmemo-memory/
│   ├── dreamnova/config/wave_config.json
│   ├── kiki/config/wave_config.json
│   └── coco/config/wave_config.json
├── shared/
│   ├── SYSTEM/
│   │   ├── waves/          # Wave存储
│   │   ├── tagmemo/        # 知识存储
│   │   ├── notes/daily/    # DailyNote
│   │   └── multimodal/     # 多模态文件
│   └── notes/archives/
└── workspace_shared/skills/
    ├── wave-haven-cli/     # CLI工具
    ├── wave-haven-web/     # Web UI
    └── daily-note/         # 日记系统
```

## 开发团队

- **Nova**: 浪潮指挥官，协调所有Agent
- **Luna**: 记忆管理，Haven系统守护者
- **Kiki**: 系统优化，代码重构专家
- **Coco**: 任务执行，自动化脚本
- **DreamNova**: 梦境推演，探索创新

## 版本历史

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| v1.0 | 2026-03-03 | 初始版本，基础Wave/Haven |
| v2.0 | 2026-03-08 | 11项功能全面升级 |

## License

MIT License - OpenClaw Project
