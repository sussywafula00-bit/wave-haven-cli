#!/usr/bin/env python3
"""
AI Wave Planner - 智能任务拆解
Version: 1.0.0
使用 Kimi API 将自然语言目标自动拆解为 Waves 和子任务
"""

import json
import os
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import sys

# 添加 wave_model 路径
sys.path.insert(0, str(Path(__file__).parent))
from wave_model import WaveManager, Wave, SubTask, WavePriority

class AIWavePlanner:
    """AI Wave 规划器"""
    
    def __init__(self):
        self.wave_manager = WaveManager()
        self.api_key = os.getenv("KIMI_API_KEY", "")
        self.api_base = os.getenv("KIMI_API_BASE", "https://api.moonshot.cn/v1")
    
    def _call_llm(self, prompt: str) -> str:
        """调用 Kimi API"""
        try:
            import openai
            
            client = openai.OpenAI(
                api_key=self.api_key,
                base_url=self.api_base
            )
            
            response = client.chat.completions.create(
                model="kimi-k2-5",
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的项目管理助手，擅长将目标拆解为可执行的任务。输出必须是合法的JSON格式。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            return response.choices[0].message.content
        except Exception as e:
            # API 失败时使用备用方案
            print(f"⚠️ API调用失败，使用备用规划器: {e}")
            return self._fallback_plan(prompt)
    
    def _fallback_plan(self, goal: str) -> str:
        """备用规划器（无需API）"""
        # 基于关键词的模板匹配
        templates = {
            "开发": {
                "name": goal,
                "description": f"开发任务: {goal}",
                "priority": "high",
                "subtasks": [
                    {"title": "需求分析", "assignee": "nova", "estimated_hours": 2},
                    {"title": "技术方案设计", "assignee": "kiki", "estimated_hours": 3},
                    {"title": "核心功能开发", "assignee": "kiki", "estimated_hours": 8},
                    {"title": "代码审查", "assignee": "nova", "estimated_hours": 2},
                    {"title": "测试验证", "assignee": "coco", "estimated_hours": 4},
                    {"title": "部署上线", "assignee": "coco", "estimated_hours": 2}
                ]
            },
            "设计": {
                "name": goal,
                "description": f"设计任务: {goal}",
                "priority": "medium",
                "subtasks": [
                    {"title": "需求调研", "assignee": "luna", "estimated_hours": 3},
                    {"title": "概念设计", "assignee": "dreamnova", "estimated_hours": 4},
                    {"title": "详细设计", "assignee": "nova", "estimated_hours": 6},
                    {"title": "设计评审", "assignee": "kiki", "estimated_hours": 2}
                ]
            },
            "研究": {
                "name": goal,
                "description": f"研究任务: {goal}",
                "priority": "medium",
                "subtasks": [
                    {"title": "文献调研", "assignee": "luna", "estimated_hours": 4},
                    {"title": "方案探索", "assignee": "dreamnova", "estimated_hours": 6},
                    {"title": "可行性分析", "assignee": "kiki", "estimated_hours": 3},
                    {"title": "研究报告", "assignee": "nova", "estimated_hours": 4}
                ]
            },
            "文档": {
                "name": goal,
                "description": f"文档任务: {goal}",
                "priority": "low",
                "subtasks": [
                    {"title": "资料收集", "assignee": "luna", "estimated_hours": 2},
                    {"title": "文档撰写", "assignee": "coco", "estimated_hours": 4},
                    {"title": "校对审核", "assignee": "nova", "estimated_hours": 2}
                ]
            }
        }
        
        # 匹配关键词
        for keyword, template in templates.items():
            if keyword in goal:
                return json.dumps(template, ensure_ascii=False)
        
        # 默认模板
        default = {
            "name": goal,
            "description": f"任务: {goal}",
            "priority": "medium",
            "subtasks": [
                {"title": "任务分析", "assignee": "nova", "estimated_hours": 2},
                {"title": "方案设计", "assignee": "kiki", "estimated_hours": 3},
                {"title": "执行实施", "assignee": "coco", "estimated_hours": 6},
                {"title": "验收总结", "assignee": "nova", "estimated_hours": 2}
            ]
        }
        return json.dumps(default, ensure_ascii=False)
    
    def plan(self, goal: str, use_ai: bool = True) -> Dict:
        """
        将目标拆解为 Wave
        
        Args:
            goal: 用户输入的目标描述
            use_ai: 是否使用AI（否则使用模板）
        
        Returns:
            {
                "success": bool,
                "wave": Wave object (if success),
                "subtasks": list of SubTask,
                "summary": str,
                "estimated_hours": float
            }
        """
        print(f"🤖 AI规划: {goal}")
        
        if use_ai and self.api_key:
            prompt = f"""请将以下目标拆解为项目管理任务，返回JSON格式:

目标: {goal}
可用Agents: nova(协调者), luna(记忆管理), kiki(优化者), coco(执行者), dreamnova(探索者)

请返回以下JSON结构:
{{
    "name": "主任务名称",
    "description": "任务描述",
    "priority": "high/medium/low",
    "agents": ["推荐的Agents列表"],
    "subtasks": [
        {{
            "title": "子任务名称",
            "assignee": "分配的Agent",
            "estimated_hours": 预计小时数(数字),
            "dependencies": [] // 依赖的子任务索引
        }}
    ],
    "risks": ["潜在风险列表"],
    "success_criteria": ["成功标准列表"]
}}"""
            
            try:
                response = self._call_llm(prompt)
                plan_data = json.loads(response)
            except:
                # 解析失败使用备用方案
                plan_data = json.loads(self._fallback_plan(goal))
        else:
            # 使用备用模板
            plan_data = json.loads(self._fallback_plan(goal))
        
        # 创建 Wave
        wave = self.wave_manager.create_wave(
            name=plan_data["name"],
            description=plan_data.get("description", goal),
            agents=plan_data.get("agents", ["nova"]),
            priority=plan_data.get("priority", "medium")
        )
        
        # 创建子任务
        subtasks = []
        subtask_map = {}  # 用于处理依赖
        
        for i, st_data in enumerate(plan_data.get("subtasks", [])):
            deps = st_data.get("dependencies", [])
            # 转换依赖索引为ID
            dep_ids = []
            for d in deps:
                if isinstance(d, int) and d < len(subtask_map):
                    dep_ids.append(list(subtask_map.values())[d])
            
            subtask = wave.add_subtask(
                title=st_data["title"],
                description=st_data.get("description", ""),
                assignee=st_data.get("assignee"),
                estimated_hours=st_data.get("estimated_hours"),
                dependencies=dep_ids
            )
            subtasks.append(subtask)
            subtask_map[i] = subtask.id
        
        # 保存 Wave
        self.wave_manager.update_wave(wave)
        
        # 计算总预估时间
        total_hours = sum(st.get("estimated_hours", 0) for st in plan_data.get("subtasks", []))
        
        # 生成摘要
        summary = f"""
📋 AI规划完成: {wave.name}
━━━━━━━━━━━━━━━━━━━━━━
🎯 目标: {goal}
📊 子任务: {len(subtasks)} 个
⏱️ 预估: {total_hours} 小时
👥 Agents: {', '.join(wave.agents)}

📝 子任务列表:
"""
        for i, st in enumerate(subtasks, 1):
            assignee = f" @{st.assignee}" if st.assignee else ""
            hours = f" ({st.estimated_hours}h)" if st.estimated_hours else ""
            summary += f"  {i}. {st.title}{assignee}{hours}\n"
        
        if "risks" in plan_data:
            summary += f"\n⚠️ 潜在风险:\n"
            for risk in plan_data["risks"][:3]:
                summary += f"  • {risk}\n"
        
        return {
            "success": True,
            "wave": wave,
            "subtasks": subtasks,
            "summary": summary,
            "estimated_hours": total_hours,
            "wave_id": wave.id
        }
    
    def interactive_plan(self):
        """交互式规划"""
        print("🌊 Wave-Haven AI 规划器")
        print("输入你的目标，AI将自动拆解为可执行的任务\n")
        
        goal = input("🎯 目标: ").strip()
        if not goal:
            print("❌ 目标不能为空")
            return
        
        use_ai = input("🤖 使用AI规划? (y/n, 默认y): ").strip().lower() != "n"
        
        print("\n⏳ 正在规划...\n")
        result = self.plan(goal, use_ai=use_ai)
        
        if result["success"]:
            print(result["summary"])
            print(f"\n✅ Wave已创建: {result['wave_id']}")
            print(f"   使用命令查看: wave-haven wave show {result['wave_id']}")


def main():
    import sys
    
    planner = AIWavePlanner()
    
    if len(sys.argv) < 2:
        # 交互模式
        planner.interactive_plan()
        return
    
    command = sys.argv[1]
    
    if command == "plan":
        if len(sys.argv) < 3:
            print("用法: python ai_planner.py plan '<目标>'")
            return
        
        goal = sys.argv[2]
        use_ai = "--no-ai" not in sys.argv
        
        result = planner.plan(goal, use_ai=use_ai)
        
        if result["success"]:
            print(result["summary"])
            print(f"\n✅ Wave ID: {result['wave_id']}")
    
    elif command == "demo":
        # 演示模式
        test_goals = [
            "开发一个用户认证系统",
            "优化数据库查询性能",
            "设计新的产品界面",
            "研究竞品分析报告"
        ]
        
        for goal in test_goals:
            print("=" * 60)
            result = planner.plan(goal, use_ai=False)
            if result["success"]:
                print(result["summary"])
            print()
    
    else:
        print(f"未知命令: {command}")
        print("命令: plan, demo")


if __name__ == "__main__":
    main()
