"""
批量简历分析工具

用于批量处理多份简历，生成统一格式的报告。
适合猎头、HR、就业指导场景。
"""

from __future__ import annotations

import os
import json
from typing import List, Optional, Tuple
from datetime import datetime

from .analyzer import ResumeAnalyzer
from .models import AnalysisResult


class BatchAnalyzer:
    """批量简历分析器"""

    def __init__(self, api_key: Optional[str] = None):
        self.analyzer = ResumeAnalyzer(api_key=api_key)

    def analyze_resumes(
        self,
        resume_files: List[str],
        jd_file: Optional[str] = None,
    ) -> List[Tuple[str, AnalysisResult]]:
        """
        批量分析多份简历
        Args:
            resume_files: 简历文件路径列表
            jd_file: 统一JD文件（可选）
        Returns:
            List of (filename, AnalysisResult)
        """
        jd_text = ""
        if jd_file and os.path.exists(jd_file):
            with open(jd_file, "r", encoding="utf-8") as f:
                jd_text = f.read()

        results = []
        for fpath in resume_files:
            if not os.path.exists(fpath):
                continue
            with open(fpath, "r", encoding="utf-8") as f:
                resume_text = f.read()

            result = self.analyzer.analyze(resume_text, jd_text or None)
            results.append((os.path.basename(fpath), result))

        return results

    def generate_batch_report(
        self,
        results: List[Tuple[str, AnalysisResult]],
        output_path: str,
    ):
        """
        生成批量报告（Markdown）
        """
        lines = []
        lines.append(f"# 批量简历分析报告\n")
        lines.append(f"**分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        lines.append(f"**简历数量**: {len(results)}\n")
        lines.append("---\n")

        # 排名表
        sorted_results = sorted(results, key=lambda x: x[1].score.overall_score, reverse=True)
        lines.append("## 综合排名\n\n")
        lines.append("| 排名 | 文件 | 总分 | 最强维度 | 最弱维度 |")
        lines.append("|------|------|------|----------|----------|")
        for i, (fname, res) in enumerate(sorted_results, 1):
            best_dim = max(res.score.dimensions, key=lambda d: d.score)
            worst_dim = min(res.score.dimensions, key=lambda d: d.score)
            lines.append(
                f"| {i} | {fname} | {res.score.overall_score} | "
                f"{best_dim.name}({best_dim.score}) | "
                f"{worst_dim.name}({worst_dim.score}) |"
            )

        lines.append("")
        lines.append("---\n")

        # 详细报告
        for fname, res in results:
            lines.append(f"## {fname}\n")
            lines.append(f"**总分**: {res.score.overall_score}/100\n")
            lines.append(f"**评语**: {res.score.summary}\n")

            lines.append("| 维度 | 得分 | 说明 |")
            lines.append("|------|------|------|")
            for d in res.score.dimensions:
                lines.append(f"| {d.name} | {d.score} | {d.comment} |")

            if res.action_items:
                lines.append(f"\n**优先行动项**:")
                for item in res.action_items:
                    lines.append(f"- {item}")

            lines.append("")
            lines.append("---\n")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return output_path

    def generate_batch_json(
        self,
        results: List[Tuple[str, AnalysisResult]],
        output_path: str,
    ):
        """生成JSON格式批量报告"""
        data = {
            "generated_at": datetime.now().isoformat(),
            "count": len(results),
            "results": [],
        }

        for fname, res in results:
            data["results"].append({
                "file": fname,
                "overall_score": res.score.overall_score,
                "summary": res.score.summary,
                "dimensions": [
                    {
                        "name": d.name,
                        "score": d.score,
                        "weight": d.weight,
                        "comment": d.comment,
                    }
                    for d in res.score.dimensions
                ],
                "action_items": res.action_items,
                "strengths": res.strengths,
                "weaknesses": res.weaknesses,
            })

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return output_path
