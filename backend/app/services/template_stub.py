from datetime import datetime
from textwrap import dedent
from typing import Any, Dict


def render_html(template_id: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """Very small HTML renderer for preview; replace with real template engine later."""
    basic_info = profile_data.get("basic_info", {})
    summary = profile_data.get("summary") or ""
    experience_list = profile_data.get("experience_list", [])
    education_list = profile_data.get("education_list", [])
    html = dedent(
        f"""
        <!DOCTYPE html>
        <html lang=\"zh-CN\">
        <head>
            <meta charset=\"UTF-8\" />
            <title>Resume Preview</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 24px; color: #222; }}
                h1 {{ margin-bottom: 4px; }}
                h2 {{ margin-top: 16px; margin-bottom: 8px; }}
                .section {{ margin-bottom: 16px; }}
                .item {{ margin-bottom: 8px; }}
                .muted {{ color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <h1>{basic_info.get('full_name', '未命名简历')}</h1>
            <div class=\"muted\">{profile_data.get('target_position', '')}</div>
            <div class=\"section\">
                <h2>简介</h2>
                <p>{summary}</p>
            </div>
            <div class=\"section\">
                <h2>工作/实习经历</h2>
                {''.join([f"<div class='item'><strong>{exp.get('company_name','')}</strong> - {exp.get('job_title','')} ({exp.get('start_date','')} ~ {exp.get('end_date','')})<br/><span class='muted'>{'; '.join(exp.get('highlights', []) or [])}</span></div>" for exp in experience_list])}
            </div>
            <div class=\"section\">
                <h2>教育经历</h2>
                {''.join([f"<div class='item'><strong>{edu.get('school_name','')}</strong> - {edu.get('major','')} ({edu.get('start_date','')} ~ {edu.get('end_date','')})</div>" for edu in education_list])}
            </div>
        </body>
        </html>
        """
    ).strip()
    return {
        "html": html,
        "meta": {"estimated_pages": 1, "template_version": 1, "rendered_at": datetime.utcnow().isoformat()},
    }
