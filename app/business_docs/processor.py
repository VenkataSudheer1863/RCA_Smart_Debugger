import os
import re
from typing import List
from fastapi import UploadFile
import logging
from app.config import settings
from app.database.models import SessionLocal, BusinessRule

logger = logging.getLogger(__name__)

# Supported extensions
SUPPORTED_EXTENSIONS = {
    '.pdf', '.docx', '.doc', '.txt', '.md', '.mmd',
    '.csv', '.xlsx', '.xls', '.rtf', '.html', '.htm'
}

async def process_business_docs(files: List[UploadFile], project_name: str = None) -> dict:
    """Process business documents and extract rules with enhanced parsing"""
    if project_name:
        from app.project_manager import project_manager
        docs_dir = project_manager.get_project_docs_dir(project_name)
    else:
        docs_dir = settings.docs_dir

    os.makedirs(docs_dir, exist_ok=True)

    rules_count = 0

    for file in files:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in SUPPORTED_EXTENSIONS:
            logger.warning(f"Skipping unsupported file type: {file.filename}")
            continue

        file_path = os.path.join(docs_dir, file.filename)
        with open(file_path, 'wb') as f:
            content = await file.read()
            f.write(content)

        text = extract_text(file_path)
        if not text.strip():
            logger.warning(f"No text extracted from {file.filename}")
            continue

        rules = extract_business_rules_enhanced(text, file.filename)
        save_business_rules(rules, project_name)
        rules_count += len(rules)
        logger.info(f"[{project_name or 'global'}] {file.filename}: extracted {len(rules)} rules")

    logger.info(f"[{project_name or 'global'}] Total rules extracted: {rules_count}")
    return {"rules_count": rules_count}


def extract_text(file_path: str) -> str:
    """Extract plain text from various document formats"""
    ext = os.path.splitext(file_path)[1].lower()

    try:
        # ── PDF ──────────────────────────────────────────────────────────────
        if ext == '.pdf':
            import PyPDF2
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                parts = []
                for page in reader.pages:
                    t = page.extract_text()
                    if t:
                        parts.append(t)
                return "\n".join(parts)

        # ── DOCX ─────────────────────────────────────────────────────────────
        elif ext == '.docx':
            from docx import Document
            doc = Document(file_path)
            parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    parts.append(para.text)
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        parts.append(row_text)
            return "\n".join(parts)

        # ── DOC (legacy Word) ─────────────────────────────────────────────────
        elif ext == '.doc':
            # Try antiword first, fall back to textract
            try:
                import subprocess
                result = subprocess.run(
                    ['antiword', file_path],
                    capture_output=True, text=True, timeout=30
                )
                if result.returncode == 0 and result.stdout.strip():
                    return result.stdout
            except (FileNotFoundError, Exception):
                pass
            # Fallback: read raw bytes and decode printable ASCII
            with open(file_path, 'rb') as f:
                raw = f.read()
            text = raw.decode('latin-1', errors='ignore')
            # Strip non-printable chars
            printable = re.sub(r'[^\x20-\x7e\n\r\t]', ' ', text)
            return re.sub(r' {3,}', ' ', printable)

        # ── Plain text / Markdown / Mermaid ───────────────────────────────────
        elif ext in ('.txt', '.md', '.mmd'):
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()

        # ── RTF ───────────────────────────────────────────────────────────────
        elif ext == '.rtf':
            try:
                from striprtf.striprtf import rtf_to_text
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    return rtf_to_text(f.read())
            except ImportError:
                # Fallback: strip RTF control words with regex
                with open(file_path, 'r', encoding='latin-1', errors='replace') as f:
                    raw = f.read()
                text = re.sub(r'\\[a-z]+\d* ?', ' ', raw)
                text = re.sub(r'[{}]', '', text)
                return text.strip()

        # ── HTML / HTM ────────────────────────────────────────────────────────
        elif ext in ('.html', '.htm'):
            try:
                from bs4 import BeautifulSoup
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    soup = BeautifulSoup(f.read(), 'html.parser')
                return soup.get_text(separator='\n')
            except ImportError:
                # Fallback: strip HTML tags with regex
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    raw = f.read()
                return re.sub(r'<[^>]+>', ' ', raw)

        # ── CSV ───────────────────────────────────────────────────────────────
        elif ext == '.csv':
            import csv
            parts = []
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                reader = csv.reader(f)
                for row in reader:
                    line = " | ".join(cell.strip() for cell in row if cell.strip())
                    if line:
                        parts.append(line)
            return "\n".join(parts)

        # ── XLSX / XLS ────────────────────────────────────────────────────────
        elif ext in ('.xlsx', '.xls'):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
                parts = []
                for sheet in wb.worksheets:
                    parts.append(f"Sheet: {sheet.title}")
                    for row in sheet.iter_rows(values_only=True):
                        cells = [str(c) for c in row if c is not None and str(c).strip()]
                        if cells:
                            parts.append(" | ".join(cells))
                return "\n".join(parts)
            except ImportError:
                logger.warning("openpyxl not installed; cannot read xlsx files")
                return ""

    except Exception as e:
        logger.error(f"Error extracting text from {file_path}: {e}")
        return ""

    return ""


