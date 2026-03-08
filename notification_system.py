#!/usr/bin/env python3
"""
Wave-Haven 智能通知系统
Version: 1.0.0

功能：
1. Wave逾期提醒
2. Wave停滞检测
3. DailyNote缺失提醒
4. 高优先级任务通知
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any
import subprocess

# 配置路径
CONFIG_PATH = Path.home() / ".openclaw/config/notifications.json"
WAVES_DIR = Path.home() / ".openclaw/shared/SYSTEM/waves"
NOTES_DIR = Path.home() / ".openclaw/shared/notes/daily"

# 默认配置
DEFAULT_CONFIG = {
    "version": "1.0",
    "enabled": True,
    "channels": {
        "telegram": {
            "enabled": True,
            "bot_token": "${TELEGRAM_BOT_TOKEN}",
            "chat_id": "${TELEGRAM_CHAT_ID}"
        },
        "desktop": {
            "enabled": True,
            "sound": True
        }
    },
    "rules": [
        {
            "id": "wave_overdue",
            "name": "Wave逾期提醒",
            "enabled": True,
            "trigger": "wave_overdue",
            "delay_minutes": 30,
            "message_template": "⏰ Wave {wave_name} 已逾期！",
            "priority": "high"
        },
        {
            "id": "wave_stalled",
            "name": "Wave停滞检测",
            "enabled": True,
            "trigger": "wave_stalled",
            "condition": {"no_progress_hours": 24},
            "message_template": "🐌 Wave {wave_name} 已24小时无进展",
            "priority": "medium"
        },
        {
            "id": "daily_missing",
            "name": "DailyNote缺失提醒",
            "enabled": True,
            "trigger": "daily_missing",
            "schedule": "20:00",
            "message_template": "📝 今日DailyNote尚未创建",
            "priority": "low"
        },
        {
            "id": "high_priority",
            "name": "高优先级任务",
            "enabled": True,
            "trigger": "high_priority",
            "condition": {"priority": "urgent"},
            "message_template": "🚨 紧急任务: {wave_name}",
            "priority": "urgent"
        },
        {
            "id": "subtask_blocked",
            "name": "子任务阻塞",
            "enabled": True,
            "trigger": "subtask_blocked",
            "message_template": "⛔ Wave {wave_name} 有子任务被阻塞",
            "priority": "medium"
        }
    ],
    "quiet_hours": {
        "enabled": True,
        "start": "23:00",
        "end": "08:00"
    }
}


class NotificationSystem:
    """智能通知系统"""
    
    def __init__(self):
        self.config = self._load_config()
        self.check_log = Path.home() / ".openclaw/shared/SYSTEM/notifications_check.json"
    
    def _load_config(self) -> Dict:
        """加载配置"""
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH) as f:
                return json.load(f)
        return DEFAULT_CONFIG
    
    def _save_config(self):
        """保存配置"""
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, 'w') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
    
    def init_config(self):
        """初始化配置"""
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._save_config()
        return {"status": "success", "path": str(CONFIG_PATH)}
    
    def _is_quiet_hours(self) -> bool:
        """检查是否在静默时段"""
        if not self.config.get("quiet_hours", {}).get("enabled", False):
            return False
        
        now = datetime.now()
        start_str = self.config["quiet_hours"]["start"]
        end_str = self.config["quiet_hours"]["end"]
        
        start = datetime.strptime(start_str, "%H:%M").replace(
            year=now.year, month=now.month, day=now.day
        )
        end = datetime.strptime(end_str, "%H:%M").replace(
            year=now.year, month=now.month, day=now.day
        )
        
        if end < start:  # 跨天
            end += timedelta(days=1)
        
        return start <= now <= end
    
    def _load_waves(self) -> List[Dict]:
        """加载所有Wave"""
        waves = []
        if not WAVES_DIR.exists():
            return waves
        
        for wave_file in WAVES_DIR.glob("*.json"):
            try:
                with open(wave_file) as f:
                    waves.append(json.load(f))
            except:
                continue
        return waves
    
    def _load_check_log(self) -> Dict:
        """加载检查日志"""
        if self.check_log.exists():
            with open(self.check_log) as f:
                return json.load(f)
        return {}
    
    def _save_check_log(self, log: Dict):
        """保存检查日志"""
        self.check_log.parent.mkdir(parents=True, exist_ok=True)
        with open(self.check_log, 'w') as f:
            json.dump(log, f, indent=2)
    
    def check_wave_overdue(self) -> List[Dict]:
        """检查逾期Wave"""
        alerts = []
        waves = self._load_waves()
        check_log = self._load_check_log()
        now = datetime.now()
        
        for wave in waves:
            if wave.get("status") not in ["pending", "running"]:
                continue
            
            deadline_str = wave.get("deadline")
            if not deadline_str:
                continue
            
            deadline = datetime.fromisoformat(deadline_str)
            if now > deadline:
                # 检查是否已经通知过
                wave_id = wave["id"]
                last_notified = check_log.get(f"overdue_{wave_id}")
                
                if last_notified:
                    last_time = datetime.fromisoformat(last_notified)
                    # 30分钟内不再重复提醒
                    if now - last_time < timedelta(minutes=30):
                        continue
                
                alerts.append({
                    "type": "wave_overdue",
                    "wave_id": wave_id,
                    "wave_name": wave["name"],
                    "message": f"⏰ Wave {wave['name']} 已逾期！",
                    "priority": "high"
                })
                
                check_log[f"overdue_{wave_id}"] = now.isoformat()
        
        self._save_check_log(check_log)
        return alerts
    
    def check_wave_stalled(self) -> List[Dict]:
        """检查停滞的Wave"""
        alerts = []
        waves = self._load_waves()
        check_log = self._load_check_log()
        now = datetime.now()
        
        for wave in waves:
            if wave.get("status") != "running":
                continue
            
            # 获取最后事件时间
            events = wave.get("events", [])
            if not events:
                continue
            
            last_event = events[-1]
            last_time = datetime.fromisoformat(last_event["timestamp"])
            
            # 24小时无进展
            if now - last_time > timedelta(hours=24):
                wave_id = wave["id"]
                last_notified = check_log.get(f"stalled_{wave_id}")
                
                if last_notified:
                    notified_time = datetime.fromisoformat(last_notified)
                    if now - notified_time < timedelta(hours=24):
                        continue
                
                alerts.append({
                    "type": "wave_stalled",
                    "wave_id": wave_id,
                    "wave_name": wave["name"],
                    "message": f"🐌 Wave {wave['name']} 已24小时无进展",
                    "priority": "medium"
                })
                
                check_log[f"stalled_{wave_id}"] = now.isoformat()
        
        self._save_check_log(check_log)
        return alerts
    
    def check_daily_note(self) -> List[Dict]:
        """检查DailyNote"""
        alerts = []
        now = datetime.now()
        
        # 晚上8点检查
        if now.hour != 20:
            return alerts
        
        today_file = NOTES_DIR / f"{now.strftime('%Y-%m-%d')}.md"
        check_log = self._load_check_log()
        
        if not today_file.exists():
            last_notified = check_log.get("daily_missing")
            if last_notified == now.strftime("%Y-%m-%d"):
                return alerts
            
            alerts.append({
                "type": "daily_missing",
                "message": "📝 今日DailyNote尚未创建",
                "priority": "low"
            })
            
            check_log["daily_missing"] = now.strftime("%Y-%m-%d")
            self._save_check_log(check_log)
        
        return alerts
    
    def check_high_priority(self) -> List[Dict]:
        """检查高优先级任务"""
        alerts = []
        waves = self._load_waves()
        check_log = self._load_check_log()
        now = datetime.now()
        
        for wave in waves:
            if wave.get("priority") == "urgent" and wave.get("status") in ["pending", "running"]:
                wave_id = wave["id"]
                last_notified = check_log.get(f"urgent_{wave_id}")
                
                if last_notified:
                    last_time = datetime.fromisoformat(last_notified)
                    if now - last_time < timedelta(hours=2):
                        continue
                
                alerts.append({
                    "type": "high_priority",
                    "wave_id": wave_id,
                    "wave_name": wave["name"],
                    "message": f"🚨 紧急任务: {wave['name']}",
                    "priority": "urgent"
                })
                
                check_log[f"urgent_{wave_id}"] = now.isoformat()
        
        self._save_check_log(check_log)
        return alerts
    
    def check_subtask_blocked(self) -> List[Dict]:
        """检查阻塞的子任务"""
        alerts = []
        waves = self._load_waves()
        check_log = self._load_check_log()
        now = datetime.now()
        
        for wave in waves:
            if wave.get("status") not in ["pending", "running"]:
                continue
            
            subtasks = wave.get("subtasks", [])
            blocked = [st for st in subtasks if st.get("status") == "blocked"]
            
            if blocked:
                wave_id = wave["id"]
                last_notified = check_log.get(f"blocked_{wave_id}")
                
                if last_notified:
                    last_time = datetime.fromisoformat(last_notified)
                    if now - last_time < timedelta(hours=4):
                        continue
                
                blocked_titles = ", ".join([st["title"] for st in blocked[:3]])
                alerts.append({
                    "type": "subtask_blocked",
                    "wave_id": wave_id,
                    "wave_name": wave["name"],
                    "message": f"⛔ Wave {wave['name']} 有子任务被阻塞: {blocked_titles}",
                    "priority": "medium"
                })
                
                check_log[f"blocked_{wave_id}"] = now.isoformat()
        
        self._save_check_log(check_log)
        return alerts
    
    def send_notification(self, alert: Dict):
        """发送通知"""
        if self._is_quiet_hours():
            print(f"[静默时段] {alert['message']}")
            return
        
        # 桌面通知
        if self.config.get("channels", {}).get("desktop", {}).get("enabled", False):
            try:
                subprocess.run([
                    "osascript", "-e",
                    f'display notification "{alert["message"]}" with title "Wave-Haven"'
                ], check=False)
            except:
                pass
        
        # 控制台输出
        print(f"[{alert.get('priority', 'info').upper()}] {alert['message']}")
    
    def check_all(self) -> Dict:
        """执行所有检查"""
        if not self.config.get("enabled", True):
            return {"status": "disabled"}
        
        all_alerts = []
        
        all_alerts.extend(self.check_wave_overdue())
        all_alerts.extend(self.check_wave_stalled())
        all_alerts.extend(self.check_daily_note())
        all_alerts.extend(self.check_high_priority())
        all_alerts.extend(self.check_subtask_blocked())
        
        # 发送通知
        for alert in all_alerts:
            self.send_notification(alert)
        
        return {
            "status": "success",
            "checked_at": datetime.now().isoformat(),
            "alerts_count": len(all_alerts),
            "alerts": all_alerts
        }


def main():
    import sys
    
    notifier = NotificationSystem()
    
    if len(sys.argv) < 2:
        # 执行所有检查
        result = notifier.check_all()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    
    command = sys.argv[1]
    
    if command == "init":
        result = notifier.init_config()
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    elif command == "check":
        check_type = sys.argv[2] if len(sys.argv) > 2 else "all"
        
        if check_type == "overdue":
            alerts = notifier.check_wave_overdue()
        elif check_type == "stalled":
            alerts = notifier.check_wave_stalled()
        elif check_type == "daily":
            alerts = notifier.check_daily_note()
        elif check_type == "urgent":
            alerts = notifier.check_high_priority()
        elif check_type == "blocked":
            alerts = notifier.check_subtask_blocked()
        else:
            result = notifier.check_all()
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        
        for alert in alerts:
            notifier.send_notification(alert)
        
        print(json.dumps({"alerts": alerts}, ensure_ascii=False, indent=2))
    
    elif command == "config":
        print(json.dumps(notifier.config, ensure_ascii=False, indent=2))
    
    else:
        print(f"Unknown command: {command}")
        print("Commands: init, check [type], config")


if __name__ == "__main__":
    main()
