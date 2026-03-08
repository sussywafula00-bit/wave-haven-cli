#!/usr/bin/env python3
"""
预测性任务创建
基于历史模式自动创建 Wave
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional
from collections import Counter

class PredictiveTasks:
    """预测性任务管理器"""
    
    def __init__(self):
        self.waves_dir = Path.home() / ".openclaw/shared/SYSTEM/waves"
        self.patterns_file = Path.home() / ".openclaw/config/predictive_patterns.json"
        self.patterns = self._load_patterns()
    
    def _load_patterns(self) -> Dict:
        """加载或初始化模式"""
        if self.patterns_file.exists():
            return json.load(open(self.patterns_file))
        
        # 默认模式
        return {
            "weekly_report": {
                "name": "生成周报",
                "pattern": "weekly",
                "day_of_week": 5,  # 周五
                "agents": ["coco"],
                "priority": "medium",
                "enabled": True
            },
            "monthly_review": {
                "name": "月度回顾",
                "pattern": "monthly",
                "day_of_month": 1,
                "agents": ["nova", "luna"],
                "priority": "high",
                "enabled": True
            },
            "system_backup": {
                "name": "系统备份",
                "pattern": "weekly",
                "day_of_week": 0,  # 周日
                "agents": ["coco"],
                "priority": "high",
                "enabled": True
            }
        }
    
    def _save_patterns(self):
        """保存模式"""
        self.patterns_file.parent.mkdir(parents=True, exist_ok=True)
        json.dump(self.patterns, open(self.patterns_file, 'w'), indent=2)
    
    def analyze_history(self, days: int = 30) -> List[Dict]:
        """分析历史任务，发现模式"""
        patterns = []
        
        if not self.waves_dir.exists():
            return patterns
        
        # 按星期几分组
        weekday_waves = {i: [] for i in range(7)}
        
        cutoff = datetime.now() - timedelta(days=days)
        
        for f in self.waves_dir.glob("*.json"):
            try:
                data = json.load(open(f))
                created = data.get("created_at")
                if created:
                    dt = datetime.fromisoformat(created)
                    if dt > cutoff:
                        weekday_waves[dt.weekday()].append(data.get("name", ""))
            except:
                continue
        
        # 找出重复模式
        for weekday, names in weekday_waves.items():
            if len(names) >= 2:  # 至少2次
                # 简单匹配：找共同关键词
                words = []
                for n in names:
                    words.extend(n.split())
                
                common = Counter(words).most_common(1)
                if common and common[0][1] >= 2:
                    patterns.append({
                        "weekday": weekday,
                        "keyword": common[0][0],
                        "count": len(names)
                    })
        
        return patterns
    
    def check_and_create(self) -> List[Dict]:
        """检查并创建预测任务"""
        created = []
        now = datetime.now()
        
        sys.path.insert(0, str(Path(__file__).parent))
        from wave_model import WaveManager
        
        wave_manager = WaveManager()
        
        for pattern_id, pattern in self.patterns.items():
            if not pattern.get("enabled", True):
                continue
            
            should_create = False
            
            if pattern["pattern"] == "weekly":
                if now.weekday() == pattern["day_of_week"]:
                    should_create = True
            
            elif pattern["pattern"] == "monthly":
                if now.day == pattern["day_of_month"]:
                    should_create = True
            
            if should_create:
                # 检查是否已存在今天的
                today_waves = [
                    w for w in wave_manager.list_waves()
                    if w.name == pattern["name"] and w.created_at.date() == now.date()
                ]
                
                if not today_waves:
                    wave = wave_manager.create_wave(
                        name=pattern["name"],
                        agents=pattern["agents"],
                        priority=pattern["priority"]
                    )
                    created.append({
                        "pattern": pattern_id,
                        "wave_id": wave.id,
                        "name": wave.name
                    })
        
        return created


if __name__ == "__main__":
    import sys
    
    pt = PredictiveTasks()
    
    if len(sys.argv) > 1 and sys.argv[1] == "analyze":
        patterns = pt.analyze_history()
        print(f"发现 {len(patterns)} 个模式:")
        for p in patterns:
            print(f"  星期{p['weekday']}: {p['keyword']} ({p['count']}次)")
    
    else:
        created = pt.check_and_create()
        if created:
            print(f"自动创建了 {len(created)} 个任务:")
            for c in created:
                print(f"  - {c['name']} ({c['wave_id']})")
        else:
            print("没有需要创建的任务")