def extract_business_rules_enhanced(text: str, source_doc: str) -> List[dict]:
    """Extract business rules from document text"""
    rules = []

    rule_patterns = [
        r'(?:must|should|shall|required to|needs to|has to)\s+(.+?)(?:\.|$)',
        r'(?:business rule|requirement|constraint|validation):\s*(.+?)(?:\n|$)',
        r'(?:if|when|whenever)\s+(.+?)\s+(?:then|must|should)\s+(.+?)(?:\.|$)',
        r'(?:validation|check|verify|ensure)\s+(?:that\s+)?(.+?)(?:\.|$)',
        r'(?:not allowed|prohibited|forbidden|restricted)\s+(.+?)(?:\.|$)',
    ]

    sections = split_into_sections(text)

    for section_title, section_content in sections:
        category = categorize_section(section_title)
        section_rules = []

        for pattern in rule_patterns:
            for match in re.finditer(pattern, section_content, re.IGNORECASE | re.MULTILINE):
                rule_text = match.group(0).strip()
                if len(rule_text) > 20:
                    section_rules.append({
                        "rule_text": rule_text,
                        "source_document": source_doc,
                        "category": category,
                        "section": section_title,
                    })

        if not section_rules:
            for para in extract_paragraphs(section_content):
                if is_likely_business_rule(para):
                    section_rules.append({
                        "rule_text": para,
                        "source_document": source_doc,
                        "category": category,
                        "section": section_title,
                    })

        rules.extend(section_rules)

    # Deduplicate
    unique_rules = []
    seen = set()
    for rule in rules:
        key = rule["rule_text"].lower().strip()
        if key not in seen and len(key) > 20:
            seen.add(key)
            unique_rules.append(rule)

    return unique_rules


def split_into_sections(text: str) -> List[tuple]:
    """Split document into sections based on headers"""
    sections = []
    header_pattern = r'^(?:#{1,6}\s+(.+)|(\d+\.?\s+[A-Z].+)|([A-Z][A-Z\s]{4,}))$'

    lines = text.split('\n')
    current_section = "Introduction"
    current_content = []

    for line in lines:
        match = re.match(header_pattern, line.strip())
        if match:
            if current_content:
                sections.append((current_section, '\n'.join(current_content)))
            current_section = (match.group(1) or match.group(2) or match.group(3) or "").strip()
            current_content = []
        else:
            if line.strip():
                current_content.append(line)

    if current_content:
        sections.append((current_section, '\n'.join(current_content)))

    return sections if sections else [("General", text)]


def categorize_section(section_title: str) -> str:
    title_lower = section_title.lower()
    categories = {
        "validation":     ["validation", "verify", "check", "constraint"],
        "security":       ["security", "authentication", "authorization", "access"],
        "business_logic": ["business", "logic", "rule", "process", "workflow"],
        "data":           ["data", "database", "storage", "persistence"],
        "integration":    ["integration", "api", "interface", "external"],
        "performance":    ["performance", "optimization", "speed", "efficiency"],
        "compliance":     ["compliance", "regulation", "legal", "audit"],
    }
    for category, keywords in categories.items():
        if any(kw in title_lower for kw in keywords):
            return category
    return "general"


def extract_paragraphs(text: str) -> List[str]:
    paragraphs = []
    current_para = []
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            if current_para:
                para_text = ' '.join(current_para)
                if len(para_text) > 30:
                    paragraphs.append(para_text)
                current_para = []
        else:
            current_para.append(line)
    if current_para:
        para_text = ' '.join(current_para)
        if len(para_text) > 30:
            paragraphs.append(para_text)
    return paragraphs


def is_likely_business_rule(text: str) -> bool:
    rule_indicators = [
        'must', 'should', 'shall', 'required', 'mandatory',
        'not allowed', 'prohibited', 'forbidden',
        'validation', 'verify', 'check', 'ensure',
        'if', 'when', 'whenever', 'then',
        'business rule', 'constraint', 'requirement',
    ]
    text_lower = text.lower()
    has_indicator = any(ind in text_lower for ind in rule_indicators)
    word_count = len(text.split())
    appropriate_length = 5 <= word_count <= 100
    not_header = not (text.isupper() or text.endswith(':'))
    return has_indicator and appropriate_length and not_header


def save_business_rules(rules: List[dict], project_name: str = None):
    if project_name:
        from app.database.project_db import project_db
        db = project_db.get_session(project_name)
    else:
        db = SessionLocal()
    try:
        for rule in rules:
            db.add(BusinessRule(**rule))
        db.commit()
    finally:
        db.close()
