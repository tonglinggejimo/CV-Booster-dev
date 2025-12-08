import httpx
import json
import uuid
import time
from typing import Optional, Dict, Any
from app.core.config import settings
from app.core.logging import get_logger, llm_logger

logger = get_logger(__name__)


class LLMService:
    """Service for interacting with LLM API for resume extraction and review."""

    def __init__(self):
        self.api_base_url = settings.LLM_API_BASE_URL
        self.api_key = settings.LLM_API_KEY
        self.model = settings.LLM_MODEL
        self.timeout = settings.LLM_TIMEOUT

    async def _call_llm(self, messages: list, temperature: float = 0.2, request_id: str = None) -> Dict[str, Any]:
        """Make a call to the LLM API."""
        request_id = request_id or str(uuid.uuid4())[:8]
        start_time = time.time()

        if not self.api_key:
            # Return mock response for development
            llm_logger.log_mock(request_id, "no API key configured")
            return await self._mock_llm_response(messages)

        # Log request
        prompt_preview = messages[-1]["content"] if messages else ""
        llm_logger.log_request(
            request_id=request_id,
            model=self.model,
            prompt_preview=prompt_preview
        )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"}
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_base_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                result = response.json()

                content = result["choices"][0]["message"]["content"]
                duration_ms = (time.time() - start_time) * 1000

                # Log success
                tokens_used = result.get("usage", {}).get("total_tokens")
                llm_logger.log_response(
                    request_id=request_id,
                    success=True,
                    duration_ms=duration_ms,
                    tokens_used=tokens_used
                )

                return {"success": True, "content": content}

        except httpx.TimeoutException:
            duration_ms = (time.time() - start_time) * 1000
            llm_logger.log_response(
                request_id=request_id,
                success=False,
                duration_ms=duration_ms,
                error="Timeout"
            )
            return {"success": False, "error_code": "LLM_TIMEOUT", "error_message": "AI响应超时"}
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            llm_logger.log_response(
                request_id=request_id,
                success=False,
                duration_ms=duration_ms,
                error=str(e)
            )
            return {"success": False, "error_code": "LLM_ERROR", "error_message": str(e)}

    async def _mock_llm_response(self, messages: list) -> Dict[str, Any]:
        """Generate mock response for development without API key."""
        # Determine the type of request based on system message
        system_msg = messages[0]["content"] if messages else ""

        if "抽取" in system_msg or "extract" in system_msg.lower():
            # Mock extract response
            mock_response = {
                "structured_data": {
                    "basic_info": {
                        "full_name": "张三",
                        "email": "",
                        "phone": ""
                    },
                    "education_list": [],
                    "experience_list": [],
                    "project_list": [],
                    "skill_list": [],
                    "summary": ""
                },
                "missing_questions": [
                    {
                        "field_path": "basic_info.email",
                        "question": "请提供你的常用邮箱地址：",
                        "required": True,
                        "hint": "例如：example@xxx.com",
                        "field_type": "string"
                    },
                    {
                        "field_path": "basic_info.phone",
                        "question": "请提供你的联系电话：",
                        "required": True,
                        "hint": "例如：13800000000",
                        "field_type": "string"
                    },
                    {
                        "field_path": "education_list[0].school_name",
                        "question": "请提供你的学校名称：",
                        "required": True,
                        "hint": "",
                        "field_type": "string"
                    }
                ],
                "quality_score": 0.3,
                "notes": "从文本中识别到姓名，其他信息需要补充。"
            }
        else:
            # Mock review response
            mock_response = {
                "normalized_structured_data": None,
                "missing_questions": [],
                "is_complete": True,
                "quality_score": 0.85,
                "suggestions": ["建议补充项目经历的具体成果描述。"]
            }

        return {"success": True, "content": json.dumps(mock_response, ensure_ascii=False)}

    async def extract_resume(
        self,
        request_id: str,
        user_id: str,
        language: str,
        target_position: Optional[str],
        target_industry: Optional[str],
        raw_text: str,
        existing_structured_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Extract structured resume data from raw text.
        """
        system_prompt = """你是一个资深的人力资源专家和简历顾问，擅长从非结构化文本中抽取求职简历信息，并提出缺失信息的问题来引导用户补全。
你的输出**必须是符合 JSON 语法的字符串**，不能包含任何解释性文字或注释。
所有字段名必须使用英文，字段结构必须符合下面给定的 schema 要求。"""

        user_prompt = f"""现在请根据用户提供的原始文本以及已有的结构化数据（如果有），抽取简历信息，并识别出缺失或不完整的信息。
目标岗位：{target_position or '未指定'}
目标行业：{target_industry or '未指定'}
输出语言：{language}

### 结构化数据 schema（简化版）
* basic_info: {{ full_name, email, phone, location, github, linkedin, website, current_company, current_title, years_of_experience }}
* education_list: 数组，每项包含 {{ school_name, degree, major, start_date, end_date, location, gpa, description }}
* experience_list: 数组，每项包含 {{ company_name, job_title, start_date, end_date, location, is_current, description, highlights }}
* project_list: 数组，每项包含 {{ project_name, role, start_date, end_date, description, responsibilities, achievements, tech_stack }}
* skill_list: 数组，每项包含 {{ name, level, years, keywords }}
* summary: 个人简介字符串

### 输入数据
* raw_text: {raw_text}
* existing_structured_data: {json.dumps(existing_structured_data, ensure_ascii=False) if existing_structured_data else 'null'}

### 输出要求
请输出一个 JSON，对象结构为：
{{
  "structured_data": {{ ... }},
  "missing_questions": [
    {{
      "field_path": "basic_info.email",
      "question": "请提供你的常用邮箱地址：",
      "required": true,
      "hint": "例如：example@xxx.com",
      "field_type": "string"
    }}
  ],
  "quality_score": 0.0,
  "notes": ""
}}

* structured_data：请尽量填充完整
* missing_questions：请使用 {language} 对用户提问，最多5个最重要的问题
* quality_score：0 到 1 之间的小数
* 不要输出任何额外文字或注释"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        result = await self._call_llm(messages, temperature=0.2)

        if not result.get("success"):
            return result

        try:
            data = json.loads(result["content"])
            return {"success": True, "data": data}
        except json.JSONDecodeError:
            return {
                "success": False,
                "error_code": "LLM_BAD_RESPONSE",
                "error_message": "AI返回格式错误"
            }

    async def review_resume(
        self,
        request_id: str,
        user_id: str,
        language: str,
        target_position: Optional[str],
        target_industry: Optional[str],
        current_structured_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Review and verify completeness of resume data.
        """
        system_prompt = """你是一个严谨的简历审核专家，擅长检查简历信息是否完整、一致，并提出有针对性的补充问题。
你的输出必须是合法 JSON 字符串。"""

        user_prompt = f"""以下是当前的简历结构化数据，请你：
1. 检查信息是否完整、一致；
2. 若有明显缺失或矛盾，提出最多 5 个补充问题；
3. 对明显格式错误的字段进行修正（例如日期格式）。

目标岗位：{target_position or '未指定'}
目标行业：{target_industry or '未指定'}
语言：{language}

当前数据：
{json.dumps(current_structured_data, ensure_ascii=False, indent=2)}

输出 JSON 结构为：
{{
  "normalized_structured_data": {{ ... }},
  "missing_questions": [
    {{
      "field_path": "experience_list[0].description",
      "question": "请简要说明你在 XXX 公司主要负责哪些工作？",
      "required": true,
      "hint": ""
    }}
  ],
  "is_complete": false,
  "quality_score": 0.0,
  "suggestions": ["..."]
}}

所有问题请用 {language} 输出，且适合直接展示给用户。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        result = await self._call_llm(messages, temperature=0.1)

        if not result.get("success"):
            return result

        try:
            data = json.loads(result["content"])
            return {"success": True, "data": data}
        except json.JSONDecodeError:
            return {
                "success": False,
                "error_code": "LLM_BAD_RESPONSE",
                "error_message": "AI返回格式错误"
            }

    async def optimize_text(
        self,
        request_id: str,
        user_id: str,
        source_language: str,
        target_language: str,
        target_position: Optional[str],
        style: str,
        items: list
    ) -> Dict[str, Any]:
        """
        Optimize resume text content.
        """
        system_prompt = """你是一个擅长职位匹配和结果量化的简历文案优化助手。
你的任务是根据目标岗位，帮助用户将原始描述润色成更加专业、简洁、有结果导向的表达。
输出必须是合法 JSON 字符串，不要附加解释。"""

        user_prompt = f"""目标岗位：{target_position or '未指定'}
输出语言：{target_language}
风格：{style}

请对以下条目进行优化：
{json.dumps(items, ensure_ascii=False, indent=2)}

输出 JSON 结构要求：
{{
  "items": [
    {{
      "id": "与输入对应的 id",
      "optimized_text": "优化后的文本",
      "alternatives": ["其它可选表达 1", "其它可选表达 2"]
    }}
  ]
}}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        result = await self._call_llm(messages, temperature=0.5)

        if not result.get("success"):
            return result

        try:
            data = json.loads(result["content"])
            return {"success": True, "data": data}
        except json.JSONDecodeError:
            return {
                "success": False,
                "error_code": "LLM_BAD_RESPONSE",
                "error_message": "AI返回格式错误"
            }
