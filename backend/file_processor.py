import os
import mimetypes
from typing import Tuple, Optional
import PyPDF2
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from PIL import Image
import tempfile


class FileProcessor:
    """Handles extraction of text content from various file types"""
    
    SUPPORTED_TYPES = {
        # Text files
        'text/plain': '.txt',
        'text/markdown': '.md',
        'text/csv': '.csv',
        
        # Microsoft Office
        'application/pdf': '.pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
        'application/msword': '.doc',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': '.xlsx',
        'application/vnd.ms-excel': '.xls',
        'application/vnd.openxmlformats-officedocument.presentationml.presentation': '.pptx',
        'application/vnd.ms-powerpoint': '.ppt',
        
        # Images (for future OCR)
        'image/jpeg': '.jpg',
        'image/png': '.png',
        'image/gif': '.gif',
        'image/bmp': '.bmp',
        'image/tiff': '.tiff'
    }
    
    @classmethod
    def get_file_type(cls, filename: str, file_content: bytes) -> Tuple[str, Optional[str]]:
        """Detect file type from filename and content"""
        # Try to guess from filename
        mime_type, _ = mimetypes.guess_type(filename)
        
        # If we can't determine from filename, try content-based detection
        if not mime_type:
            # Basic content-based detection
            if file_content.startswith(b'%PDF'):
                mime_type = 'application/pdf'
            elif file_content.startswith(b'PK'):  # ZIP-based formats (docx, xlsx, pptx)
                if filename.lower().endswith('.docx'):
                    mime_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                elif filename.lower().endswith('.xlsx'):
                    mime_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                elif filename.lower().endswith('.pptx'):
                    mime_type = 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
            elif file_content.startswith((b'\x89PNG', b'\xff\xd8\xff')):  # PNG or JPEG
                if file_content.startswith(b'\x89PNG'):
                    mime_type = 'image/png'
                else:
                    mime_type = 'image/jpeg'
        
        extension = cls.SUPPORTED_TYPES.get(mime_type)
        return mime_type, extension
    
    @classmethod
    def is_supported(cls, filename: str, file_content: bytes) -> bool:
        """Check if file type is supported"""
        mime_type, _ = cls.get_file_type(filename, file_content)
        return mime_type in cls.SUPPORTED_TYPES
    
    @classmethod
    def extract_text(cls, filename: str, file_content: bytes) -> Tuple[str, dict]:
        """
        Extract text from file content
        Returns: (extracted_text, metadata)
        """
        mime_type, extension = cls.get_file_type(filename, file_content)
        
        if not cls.is_supported(filename, file_content):
            raise ValueError(f"Unsupported file type: {mime_type}")
        
        metadata = {
            'filename': filename,
            'mime_type': mime_type,
            'file_size': len(file_content),
            'extension': extension
        }
        
        try:
            if mime_type == 'text/plain' or mime_type == 'text/markdown' or mime_type == 'text/csv':
                text = cls._extract_text_file(file_content)
            elif mime_type == 'application/pdf':
                text = cls._extract_pdf(file_content)
            elif 'wordprocessingml.document' in mime_type:  # .docx
                text = cls._extract_docx(file_content)
            elif 'spreadsheetml.sheet' in mime_type:  # .xlsx
                text = cls._extract_xlsx(file_content)
            elif 'presentationml.presentation' in mime_type:  # .pptx
                text = cls._extract_pptx(file_content)
            elif mime_type.startswith('image/'):
                text = cls._extract_image(file_content, filename)
            else:
                raise ValueError(f"Handler not implemented for: {mime_type}")
            
            metadata['word_count'] = len(text.split())
            metadata['char_count'] = len(text)
            
            return text, metadata
            
        except Exception as e:
            raise Exception(f"Error extracting text from {filename}: {str(e)}")
    
    @staticmethod
    def _extract_text_file(file_content: bytes) -> str:
        """Extract text from plain text files"""
        try:
            # Try UTF-8 first
            return file_content.decode('utf-8')
        except UnicodeDecodeError:
            # Fallback to latin-1 or other encodings
            try:
                return file_content.decode('latin-1')
            except:
                return file_content.decode('utf-8', errors='ignore')
    
    @staticmethod
    def _extract_pdf(file_content: bytes) -> str:
        """Extract text from PDF files"""
        with tempfile.NamedTemporaryFile() as temp_file:
            temp_file.write(file_content)
            temp_file.flush()
            
            text = ""
            with open(temp_file.name, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
            
            return text.strip()
    
    @staticmethod
    def _extract_docx(file_content: bytes) -> str:
        """Extract text from DOCX files"""
        with tempfile.NamedTemporaryFile(suffix='.docx') as temp_file:
            temp_file.write(file_content)
            temp_file.flush()
            
            doc = Document(temp_file.name)
            text = ""
            
            # Extract text from paragraphs
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
                    text += "\n"
            
            return text.strip()
    
    @staticmethod
    def _extract_xlsx(file_content: bytes) -> str:
        """Extract text from XLSX files"""
        with tempfile.NamedTemporaryFile(suffix='.xlsx') as temp_file:
            temp_file.write(file_content)
            temp_file.flush()
            
            workbook = load_workbook(temp_file.name, data_only=True)
            text = ""
            
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                text += f"=== Sheet: {sheet_name} ===\n"
                
                for row in sheet.iter_rows(values_only=True):
                    row_text = []
                    for cell in row:
                        if cell is not None:
                            row_text.append(str(cell))
                    if row_text:
                        text += " | ".join(row_text) + "\n"
                text += "\n"
            
            return text.strip()
    
    @staticmethod
    def _extract_pptx(file_content: bytes) -> str:
        """Extract text from PPTX files"""
        with tempfile.NamedTemporaryFile(suffix='.pptx') as temp_file:
            temp_file.write(file_content)
            temp_file.flush()
            
            presentation = Presentation(temp_file.name)
            text = ""
            
            for slide_num, slide in enumerate(presentation.slides, 1):
                text += f"=== Slide {slide_num} ===\n"
                
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"
                
                text += "\n"
            
            return text.strip()
    
    @staticmethod
    def _extract_image(file_content: bytes, filename: str) -> str:
        """Placeholder for image text extraction (OCR)"""
        # For now, return a placeholder message
        # TODO: Implement OCR using easyocr or similar
        return f"[IMAGE FILE: {filename}] - OCR text extraction not yet implemented. File contains image data that could be processed with OCR."


# Utility functions for the main application
def process_uploaded_file(filename: str, file_content: bytes) -> Tuple[str, dict]:
    """
    Process an uploaded file and extract its text content
    
    Args:
        filename: Original filename
        file_content: Raw file bytes
        
    Returns:
        Tuple of (extracted_text, metadata)
    """
    return FileProcessor.extract_text(filename, file_content)


def get_supported_file_types() -> dict:
    """Get dictionary of supported file types"""
    return FileProcessor.SUPPORTED_TYPES


def is_file_supported(filename: str, file_content: bytes) -> bool:
    """Check if a file is supported for processing"""
    return FileProcessor.is_supported(filename, file_content)