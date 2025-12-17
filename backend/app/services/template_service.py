import os
import uuid
import base64
from typing import Optional, Dict, Any
from jinja2 import Environment, FileSystemLoader, select_autoescape
from app.core.config import settings


class TemplateService:
    """Service for rendering resume templates and exporting to PDF."""

    def __init__(self):
        # 模板目录位于项目根目录下的 templates/engines
        self.template_dir = os.path.join(os.path.dirname(__file__), "../../../templates/engines")
        self.env = Environment(
            loader=FileSystemLoader(self.template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

    def _convert_avatar_to_base64(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ensure avatar is available as base64 data URI for PDF rendering.
        First checks for avatar_base64, then falls back to converting avatar_url.
        """
        basic_info = profile_data.get("basic_info") or {}

        # If avatar_base64 already exists, use it directly
        avatar_base64 = basic_info.get("avatar_base64")
        if avatar_base64 and avatar_base64.startswith("data:image"):
            # Update avatar_url to use base64 for template rendering
            profile_data = dict(profile_data)
            profile_data["basic_info"] = dict(basic_info)
            profile_data["basic_info"]["avatar_url"] = avatar_base64
            print(f"[DEBUG] Using avatar_base64, length: {len(avatar_base64)}")
            return profile_data

        # Fall back to converting avatar_url to base64
        avatar_url = basic_info.get("avatar_url")
        if not avatar_url:
            print("[DEBUG] No avatar_url found in basic_info")
            return profile_data

        print(f"[DEBUG] Converting avatar_url to base64: {avatar_url}")

        try:
            # Avatar URL format: /uploads/avatars/{user_id}/{filename}
            # Convert to file path
            if avatar_url.startswith("/uploads/"):
                # Remove leading /uploads/ to get relative path
                relative_path = avatar_url[9:]  # Remove "/uploads/"
                file_path = os.path.join(settings.UPLOAD_DIR, relative_path)
                print(f"[DEBUG] Looking for file at: {file_path}")

                if os.path.exists(file_path):
                    with open(file_path, "rb") as f:
                        image_data = f.read()

                    # Determine mime type
                    mime_type = "image/jpeg"
                    if file_path.lower().endswith(".png"):
                        mime_type = "image/png"

                    # Convert to base64 data URI
                    base64_data = base64.b64encode(image_data).decode("utf-8")
                    data_uri = f"data:{mime_type};base64,{base64_data}"

                    # Update profile data with base64 avatar
                    profile_data = dict(profile_data)
                    profile_data["basic_info"] = dict(basic_info)
                    profile_data["basic_info"]["avatar_url"] = data_uri
                    print(f"[DEBUG] Converted to base64, length: {len(data_uri)}")
                else:
                    print(f"[DEBUG] File not found: {file_path}")
        except Exception as e:
            # If conversion fails, keep original URL
            print(f"Failed to convert avatar to base64: {e}")

        return profile_data

    async def render_resume(
        self,
        template_id: str,
        profile_data: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Render a resume profile using the specified template.
        Returns HTML string.
        """
        options = options or {}
        language = options.get("language", profile_data.get("language", "zh-CN"))

        # Convert avatar URL to base64 for PDF rendering
        profile_data = self._convert_avatar_to_base64(profile_data)

        # Map template_id to template file
        template_files = {
            "tpl_minimal": "minimal_professional.html",
            "tpl_campus": "campus_hiring.html",
            "tpl_english": "english_professional.html",
            "tpl_modern": "modern_tech.html",
            "tpl_creative": "creative_design.html"
        }

        template_file = template_files.get(template_id, "minimal_professional.html")

        try:
            # Check if template file exists, otherwise use built-in template
            template_path = os.path.join(self.template_dir, template_file)
            if not os.path.exists(template_path):
                # Use built-in default template
                html = self._render_default_template(profile_data, language)
            else:
                template = self.env.get_template(template_file)
                html = template.render(
                    profile=profile_data,
                    language=language,
                    options=options
                )

            return {
                "success": True,
                "data": {
                    "html": html,
                    "meta": {
                        "estimated_pages": 1,
                        "template_version": 1
                    }
                }
            }

        except Exception as e:
            return {
                "success": False,
                "error_code": "TEMPLATE_RENDER_ERROR",
                "error_message": str(e)
            }

    def _render_default_template(self, profile: Dict[str, Any], language: str) -> str:
        """Render using built-in default template."""
        basic_info = profile.get("basic_info", {})
        education_list = profile.get("education_list", [])
        experience_list = profile.get("experience_list", [])
        project_list = profile.get("project_list", [])
        skill_list = profile.get("skill_list", [])
        summary = profile.get("summary", "")

        # Determine labels based on language
        is_chinese = language.startswith("zh")
        labels = {
            "summary": "个人简介" if is_chinese else "Summary",
            "education": "教育背景" if is_chinese else "Education",
            "experience": "工作经历" if is_chinese else "Experience",
            "projects": "项目经历" if is_chinese else "Projects",
            "skills": "专业技能" if is_chinese else "Skills"
        }

        html = f'''<!DOCTYPE html>
<html lang="{language}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{basic_info.get("full_name", "Resume")}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            font-size: 14px;
            line-height: 1.6;
            color: #333;
            background: #fff;
            padding: 40px;
            max-width: 800px;
            margin: 0 auto;
        }}
        @media print {{
            body {{
                padding: 20px;
                font-size: 12px;
            }}
            @page {{
                size: A4;
                margin: 15mm;
            }}
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 2px solid #2c3e50;
        }}
        .header h1 {{
            font-size: 28px;
            color: #2c3e50;
            margin-bottom: 10px;
        }}
        .contact-info {{
            display: flex;
            justify-content: center;
            flex-wrap: wrap;
            gap: 15px;
            color: #666;
            font-size: 13px;
        }}
        .contact-info span {{
            display: flex;
            align-items: center;
            gap: 5px;
        }}
        .section {{
            margin-bottom: 25px;
        }}
        .section-title {{
            font-size: 16px;
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 12px;
            padding-bottom: 5px;
            border-bottom: 1px solid #eee;
        }}
        .entry {{
            margin-bottom: 15px;
        }}
        .entry-header {{
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 5px;
        }}
        .entry-title {{
            font-weight: 600;
            color: #2c3e50;
        }}
        .entry-subtitle {{
            color: #666;
            font-size: 13px;
        }}
        .entry-date {{
            color: #888;
            font-size: 12px;
        }}
        .entry-description {{
            color: #555;
            margin-top: 5px;
        }}
        .highlights {{
            margin-top: 8px;
            padding-left: 20px;
        }}
        .highlights li {{
            margin-bottom: 4px;
            color: #555;
        }}
        .skills-grid {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }}
        .skill-item {{
            background: #f5f5f5;
            padding: 5px 12px;
            border-radius: 4px;
            font-size: 13px;
        }}
        .summary {{
            color: #555;
            font-style: italic;
        }}
    </style>
</head>
<body>
    <header class="header">
        <h1>{basic_info.get("full_name", "")}</h1>
        <div class="contact-info">
            {f'<span>📧 {basic_info.get("email")}</span>' if basic_info.get("email") else ''}
            {f'<span>📱 {basic_info.get("phone")}</span>' if basic_info.get("phone") else ''}
            {f'<span>📍 {basic_info.get("location")}</span>' if basic_info.get("location") else ''}
            {f'<span>🔗 {basic_info.get("github")}</span>' if basic_info.get("github") else ''}
        </div>
    </header>
'''

        # Summary section
        if summary:
            html += f'''
    <section class="section">
        <h2 class="section-title">{labels["summary"]}</h2>
        <p class="summary">{summary}</p>
    </section>
'''

        # Education section
        if education_list:
            html += f'''
    <section class="section">
        <h2 class="section-title">{labels["education"]}</h2>
'''
            for edu in education_list:
                date_range = f'{edu.get("start_date", "")} - {edu.get("end_date", "")}'
                html += f'''
        <div class="entry">
            <div class="entry-header">
                <div>
                    <span class="entry-title">{edu.get("school_name", "")}</span>
                    <span class="entry-subtitle"> - {edu.get("degree", "")} {edu.get("major", "")}</span>
                </div>
                <span class="entry-date">{date_range}</span>
            </div>
            {f'<p class="entry-description">{edu.get("description")}</p>' if edu.get("description") else ''}
        </div>
'''
            html += '</section>'

        # Experience section
        if experience_list:
            html += f'''
    <section class="section">
        <h2 class="section-title">{labels["experience"]}</h2>
'''
            for exp in experience_list:
                date_range = f'{exp.get("start_date", "")} - {exp.get("end_date", "至今" if exp.get("is_current") else "")}'
                html += f'''
        <div class="entry">
            <div class="entry-header">
                <div>
                    <span class="entry-title">{exp.get("company_name", "")}</span>
                    <span class="entry-subtitle"> - {exp.get("job_title", "")}</span>
                </div>
                <span class="entry-date">{date_range}</span>
            </div>
            {f'<p class="entry-description">{exp.get("description")}</p>' if exp.get("description") else ''}
'''
                if exp.get("highlights"):
                    html += '<ul class="highlights">'
                    for highlight in exp.get("highlights", []):
                        html += f'<li>{highlight}</li>'
                    html += '</ul>'
                html += '</div>'
            html += '</section>'

        # Projects section
        if project_list:
            html += f'''
    <section class="section">
        <h2 class="section-title">{labels["projects"]}</h2>
'''
            for proj in project_list:
                date_range = f'{proj.get("start_date", "")} - {proj.get("end_date", "")}'
                html += f'''
        <div class="entry">
            <div class="entry-header">
                <div>
                    <span class="entry-title">{proj.get("project_name", "")}</span>
                    <span class="entry-subtitle"> - {proj.get("role", "")}</span>
                </div>
                <span class="entry-date">{date_range}</span>
            </div>
            {f'<p class="entry-description">{proj.get("description")}</p>' if proj.get("description") else ''}
'''
                if proj.get("tech_stack"):
                    tech_str = ", ".join(proj.get("tech_stack", []))
                    html += f'<p class="entry-description">Tech: {tech_str}</p>'
                html += '</div>'
            html += '</section>'

        # Skills section
        if skill_list:
            html += f'''
    <section class="section">
        <h2 class="section-title">{labels["skills"]}</h2>
        <div class="skills-grid">
'''
            for skill in skill_list:
                level_str = f" ({skill.get('level')})" if skill.get('level') else ""
                html += f'<span class="skill-item">{skill.get("name", "")}{level_str}</span>'
            html += '''
        </div>
    </section>
'''

        html += '''
</body>
</html>'''

        return html

    async def export_pdf(
        self,
        html: str,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Export HTML to PDF using Playwright.
        Returns PDF file path or base64 string.
        """
        options = options or {}
        page_size = options.get("page_size", "A4")
        margin = options.get("margin", "10mm")

        try:
            # Try to use Playwright for PDF generation
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch()
                page = await browser.new_page()
                await page.set_content(html)

                # Generate PDF
                pdf_filename = f"{uuid.uuid4()}.pdf"
                pdf_path = os.path.join(settings.PDF_OUTPUT_DIR, pdf_filename)

                await page.pdf(
                    path=pdf_path,
                    format=page_size,
                    margin={
                        "top": margin,
                        "right": margin,
                        "bottom": margin,
                        "left": margin
                    },
                    print_background=True
                )

                await browser.close()

            return {
                "success": True,
                "data": {
                    "pdf_path": pdf_path,
                    "pdf_url": f"/api/files/{pdf_filename}"
                }
            }

        except ImportError:
            # Playwright not installed, return HTML for client-side rendering
            return {
                "success": True,
                "data": {
                    "html": html,
                    "message": "PDF导出需要安装Playwright，当前返回HTML供前端渲染"
                }
            }
        except Exception as e:
            return {
                "success": False,
                "error_code": "PDF_EXPORT_ERROR",
                "error_message": str(e)
            }
