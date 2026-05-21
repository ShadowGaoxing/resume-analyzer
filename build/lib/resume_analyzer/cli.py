"""
Resume Analyzer CLI - 命令行工具

usage: resume-analyzer [OPTIONS] COMMAND [ARGS]...

Commands:
  score     简历评分
  optimize  按JD优化简历
  analyze   综合分析（评分+优化+ATS检测）
  preview   预览简历分析报告（Markdown格式）
"""

from __future__ import annotations

import sys
import os
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import __version__
from .analyzer import ResumeAnalyzer
from .models import ScoreResult, AnalysisResult

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="resume-analyzer")
@click.option("--api-key", envvar="OPENAI_API_KEY", help="OpenAI API Key (或设置 OPENAI_API_KEY 环境变量)")
@click.option("--api-base", envvar="OPENAI_API_BASE", help="API 基础地址")
@click.pass_context
def cli(ctx, api_key: Optional[str], api_base: Optional[str]):
    """AI简历分析工具 - 评分、优化、ATS检测"""
    ctx.ensure_object(dict)
    ctx.obj["analyzer"] = ResumeAnalyzer(api_key=api_key, api_base=api_base)


@cli.command()
@click.argument("resume_file", type=click.Path(exists=True))
@click.option("-j", "--jd", type=click.Path(exists=True), help="岗位描述文件（JSON/文本）")
@click.option("--json", "json_output", is_flag=True, help="JSON格式输出")
def analyze(resume_file, jd, json_output):
    """综合分析：评分+优化建议+ATS检测"""
    resume_text = _read_file(resume_file)
    jd_text = _read_file(jd) if jd else None

    analyzer = _get_analyzer()
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
        console=console,
    ) as progress:
        progress.add_task(description="分析中...", total=1)
        result = analyzer.analyze(resume_text, jd_text)

    if json_output:
        import json as _json
        _print_json(result)
        return

    _print_analysis(result, resume_file)


@cli.command()
@click.argument("resume_file", type=click.Path(exists=True))
@click.option("-j", "--jd", type=click.Path(exists=True), help="岗位描述文件（提高评分准确性）")
@click.option("--json", "json_output", is_flag=True, help="JSON格式输出")
def score(resume_file, jd, json_output):
    """简历综合评分"""
    resume_text = _read_file(resume_file)
    jd_text = _read_file(jd) if jd else None

    analyzer = _get_analyzer()
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        progress.add_task(description="评分中...", total=1)
        result = analyzer.score(resume_text, jd_text)

    if json_output:
        import json as _json
        _print_json(result)
        return

    _print_score(result)


@cli.command()
@click.argument("resume_file", type=click.Path(exists=True))
@click.argument("jd_file", type=click.Path(exists=True))
@click.option("--json", "json_output", is_flag=True, help="JSON格式输出")
def optimize(resume_file, jd_file, json_output):
    """按JD优化简历"""
    resume_text = _read_file(resume_file)
    jd_text = _read_file(jd_file)

    analyzer = _get_analyzer()
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        progress.add_task(description="优化中...", total=1)
        result = analyzer.optimize(resume_text, jd_text)

    if json_output:
        import json as _json
        _print_json(result)
        return

    _print_optimize(result)


@cli.command()
@click.argument("resume_file", type=click.Path(exists=True))
@click.option("-o", "--output", type=click.Path(), help="输出报告文件路径")
@click.option("-j", "--jd", type=click.Path(exists=True), help="岗位描述文件")
def report(resume_file, output, jd):
    """生成简历分析报告（Markdown）"""
    resume_text = _read_file(resume_file)
    jd_text = _read_file(jd) if jd else None

    analyzer = _get_analyzer()
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        progress.add_task(description="生成报告...", total=1)
        result = analyzer.analyze(resume_text, jd_text)

    report_md = _generate_markdown_report(result, resume_file)
    
    if output:
        _write_file(output, report_md)
        console.print(f"[green]报告已保存到: {output}[/green]")
    else:
        console.print(report_md)


# ============================================================
# 格式化输出函数
# ============================================================

def _print_score(result: ScoreResult):
    """打印评分结果"""
    console.print(f"\n[bold cyan]📊 简历综合评分: {result.overall_score}/100[/bold cyan]")
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("维度", style="cyan")
    table.add_column("权重")
    table.add_column("得分")
    table.add_column("说明")
    
    for d in result.dimensions:
        score_color = _score_color(d.score)
        table.add_row(
            d.name,
            f"{d.weight:.0%}",
            f"[{score_color}]{d.score}[/{score_color}]",
            d.comment,
        )
    
    console.print(table)
    console.print(f"\n[bold]评语:[/bold] {result.summary}")
    
    if result.critical_issues:
        console.print(f"\n[bold red]⚠ 关键问题:[/bold red]")
        for issue in result.critical_issues:
            console.print(f"  [red]• {issue}[/red]")


