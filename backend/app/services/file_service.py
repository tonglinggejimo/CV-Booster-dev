import os
import uuid
import imghdr
import base64
import re
from typing import Optional, Tuple
from fastapi import UploadFile
from PIL import Image
from io import BytesIO
from app.core.config import settings


class FileService:
    """Service for handling file uploads, especially avatar images."""

    # Allowed image types and their extensions
    ALLOWED_TYPES = {
        'jpeg': '.jpg',
        'png': '.png',
    }

    # Maximum file size in bytes (2MB)
    MAX_FILE_SIZE = 2 * 1024 * 1024

    # Recommended avatar dimensions (width, height) for ID photo
    RECOMMENDED_SIZE = (295, 413)

    # Maximum dimensions to resize to
    MAX_DIMENSIONS = (600, 800)

    def __init__(self):
        self.upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        self.avatar_dir = os.path.join(self.upload_dir, "avatars")
        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure upload directories exist."""
        os.makedirs(self.avatar_dir, exist_ok=True)

    def _get_user_avatar_dir(self, user_id: str) -> str:
        """Get user-specific avatar directory."""
        user_dir = os.path.join(self.avatar_dir, user_id)
        os.makedirs(user_dir, exist_ok=True)
        return user_dir

    def _validate_image_type(self, file_content: bytes) -> Optional[str]:
        """
        Validate image type using magic bytes.
        Returns the image type if valid, None otherwise.
        """
        image_type = imghdr.what(None, h=file_content)
        if image_type in self.ALLOWED_TYPES:
            return image_type
        return None

    def _validate_file_size(self, file_content: bytes) -> bool:
        """Check if file size is within limit."""
        return len(file_content) <= self.MAX_FILE_SIZE

    def _process_image(self, file_content: bytes) -> Tuple[bytes, str]:
        """
        Process the image: resize if needed, convert to RGB, compress.
        Returns processed image bytes and format.
        """
        img = Image.open(BytesIO(file_content))

        # Convert to RGB if necessary (handles PNG with transparency)
        if img.mode in ('RGBA', 'P'):
            # Create white background for transparent images
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # Resize if image is too large
        width, height = img.size
        max_w, max_h = self.MAX_DIMENSIONS

        if width > max_w or height > max_h:
            # Calculate new size maintaining aspect ratio
            ratio = min(max_w / width, max_h / height)
            new_size = (int(width * ratio), int(height * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        # Save to bytes with compression
        output = BytesIO()
        img.save(output, format='JPEG', quality=85, optimize=True)
        output.seek(0)

        return output.read(), 'jpeg'

    async def upload_avatar(
        self,
        user_id: str,
        profile_id: str,
        file: UploadFile
    ) -> dict:
        """
        Upload and process an avatar image.

        Args:
            user_id: The user's ID
            profile_id: The resume profile ID
            file: The uploaded file

        Returns:
            dict with success status and avatar_url or error message
        """
        try:
            # Read file content
            file_content = await file.read()

            # Validate file size
            if not self._validate_file_size(file_content):
                return {
                    "success": False,
                    "error": f"文件大小超过限制 (最大 {self.MAX_FILE_SIZE // 1024 // 1024}MB)"
                }

            # Validate image type
            image_type = self._validate_image_type(file_content)
            if not image_type:
                return {
                    "success": False,
                    "error": "不支持的图片格式，请上传 JPG 或 PNG 格式"
                }

            # Process image
            processed_content, output_format = self._process_image(file_content)

            # Generate unique filename
            filename = f"{profile_id}_{uuid.uuid4().hex[:8]}.jpg"
            user_dir = self._get_user_avatar_dir(user_id)
            file_path = os.path.join(user_dir, filename)

            # Delete old avatar if exists
            self._delete_user_avatars(user_id, profile_id)

            # Save file
            with open(file_path, 'wb') as f:
                f.write(processed_content)

            # Generate URL
            avatar_url = f"/uploads/avatars/{user_id}/{filename}"

            return {
                "success": True,
                "avatar_url": avatar_url,
                "filename": filename
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"上传失败: {str(e)}"
            }

    def _delete_user_avatars(self, user_id: str, profile_id: str):
        """Delete existing avatars for a specific profile."""
        user_dir = self._get_user_avatar_dir(user_id)
        if os.path.exists(user_dir):
            for filename in os.listdir(user_dir):
                if filename.startswith(f"{profile_id}_"):
                    file_path = os.path.join(user_dir, filename)
                    try:
                        os.remove(file_path)
                    except OSError:
                        pass

    def delete_avatar(self, user_id: str, avatar_url: str) -> dict:
        """
        Delete an avatar file.

        Args:
            user_id: The user's ID
            avatar_url: The avatar URL to delete

        Returns:
            dict with success status
        """
        try:
            if not avatar_url:
                return {"success": True}

            # Extract filename from URL
            # URL format: /uploads/avatars/{user_id}/{filename}
            parts = avatar_url.split('/')
            if len(parts) >= 4 and parts[-2] == user_id:
                filename = parts[-1]
                file_path = os.path.join(self._get_user_avatar_dir(user_id), filename)

                if os.path.exists(file_path):
                    os.remove(file_path)

            return {"success": True}

        except Exception as e:
            return {
                "success": False,
                "error": f"删除失败: {str(e)}"
            }

    def upload_cropped_avatar(
        self,
        user_id: str,
        profile_id: str,
        image_data: str
    ) -> dict:
        """
        Upload a cropped avatar image from base64 data.

        Args:
            user_id: The user's ID
            profile_id: The resume profile ID
            image_data: Base64 encoded image data (with or without data URI prefix)

        Returns:
            dict with success status, avatar_url, and avatar_base64
        """
        try:
            # Parse base64 data - handle data URI format
            # e.g., "data:image/jpeg;base64,/9j/4AAQSkZJRg..."
            if image_data.startswith('data:'):
                # Extract mime type and base64 content
                match = re.match(r'data:image/(jpeg|png|jpg);base64,(.+)', image_data)
                if not match:
                    return {
                        "success": False,
                        "error": "不支持的图片格式，请上传 JPG 或 PNG 格式"
                    }
                base64_content = match.group(2)
            else:
                # Assume raw base64 without prefix
                base64_content = image_data

            # Decode base64
            try:
                file_content = base64.b64decode(base64_content)
            except Exception:
                return {
                    "success": False,
                    "error": "无效的图片数据"
                }

            # Validate file size
            if not self._validate_file_size(file_content):
                return {
                    "success": False,
                    "error": f"文件大小超过限制 (最大 {self.MAX_FILE_SIZE // 1024 // 1024}MB)"
                }

            # Validate image type using magic bytes
            detected_type = self._validate_image_type(file_content)
            if not detected_type:
                return {
                    "success": False,
                    "error": "不支持的图片格式，请上传 JPG 或 PNG 格式"
                }

            # Process image (resize, compress, convert to RGB)
            processed_content, output_format = self._process_image(file_content)

            # Generate unique filename
            filename = f"{profile_id}_{uuid.uuid4().hex[:8]}.jpg"
            user_dir = self._get_user_avatar_dir(user_id)
            file_path = os.path.join(user_dir, filename)

            # Delete old avatar if exists
            self._delete_user_avatars(user_id, profile_id)

            # Save file
            with open(file_path, 'wb') as f:
                f.write(processed_content)

            # Generate URL
            avatar_url = f"/uploads/avatars/{user_id}/{filename}"

            # Generate base64 data URI for direct embedding
            avatar_base64 = f"data:image/jpeg;base64,{base64.b64encode(processed_content).decode('utf-8')}"

            return {
                "success": True,
                "avatar_url": avatar_url,
                "avatar_base64": avatar_base64,
                "filename": filename
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"上传失败: {str(e)}"
            }


# Global instance
file_service = FileService()
