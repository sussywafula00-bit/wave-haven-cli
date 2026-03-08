#!/usr/bin/env python3
"""
智能摘要与周报生成
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

class WeeklyDigest:
    """周报生成器"""
    
    def __init__(self):
        self.waves_dir = Path.home() / ".openclaw/shared/SYSTEM/waves"
        self.notes_dir = Path.home() / ".openclaw/shared/notes/daily"
    
    def _load_waves(self, days: int = 7) -> List[Dict]:
        """加载最近完成的 Waves"""
        waves = []
        cutoff = datetime.now() - timedelta(days=days)
        
        if not self.waves_dir.exists():
            return waves
        
        for f in self.waves_dir.glob("*.json"):
            try:
                data = json.load(open(f))
                completed = data.get("completed_at")
                if completed:
                    dt = datetime.fromisoformat(completed)
                    if dt > cutoff:
                        waves.append(data)
            except:
                continue
        
        return sorted(waves, key=lambda x: x.get("completed_at", ""), reverse=True)
    
    def _load_notes(self, days: int = 7) -> List[Path]:
        """加载最近笔记"""
        notes = []
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            note_file = self.notes_dir / f"{date.strftime('%Y-%m-%d')}.md"
            if note_file.exists():
                notes.append(note_file)
        return notes
    
    def generate(self, style: str = "executive") -> Dict:
        """
        生成周报
        
        Args:
            style: "executive" (摘要) 或 "detailed" (详细)
        """
        waves = self._load_waves()
        notes = self._load_notes()
        
        # 统计
        completed_waves = [w for w in waves if w.get("status") == "completed"]
        total_progress = sum(w.get("progress", 0) for w in waves) / len(waves) if waves else 0
        
        # 按 Agent 统计
        agent_tasks = {}
        for w in waves:
            for agent in w.get("agents", []):
                if agent not in agent_tasks:
                    agent_tasks[agent] = []
                agent_tasks[agent].append(w["name"])
        
        # 生成报告
        report = {
            "period": f"{(datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')} ~ {datetime.now().strftime('%Y-%m-%d')}",
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "completed_waves": len(completed_waves),
                "total_waves": len(waves),
                "avg_progress": f"{total_progress:.0f}%",
                "daily_notes": len(notes)
            },
            "highlights": [w["name"] for w in completed_waves[:5]],
            "agent_contributions": agent_tasks,
            "next_week_priorities": []
        }
        
        # 生成文本
        if style == "executive":
            text = self._format_executive(report)
        else:
            text = self._format_detailed(report, waves)
        
        return {
            "report": report,
            "text": text,
            "style": style
        }
    
    def _format_executive(self, report: Dict) -> str:
        """高管摘要格式"""
        s = report["summary"]
        text = f"""# 📊 Weekly Digest ({report['period']})

## Summary
- ✅ Completed Waves: {s['completed_waves']}
- 📊 Total Waves: {s['total_waves']}
- 📈 Avg Progress: {s['avg_progress']}
- 📝 Daily Notes: {s['daily_notes']}

## Highlights
"""
        for h in report["highlights"]:
            text += f"- ✅ {h}\n"
        
        text += "\n## Agent Contributions\n"
        for agent, tasks in report["agent_contributions"].items():
            text += f"- **{agent}**: {len(tasks)} tasks\n"
        
        return text
    
    def _format_detailed(self, report: Dict, waves: List[Dict]) -> str:
        """详细格式"""
        text = self._format_executive(report)
        text += "\n## Completed Waves\n"
        
        for w in waves:
            if w.get("status") == "completed":
                text += f"\n### ✅ {w['name']}\n"
                text += f"- Agents: {', '.join(w.get('agents', []))}\n"
                text += f"- Completed: {w.get('completed_at', 'N/A')[:10]}\n"
        
        return text


if __name__ == "__main__":
    digest = WeeklyDigest()
    
    # 生成两种格式的周报
    for style in ["executive", "detailed"]:
        result = digest.generate(style=style)
        print(f"\n{'='*60}")
        print(f"Style: {style}")
        print(f"{'='*60}")
        print(result["text"])