def _print_analysis(result: AnalysisResult, resume_file: str):
    """打印分析结果"""
    console.print(f"\n[bold cyan]📋 简历分析报告[/bold cyan]")
    console.print(f"[dim]文件: {resume_file}[/dim]\n")
    
    # 评分概览
    console.print(f"[bold]总分: {result.score.overall_score}/100[/bold]")
    
    # 优势
    console.print(f"\n[bold green]✅ 优势[/bold green]")
    for s in result.strengths:
        console.print(f"  [green]• {s}[/green]")
    
    # 不足
    if result.weaknesses and result.weaknesses[0] != "各项指标均达到合格线以上":
        console.print(f"\n[bold yellow]⚠ 待改进[/bold yellow]")
        for w in result.weaknesses:
            console.print(f"  [yellow]• {w}[/yellow]")
    
    # 行动项
    if result.action_items:
        console.print(f"\n[bold cyan]🎯 优先行动项[/bold cyan]")
        for item in result.action_items:
            console.print(f"  [cyan]• {item}[/cyan]")
    
    # ATS兼容性
    ats = result.ats_compatibility
    ats_color = "green" if ats["score"] >= 60 else "red"
    console.print(f"\n[bold]🤖 ATS兼容性: [{ats_color}]{ats['score']}/100[/{ats_color}][/bold]")


def _print_optimize(result):
    """打印优化结果"""
    console.print(f"\n[bold cyan]🔧 简历优化建议[/bold cyan]\n")
    
    console.print(f"[bold]JD关键词匹配率: {result.keyword_match_rate}%[/bold]")
    console.print(f"[bold]ATS兼容性评分: {result.ats_score}/100[/bold]\n")
    
    if result.suggestions:
        console.print("[bold yellow]优化建议:[/bold yellow]")
        for i, s in enumerate(result.suggestions, 1):
            console.print(f"\n  [bold]建议 {i}:[/bold] {s.section}")
            console.print(f"    [yellow]原状:[/yellow] {s.original}")
            console.print(f"    [green]优化:[/green] {s.optimized}")
            console.print(f"    [dim]原因: {s.reason}[/dim]")


def _generate_markdown_report(result: AnalysisResult, filename: str) -> str:
    """生成Markdown格式报告"""
    lines = []
    lines.append(f"# 简历分析报告\n")
    lines.append(f"**文件**: {filename}  \n")
    lines.append(f"**总分**: {result.score.overall_score}/100  \n")
    lines.append(f"**生成时间**: 由 Resume Analyzer v{__version__} 生成\n")
    lines.append("---\n")
    
    # 维度评分表
    lines.append("## 维度评分\n")
    lines.append("| 维度 | 得分 | 权重 | 说明 |")
    lines.append("|------|------|------|------|")
    for d in result.score.dimensions:
        lines.append(f"| {d.name} | {d.score} | {d.weight:.0%} | {d.comment} |")
    lines.append("")
    lines.append(f"**评语**: {result.score.summary}\n")
    
    # 优势
    lines.append("## 优势\n")
    for s in result.strengths:
        lines.append(f"- ✅ {s}")
    lines.append("")
    
    # 不足
    lines.append("## 待改进\n")
    for w in result.weaknesses:
        lines.append(f"- ⚠ {w}")
    lines.append("")
    
    # 行动项
    if result.action_items:
        lines.append("## 行动项\n")
        for item in result.action_items:
            lines.append(f"- {item}")
        lines.append("")
    
    # ATS
    ats = result.ats_compatibility
    lines.append(f"## ATS兼容性\n")
    lines.append(f"- **评分**: {ats['score']}/100")
    lines.append(f"- **兼容状态**: {'✅ 兼容' if ats['compatible'] else '❌ 存在风险'}")
    if ats['issues']:
        for issue in ats['issues']:
            lines.append(f"- ⚠ {issue}")
    if ats['suspicious_formats']:
        lines.append(f"- ⚠ 检测到可疑格式: {', '.join(ats['suspicious_formats'])}")
    lines.append("")
    lines.append("---\n")
    lines.append("> 由 Resume Analyzer 自动生成 | 免费开源")
    
    return "\n".join(lines)


def _print_json(obj):
    """JSON格式输出"""
    import json
    if hasattr(obj, "__dict__"):
        console.print(json.dumps(obj.__dict__, ensure_ascii=False, indent=2, default=str))
    else:
        console.print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _read_file(path: str) -> str:
    """读取文件"""
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _write_file(path: str, content: str):
    """写文件"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def _get_analyzer() -> ResumeAnalyzer:
    """获取分析器实例（从click上下文）"""
    ctx = click.get_current_context()
    return ctx.obj["analyzer"]


def _score_color(score: float) -> str:
    """根据分数返回颜色"""
    if score >= 80:
        return "green"
    elif score >= 60:
        return "yellow"
    return "red"


def main():
    """入口函数"""
    cli()
