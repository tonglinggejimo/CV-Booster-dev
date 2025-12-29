import os

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "../core/resume_profile_template.json")

def load_resume_template():
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
import httpx
import json
import uuid
import time
import asyncio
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
        """Make a call to the LLM API with retry logic."""
        request_id = request_id or str(uuid.uuid4())[:8]
        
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

        max_retries = 3
        retry_delay = 1
        
        start_time = time.time()

        for attempt in range(max_retries + 1):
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

            except (httpx.TimeoutException, httpx.HTTPStatusError, ConnectionError) as e:
                # Check if we should retry
                is_last_attempt = attempt == max_retries
                should_retry = False
                
                # Retry on timeout, connection error, or 5xx server errors
                if isinstance(e, httpx.HTTPStatusError):
                    if 500 <= e.response.status_code < 600:
                        should_retry = True
                    elif e.response.status_code == 429: # Rate limit
                        should_retry = True
                else:
                    # Timeout or ConnectionError
                    should_retry = True
                
                if should_retry and not is_last_attempt:
                    wait_time = retry_delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(f"LLM request failed (attempt {attempt+1}/{max_retries+1}): {str(e)}. Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue
                
                # If we're here, it's either the last attempt or a non-retriable error
                duration_ms = (time.time() - start_time) * 1000
                error_msg = str(e)
                if isinstance(e, httpx.HTTPStatusError):
                    error_msg = f"HTTP {e.response.status_code}: {e.response.text}"
                
                llm_logger.log_response(
                    request_id=request_id,
                    success=False,
                    duration_ms=duration_ms,
                    error=error_msg
                )
                
                error_code = "LLM_ERROR"
                friendly_message = str(e)
                
                if isinstance(e, httpx.TimeoutException):
                    error_code = "LLM_TIMEOUT"
                    friendly_message = "AI响应超时，请稍后重试"
                elif isinstance(e, httpx.HTTPStatusError):
                    if e.response.status_code == 503:
                        friendly_message = "AI服务暂时不可用 (503)，请稍后重试"
                    elif e.response.status_code == 429:
                        friendly_message = "请求过于频繁，请稍后重试"
                    else:
                        friendly_message = f"AI服务出错 ({e.response.status_code})"
                
                return {"success": False, "error_code": error_code, "error_message": friendly_message}
                
            except Exception as e:
                duration_ms = (time.time() - start_time) * 1000
                llm_logger.log_response(
                    request_id=request_id,
                    success=False,
                    duration_ms=duration_ms,
                    error=str(e)
                )
                return {"success": False, "error_code": "LLM_ERROR", "error_message": f"系统错误: {str(e)}"}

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
        Extract structured resume data from raw text and generate questions for missing info.
        """
        template = load_resume_template()

        system_prompt = """你是一个资深的人力资源专家和简历顾问，擅长从非结构化文本中抽取求职简历信息，并识别缺失的关键信息。
你的输出**必须是符合 JSON 语法的字符串**，不能包含任何解释性文字或注释。

**重要分类规则**：
1. **project_experience（项目经历）**：指具体的项目、课题、研究工作、实习项目等
2. **achievements（获奖经历）**：指竞赛获奖、荣誉称号、奖学金等荣誉
3. **certificates（证书）**：指资格证书、认证证书
4. **courses（课程）**：指学习过的专业课程

**不要混淆**：
- "参加XX项目"、"负责XX项目" → 放入 project_experience
- "获得XX奖"、"XX比赛第X名" → 放入 achievements
- "XX证书"、"通过XX考试" → 放入 certificates"""

        target_info = ""
        if target_position:
            target_info += f"\n目标岗位：{target_position}"
        if target_industry:
            target_info += f"\n目标行业：{target_industry}"

        user_prompt = f"""请根据下方原始文本内容，完成两个任务：

**任务1：提取结构化数据**
按照 JSON 模板结构提取信息，如无内容请留空。
{target_info}

**任务2：生成补充问题**
分析提取的数据，找出对于求职简历来说缺失的重要信息，生成追问列表。

**重要提示**：
- 只针对简历中**真正重要但缺失**的信息提问
- 问题要具体、有针对性，便于用户回答
- 每个问题需要指定对应的字段路径（field_path）
- 优先关注：联系方式、教育背景、工作/项目的具体成果和数据

**原始文本**：
{raw_text}

**输出 JSON 格式**：
{{
  "structured_data": {json.dumps(template, ensure_ascii=False)},
  "missing_questions": [
    {{
      "field_path": "basic_info.email",
      "question": "请提供你的常用邮箱地址：",
      "required": true,
      "hint": "例如：example@xxx.com",
      "field_type": "string"
    }},
    {{
      "field_path": "basic_info.phone",
      "question": "请提供你的联系电话：",
      "required": true,
      "hint": "例如：13800000000",
      "field_type": "string"
    }}
  ]
}}

**输出要求**：
1. structured_data 必须包含完整的模板结构
2. missing_questions 数组包含真正缺失的重要信息问题（0-8个）
3. **判断是否需要提问的标准**：
   - 缺少邮箱或电话 → 必须提问
   - 工作/项目经历缺少具体成果或量化数据 → 建议提问
   - 技能没有说明熟练程度 → 可以提问
   - 如果信息确实完整，missing_questions 可以为空数组 []
4. 只输出 JSON，不要有任何解释性文字"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        result = await self._call_llm(messages, temperature=0.2)

        if not result.get("success"):
            return result

        try:
            data = json.loads(result["content"])
            # Ensure the response has the expected structure
            if "structured_data" not in data:
                # If LLM returned flat structure, wrap it
                data = {
                    "structured_data": data,
                    "missing_questions": []
                }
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

    async def optimize_resume_content(
        self,
        request_id: str,
        user_id: str,
        language: str,
        target_position: Optional[str],
        current_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Optimize resume content to be more professional and impactful.
        """
        system_prompt = """你是一个资深的简历优化专家和职业顾问。
你的任务是优化简历内容，使其更加专业、简洁、有针对性，同时保持信息的真实性。

**优化原则**：
1. 使用 STAR 法则（情境-任务-行动-结果）优化工作和项目描述
2. 量化成果，添加具体数据（如百分比、数量、金额等）
3. 使用行业关键词和专业术语
4. 去除冗余表达，保持简洁有力
5. 突出与目标岗位相关的技能和经验
6. 保持原意不变，不要虚构信息

**输出要求**：
- 必须返回合法的 JSON 字符串
- 保持原有数据结构不变
- 只优化描述性文本，不改变基本信息（如日期、名称等）"""

        user_prompt = f"""请优化以下简历内容：

**目标岗位**：{target_position or '未指定'}
**语言**：{language}

**当前简历数据**：
{json.dumps(current_data, ensure_ascii=False, indent=2)}

**请返回优化后的 JSON 数据**，格式与输入相同：
{{
  "summary": "优化后的个人简介（2-4句话，突出核心竞争力）",
  "experience_list": [
    {{
      "company_name": "保持原样",
      "job_title": "保持原样",
      "start_date": "保持原样",
      "end_date": "保持原样",
      "location": "保持原样",
      "description": "优化后的工作描述（使用STAR法则，突出成果）"
    }}
  ],
  "project_list": [
    {{
      "project_name": "保持原样",
      "role": "保持原样",
      "start_date": "保持原样",
      "end_date": "保持原样",
      "description": "优化后的项目描述（突出技术栈和成果）"
    }}
  ],
  "skill_list": [
    {{
      "name": "技能名称（可以重新组织分类）",
      "level": "熟练程度（精通/熟练/熟悉/了解）",
      "years": "使用年限"
    }}
  ]
}}

**注意**：
1. 如果某个字段原本为空，可以保持为空或根据上下文合理补充
2. 技能列表可以重新组织，合并相似技能，使其更加清晰
3. 只输出 JSON，不要有任何解释"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        result = await self._call_llm(messages, temperature=0.3, request_id=request_id)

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
