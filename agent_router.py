#!/usr/bin/env python3
"""
Wave-Agent 自动绑定
根据任务内容智能推荐 Agents
"""

import re
from typing import List, Dict, Tuple

class AgentRouter:
    """Agent 智能路由"""
    
    AGENT_PROFILES = {
        "nova": {
            "keywords": ["协调", "管理", "决策", "规划", "总览", "分配", "review"],
            "tech": ["架构", "设计", "系统"],
            "weight": 1.0
        },
        "luna": {
            "keywords": ["记忆", "知识", "搜索", "查询", "归档", "整理", "分类"],
            "tech": ["数据库", "检索", "存储"],
            "weight": 1.0
        },
        "kiki": {
            "keywords": ["优化", "性能", "重构", "改进", "代码质量", "分析"],
            "tech": ["Python", "JavaScript", "代码", "算法", "复杂度"],
            "weight": 1.2
        },
        "coco": {
            "keywords": ["执行", "部署", "运行", "测试", "脚本", "命令"],
            "tech": ["bash", "shell", "CLI", "自动化", "定时任务"],
            "weight": 1.0
        },
        "dreamnova": {
            "keywords": ["推演", "预测", "探索", "创新", "研究", "验证"],
            "tech": ["AI", "机器学习", "实验", "原型", "概念"],
            "weight": 0.8
        }
    }
    
    def __init__(self):
        self.profiles = self.AGENT_PROFILES
    
    def match(self, task_description: str) -> List[Dict]:
        """
        根据任务描述匹配 Agents
        
        Returns:
            List of {"agent": str, "score": float, "reason": str}
        """
        task_lower = task_description.lower()
        scores = []
        
        for agent, profile in self.profiles.items():
            score = 0.0
            matched_keywords = []
            
            # 关键词匹配
            for kw in profile["keywords"]:
                if kw in task_lower:
                    score += 1.0
                    matched_keywords.append(kw)
            
            # 技术栈匹配
            for tech in profile["tech"]:
                if tech in task_lower:
                    score += 1.5  # 技术匹配权重更高
                    matched_keywords.append(tech)
            
            # 应用权重
            score *= profile["weight"]
            
            if score > 0:
                reason = f"匹配: {', '.join(matched_keywords[:3])}"
                scores.append({
                    "agent": agent,
                    "score": round(score, 2),
                    "reason": reason
                })
        
        # 排序
        scores.sort(key=lambda x: x["score"], reverse=True)
        return scores
    
    def recommend(self, task_description: str, top_k: int = 3) -> List[str]:
        """推荐前K个 Agents"""
        matches = self.match(task_description)
        return [m["agent"] for m in matches[:top_k]]
    
    def auto_assign(self, task_description: str, require_confidence: float = 2.0) -> Dict:
        """
        自动分配
        
        Args:
            task_description: 任务描述
            require_confidence: 最低置信度阈值
        """
        matches = self.match(task_description)
        
        if not matches:
            return {
                "success": False,
                "agents": ["nova"],  # 默认 fallback
                "reason": "无匹配，使用默认",
                "confidence": 0
            }
        
        top_score = matches[0]["score"]
        
        if top_score < require_confidence:
            return {
                "success": True,
                "agents": ["nova"],
                "reason": f"置信度不足({top_score} < {require_confidence})，使用协调者",
                "confidence": top_score,
                "alternatives": [m["agent"] for m in matches[:2]]
            }
        
        # 选择高分 Agents
        selected = []
        for m in matches:
            if m["score"] >= top_score * 0.7:  # 70% 以上都选
                selected.append(m["agent"])
        
        return {
            "success": True,
            "agents": selected[:3],  # 最多3个
            "reason": matches[0]["reason"],
            "confidence": top_score,
            "all_matches": matches
        }


def main():
    import sys
    
    router = AgentRouter()
    
    if len(sys.argv) < 2:
        # 测试
        test_tasks = [
            "优化数据库查询性能",
            "部署新版本到生产环境",
            "分析用户需求并设计架构",
            "搜索之前的技术文档",
            "验证新的AI算法方案"
        ]
        
        for task in test_tasks:
            result = router.auto_assign(task)
            print(f"\n📝 {task}")
            print(f"   → Agents: {', '.join(result['agents'])}")
            print(f"   → 原因: {result['reason']}")
        return
    
    task = sys.argv[1]
    result = router.auto_assign(task)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    import json
    main()
