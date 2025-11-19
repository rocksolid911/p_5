"""Document parsing service using IBM Docling."""

from typing import Dict, List, Optional, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ParsedDocument:
    """
    Represents a parsed document with extracted content.

    Attributes:
        text: Full text content.
        pages: List of page dictionaries with text and metadata.
        metadata: Document-level metadata.
        num_pages: Total number of pages.
        doc_type: Document type (pdf, docx, etc.).
    """

    def __init__(
        self,
        text: str,
        pages: List[Dict[str, Any]],
        metadata: Dict[str, Any],
        num_pages: int,
        doc_type: str,
    ):
        self.text = text
        self.pages = pages
        self.metadata = metadata
        self.num_pages = num_pages
        self.doc_type = doc_type


class DoclingParser:
    """
    Service for parsing documents using IBM Docling.

    Supports PDF, DOC, DOCX, TXT, and MD files.
    """

    def __init__(self) -> None:
        """Initialize the Docling parser."""
        self.supported_extensions = [".pdf", ".doc", ".docx", ".txt", ".md"]

    def parse_document(self, file_path: str) -> ParsedDocument:
        """
        Parse a document file and extract structured content.

        Args:
            file_path: Path to the document file.

        Returns:
            ParsedDocument object with extracted content.

        Raises:
            ValueError: If file type is not supported.
            RuntimeError: If parsing fails.
        """
        path = Path(file_path)

        if not path.exists():
            raise ValueError(f"File not found: {file_path}")

        extension = path.suffix.lower()
        if extension not in self.supported_extensions:
            raise ValueError(
                f"Unsupported file type: {extension}. "
                f"Supported types: {', '.join(self.supported_extensions)}"
            )

        try:
            if extension == ".pdf":
                return self._parse_pdf(file_path)
            elif extension in [".doc", ".docx"]:
                return self._parse_docx(file_path)
            elif extension in [".txt", ".md"]:
                return self._parse_text(file_path)
            else:
                raise ValueError(f"Unsupported extension: {extension}")
        except Exception as e:
            logger.error(f"Failed to parse document {file_path}: {e}")
            raise RuntimeError(f"Document parsing failed: {e}")

    def _parse_pdf(self, file_path: str) -> ParsedDocument:
        """
        Parse a PDF file using Docling.

        Args:
            file_path: Path to PDF file.

        Returns:
            ParsedDocument object.
        """
        try:
            from docling.document_converter import DocumentConverter

            # Initialize Docling converter
            converter = DocumentConverter()

            # Convert the document
            result = converter.convert(file_path)

            # Extract pages
            pages = []
            full_text = []

            # Process the document structure
            if hasattr(result, "document") and result.document:
                doc = result.document

                # Extract text from document
                if hasattr(doc, "export_to_markdown"):
                    text_content = doc.export_to_markdown()
                    full_text.append(text_content)

                # Try to extract page-level information
                page_num = 1
                for item in doc.iterate_items():
                    if hasattr(item, "text") and item.text:
                        pages.append(
                            {
                                "page_number": page_num,
                                "text": item.text,
                                "type": getattr(item, "label", "text"),
                            }
                        )
                    page_num += 1

            num_pages = len(pages) if pages else 1
            text = "\n\n".join(full_text) if full_text else ""

            return ParsedDocument(
                text=text,
                pages=pages if pages else [{"page_number": 1, "text": text}],
                metadata={"source": file_path, "type": "pdf"},
                num_pages=num_pages,
                doc_type="pdf",
            )

        except ImportError:
            logger.warning(
                "Docling not available, falling back to basic PDF extraction"
            )
            return self._parse_pdf_fallback(file_path)
        except Exception as e:
            logger.error(f"Docling PDF parsing failed: {e}, using fallback")
            return self._parse_pdf_fallback(file_path)

    def _parse_pdf_fallback(self, file_path: str) -> ParsedDocument:
        """
        Fallback PDF parser using PyPDF2.

        Args:
            file_path: Path to PDF file.

        Returns:
            ParsedDocument object.
        """
        try:
            import PyPDF2

            pages = []
            full_text = []

            with open(file_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                num_pages = len(pdf_reader.pages)

                for page_num, page in enumerate(pdf_reader.pages, 1):
                    text = page.extract_text()
                    pages.append({"page_number": page_num, "text": text})
                    full_text.append(text)

            return ParsedDocument(
                text="\n\n".join(full_text),
                pages=pages,
                metadata={"source": file_path, "type": "pdf"},
                num_pages=num_pages,
                doc_type="pdf",
            )
        except ImportError:
            raise RuntimeError(
                "Neither Docling nor PyPDF2 is available. "
                "Please install: pip install docling or pip install PyPDF2"
            )

    def _parse_docx(self, file_path: str) -> ParsedDocument:
        """
        Parse a DOCX file using Docling or python-docx.

        Args:
            file_path: Path to DOCX file.

        Returns:
            ParsedDocument object.
        """
        try:
            from docling.document_converter import DocumentConverter

            converter = DocumentConverter()
            result = converter.convert(file_path)

            pages = []
            full_text = []

            if hasattr(result, "document") and result.document:
                doc = result.document

                if hasattr(doc, "export_to_markdown"):
                    text_content = doc.export_to_markdown()
                    full_text.append(text_content)

                # Extract structured content
                for item in doc.iterate_items():
                    if hasattr(item, "text") and item.text:
                        pages.append(
                            {"page_number": 1, "text": item.text, "type": "paragraph"}
                        )

            text = "\n\n".join(full_text) if full_text else ""

            return ParsedDocument(
                text=text,
                pages=pages if pages else [{"page_number": 1, "text": text}],
                metadata={"source": file_path, "type": "docx"},
                num_pages=1,
                doc_type="docx",
            )

        except ImportError:
            logger.warning("Docling not available, using python-docx")
            return self._parse_docx_fallback(file_path)
        except Exception as e:
            logger.error(f"Docling DOCX parsing failed: {e}, using fallback")
            return self._parse_docx_fallback(file_path)

    def _parse_docx_fallback(self, file_path: str) -> ParsedDocument:
        """
        Fallback DOCX parser using python-docx.

        Args:
            file_path: Path to DOCX file.

        Returns:
            ParsedDocument object.
        """
        try:
            import docx

            doc = docx.Document(file_path)
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            text = "\n\n".join(paragraphs)

            pages = [{"page_number": 1, "text": text}]

            return ParsedDocument(
                text=text,
                pages=pages,
                metadata={"source": file_path, "type": "docx"},
                num_pages=1,
                doc_type="docx",
            )
        except ImportError:
            raise RuntimeError(
                "Neither Docling nor python-docx is available. "
                "Please install: pip install docling or pip install python-docx"
            )

    def _parse_text(self, file_path: str) -> ParsedDocument:
        """
        Parse a plain text or markdown file.

        Args:
            file_path: Path to text file.

        Returns:
            ParsedDocument object.
        """
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        extension = Path(file_path).suffix.lower()

        pages = [{"page_number": 1, "text": text}]

        return ParsedDocument(
            text=text,
            pages=pages,
            metadata={"source": file_path, "type": extension[1:]},
            num_pages=1,
            doc_type=extension[1:],
        )
