"""One vocabulary for where a passage or requirement came from. A PDF has physical pages; a Word or text file is stored
in pieces that are not pages (the quota counts characters, DESIGN 4.1), so those are "section N". The rule is
"pdf_page is a page, anything else (including None or an unknown mode) is a section"."""
from __future__ import annotations


def page_label(page_mode: str | None) -> str:
    return "page" if page_mode == "pdf_page" else "section"
