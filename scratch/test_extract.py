import sys
import asyncio
from backend.agents.skills.artifact_generator import extract_artifact_from_text

res1 = extract_artifact_from_text('<artifact id="1" type="html" title="Test"><h1>Hello</h1></artifact>', mode="artifact")
print("Test 1 (XML Tag):", res1)

res2 = extract_artifact_from_text('```html\n<div>Test Component</div>\n```', mode="artifact")
print("Test 2 (Codeblock):", res2)

res3 = extract_artifact_from_text('<artifact id="2" type="html" title="Unclosed"><h2>Title</h2><p>Unclosed body text', mode="artifact")
print("Test 3 (Unclosed Tag):", res3)

res4 = extract_artifact_from_text('Here is a generated component text without tags for artifact mode', mode="artifact")
print("Test 4 (Fallback text):", res4)
