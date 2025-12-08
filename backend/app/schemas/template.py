from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class TemplateResponse(BaseModel):
    """Template info response"""
    template_id: str
    name: str
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    supported_language: str
    tags: List[str] = []
    version: int
    status: str
    layout_config: Dict[str, Any] = {}

    class Config:
        from_attributes = True


class TemplateListResponse(BaseModel):
    """Template list response"""
    list: List[TemplateResponse]
    total: int


# Document generation schemas
class GenerateDocumentRequest(BaseModel):
    """Generate resume document request"""
    profile_id: str
    template_id: str
    options: Optional[Dict[str, Any]] = None


class GenerateDocumentResponse(BaseModel):
    """Generate document response"""
    doc_id: str
    preview_html: str


class DocumentResponse(BaseModel):
    """Document info response"""
    doc_id: str
    profile_id: str
    template_id: str
    status: str
    render_data: Dict[str, Any]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class DocumentListItem(BaseModel):
    """Document list item"""
    doc_id: str
    template_id: str
    status: str
    created_at: Optional[str] = None


class DocumentListResponse(BaseModel):
    """Document list response"""
    list: List[DocumentListItem]
    total: int


# Internal template service schemas
class TemplateRenderRequest(BaseModel):
    """Request to template render service"""
    request_id: str
    template_id: str
    profile_data: Dict[str, Any]
    options: Optional[Dict[str, Any]] = None


class TemplateRenderResponse(BaseModel):
    """Response from template render service"""
    success: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class PDFExportRequest(BaseModel):
    """Request to PDF export service"""
    request_id: str
    html: str
    options: Optional[Dict[str, Any]] = None


class PDFExportResponse(BaseModel):
    """Response from PDF export service"""
    success: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
