"""Render reviewed text literally in Markdown, without executable/raw HTML."""
import re
def literal(text):
    text=str(text).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    return re.sub(r"([\\\x60*_{}\[\]()#+.!|~-])",r"\\\1",text)
