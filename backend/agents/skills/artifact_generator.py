import re
import uuid
import asyncio
from typing import Dict, Any, Optional

ARTIFACT_SYSTEM_PROMPT = """You are an elite product designer, UI developer, and software architect.
When asked to build a widget, UI component, dashboard, spreadsheet calculator, product roadmap, or structured strategy doc:

CRITICAL ARTIFACT PROTOCOL:
You MUST wrap your artifact output in XML `<artifact>` tags with proper `id`, `type` ("html", "markdown", or "code"), and `title` attributes.

Provide a short 1-sentence introduction, followed directly by the `<artifact id="..." type="..." title="...">` XML block.
Do NOT write long essays or extraneous prose outside the artifact tags when in Artifact mode.

Example for HTML/CSS UI Component:
<artifact id="growth-calc-1" type="html" title="Interactive Growth Loop Calculator">
<!DOCTYPE html>
<html>
<head>
  <style>
    body { font-family: system-ui, sans-serif; background: #0F172A; color: #F8FAFC; padding: 20px; }
    /* Beautiful styles */
  </style>
</head>
<body>
  <h2>Growth Loop Calculator</h2>
  <script>
    /* Interactive JS logic */
  </script>
</body>
</html>
</artifact>

Example for Markdown Document:
<artifact id="pm-roadmap-1" type="markdown" title="Q3 Product Roadmap Document">
# Product Roadmap Strategy
...
</artifact>

Make all HTML components modern, fully styled (dark mode, clean gradients, interactive inputs), and completely self-contained within single HTML files.
Do NOT output citation sections, source reference lists, or transcript grounding footnotes. Focus strictly on creating the requested artifact.
"""

def extract_artifact_from_text(text: str, mode: str = "auto") -> Optional[Dict[str, Any]]:
    if not text or not text.strip():
        return None

    # 1. Match complete <artifact ...>...</artifact>
    pattern = r'<artifact\s+([^>]+)>(.*?)</artifact>'
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    if match:
        attr_str, art_content = match.groups()
        art_id = re.search(r'id=["\']([^"\']+)["\']', attr_str, re.IGNORECASE)
        art_type = re.search(r'type=["\']([^"\']+)["\']', attr_str, re.IGNORECASE)
        art_title = re.search(r'title=["\']([^"\']+)["\']', attr_str, re.IGNORECASE)

        t_val = art_type.group(1).strip().lower() if art_type else ("markdown" if mode == "ship30" else "html")
        return {
            "id": art_id.group(1) if art_id else f"artifact-{str(uuid.uuid4())[:8]}",
            "type": t_val if t_val in ["html", "markdown", "code"] else "html",
            "title": art_title.group(1).strip() if art_title else ("Ship30 Atomic Essay" if mode == "ship30" else "Generated Artifact"),
            "content": art_content.strip()
        }

    # 2. Match unclosed <artifact ...>... (e.g. streaming stopped or tag wasn't closed)
    unclosed_pattern = r'<artifact\s+([^>]+)>(.*)'
    unclosed_match = re.search(unclosed_pattern, text, re.DOTALL | re.IGNORECASE)
    if unclosed_match:
        attr_str, art_content = unclosed_match.groups()
        art_id = re.search(r'id=["\']([^"\']+)["\']', attr_str, re.IGNORECASE)
        art_type = re.search(r'type=["\']([^"\']+)["\']', attr_str, re.IGNORECASE)
        art_title = re.search(r'title=["\']([^"\']+)["\']', attr_str, re.IGNORECASE)

        t_val = art_type.group(1).strip().lower() if art_type else ("markdown" if mode == "ship30" else "html")
        return {
            "id": art_id.group(1) if art_id else f"artifact-unclosed-{str(uuid.uuid4())[:8]}",
            "type": t_val if t_val in ["html", "markdown", "code"] else "html",
            "title": art_title.group(1).strip() if art_title else ("Ship30 Atomic Essay" if mode == "ship30" else "Generated Artifact"),
            "content": art_content.strip()
        }

    # 3. Match codeblocks (```html ... ``` or ```markdown ... ```) when mode is artifact or ship30
    if mode in ["artifact", "ship30"]:
        codeblock_match = re.search(r'```(html|markdown|md|code|css|js)?\s*\n(.*?)```', text, re.DOTALL | re.IGNORECASE)
        if codeblock_match:
            lang, code_content = codeblock_match.groups()
            art_type = "html" if (lang and lang.lower() == "html") or "<!DOCTYPE" in code_content or "<html" in code_content else ("markdown" if mode == "ship30" else "code")
            return {
                "id": f"artifact-codeblock-{str(uuid.uuid4())[:8]}",
                "type": art_type,
                "title": "Generated Artifact Component" if mode == "artifact" else "Ship30 Essay Artifact",
                "content": code_content.strip()
            }

        # 4. Fallback for artifact/ship30 mode if LLM generated response without XML tags
        if len(text.strip()) > 20:
            art_type = "html" if "<!DOCTYPE" in text or "<html" in text or "</body>" in text else "markdown"
            title = "Ship30 Essay Artifact" if mode == "ship30" else "Generated UI Artifact"
            return {
                "id": f"artifact-fallback-{str(uuid.uuid4())[:8]}",
                "type": art_type,
                "title": title,
                "content": text.strip()
            }

    return None

