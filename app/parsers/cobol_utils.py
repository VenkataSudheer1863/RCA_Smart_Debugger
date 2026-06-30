"""
COBOL Utilities - Copybook resolution, dependency tracking, and data definition extraction
"""
import os
import re
import logging
from typing import Dict, List, Optional, Set, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)

# Regex for COPY statements:  COPY <copybook-name>. or COPY <name> OF <library>.
_COPY_RE = re.compile(
    r'COPY\s+([\w-]+)(?:\s+OF\s+([\w-]+))?\s*\.',
    re.IGNORECASE,
)

# Copybook file extensions (case-insensitive match handled at search time)
_COPYBOOK_EXTENSIONS = {'.cpy', '.cbl', '.cob', '.copy', '.cpb'}

# Data definition: level number followed by name and optional PIC clause
_DATA_DEF_RE = re.compile(
    r'^\s{0,6}\s*(\d{2})\s+([\w-]+)\s*(.*?)\.\s*$',
    re.IGNORECASE | re.MULTILINE,
)


class CopybookResolver:
    """Resolve COPY statements in COBOL source to actual copybook files."""

    def __init__(self, repo_path: str):
        self.repo_path = repo_path
        # Map lowercase copybook name → list of absolute file paths found in the repo
        self._copybook_index: Dict[str, List[str]] = {}
        self._index_built = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build_index(self) -> None:
        """Walk the repository and index all copybook files by stem name."""
        self._copybook_index.clear()
        for root, dirs, files in os.walk(self.repo_path):
            # Skip non-code directories
            dirs[:] = [d for d in dirs if d not in {
                'node_modules', '.git', '__pycache__', 'venv', 'env',
                '.venv', 'build', 'dist', 'target', '.idea', '.vscode',
                'listing', 'listings', 'spool', 'loadlib', 'objlib',
            }]
            for fname in files:
                ext = os.path.splitext(fname)[1].lower()
                if ext in _COPYBOOK_EXTENSIONS:
                    stem = Path(fname).stem.upper()
                    full = os.path.join(root, fname)
                    self._copybook_index.setdefault(stem, []).append(full)
        self._index_built = True
        logger.info(
            "Copybook index built: %d unique names across %d files",
            len(self._copybook_index),
            sum(len(v) for v in self._copybook_index.values()),
        )

    def find_copy_statements(self, source_code: str) -> List[Dict[str, str]]:
        """Return a list of COPY references found in *source_code*.

        Each dict has keys: ``name`` (copybook name), ``library`` (may be ``None``),
        and ``resolved_path`` (absolute path or ``None`` if not found).
        """
        if not self._index_built:
            self.build_index()

        results: List[Dict[str, str]] = []
        for m in _COPY_RE.finditer(source_code):
            name = m.group(1).upper()
            library = m.group(2).upper() if m.group(2) else None
            resolved = self._resolve(name, library)
            results.append({
                'name': name,
                'library': library,
                'resolved_path': resolved,
            })
        return results

    def get_dependency_map(self, repo_path: str = None) -> Dict[str, List[str]]:
        """Build a mapping of COBOL program file → list of copybook names it uses."""
        search_path = repo_path or self.repo_path
        if not self._index_built:
            self.build_index()

        dep_map: Dict[str, List[str]] = {}
        cobol_exts = {'.cbl', '.cob', '.pco', '.sqb'}
        for root, dirs, files in os.walk(search_path):
            dirs[:] = [d for d in dirs if d not in {
                'node_modules', '.git', '__pycache__', 'venv', 'env',
                '.venv', 'build', 'dist', 'target', '.idea', '.vscode',
                'listing', 'listings', 'spool', 'loadlib', 'objlib',
            }]
            for fname in files:
                ext = os.path.splitext(fname)[1].lower()
                if ext in cobol_exts:
                    fpath = os.path.join(root, fname)
                    try:
                        with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                        copies = [c['name'] for c in self.find_copy_statements(content)]
                        if copies:
                            dep_map[fpath] = copies
                    except Exception as e:
                        logger.warning("Could not read %s: %s", fpath, e)
        return dep_map

    def expand_copybooks(self, source_code: str, max_depth: int = 10) -> str:
        """Inline-expand all COPY statements in *source_code*.

        Recursively expands up to *max_depth* levels to handle nested copybooks.
        """
        if not self._index_built:
            self.build_index()
        return self._expand(source_code, depth=0, max_depth=max_depth, seen=set())

    def extract_data_definitions(self, code: str) -> List[Dict[str, str]]:
        """Extract COBOL data definitions (level numbers + PIC clauses) from code."""
        definitions: List[Dict[str, str]] = []
        for m in _DATA_DEF_RE.finditer(code):
            level = m.group(1)
            name = m.group(2)
            rest = m.group(3).strip()
            pic_match = re.search(r'PIC\s+(\S+)', rest, re.IGNORECASE)
            pic = pic_match.group(1) if pic_match else None
            definitions.append({
                'level': level,
                'name': name,
                'pic': pic,
                'clause': rest[:200] if rest else None,
            })
        return definitions

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve(self, name: str, library: Optional[str]) -> Optional[str]:
        """Resolve a copybook name to a file path in the index."""
        candidates = self._copybook_index.get(name)
        if not candidates:
            return None
        if len(candidates) == 1:
            return candidates[0]
        # If a library hint is provided, prefer a path containing that directory name
        if library:
            for c in candidates:
                if library.lower() in c.lower():
                    return c
        # Fall back to first match
        return candidates[0]

    def _expand(self, code: str, depth: int, max_depth: int, seen: Set[str]) -> str:
        """Recursively expand COPY statements."""
        if depth >= max_depth:
            return code

        def _replacer(m: re.Match) -> str:
            name = m.group(1).upper()
            library = m.group(2).upper() if m.group(2) else None
            if name in seen:
                return f"      * COPY {name} (circular reference skipped)"
            resolved = self._resolve(name, library)
            if not resolved:
                return m.group(0)  # Leave unresolved COPY as-is
            try:
                with open(resolved, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                seen.add(name)
                expanded = self._expand(content, depth + 1, max_depth, seen)
                seen.discard(name)
                return expanded
            except Exception:
                return m.group(0)

        return _COPY_RE.sub(_replacer, code)
