from typing import List, Dict, Any, AsyncGenerator, Tuple
from backend.agents.llm_factory import LLMFactory
from backend.agents.skills.qa_transcript import QA_SYSTEM_PROMPT, prepare_qa_context
from backend.agents.skills.ship30for30 import SHIP30_SYSTEM_PROMPT, prepare_ship30_prompt
from backend.agents.skills.artifact_generator import ARTIFACT_SYSTEM_PROMPT, extract_artifact_from_text

class AgentRouter:
    @staticmethod
    def detect_skill_mode(query: str, requested_mode: str = "auto") -> str:
        if requested_mode in ["qa", "ship30", "artifact"]:
            return requested_mode

        q_lower = query.lower()

        # Ship30for30 Essay indicators
        if any(k in q_lower for k in ["essay", "ship30", "ship 30", "article", "post", "blog", "write a piece"]):
            return "ship30"

        # Artifact / Code / UI indicators
        if any(k in q_lower for k in ["artifact", "html", "calculator", "dashboard", "component", "code", "widget", "template", "spreadsheet"]):
            return "artifact"

        # Default to Grounded Podcast Q&A
        return "qa"

    @staticmethod
    async def process_chat(
        query: str,
        chat_history: List[Dict[str, str]],
        provider: str = None,
        model_name: str = None,
        skill_mode: str = "auto"
    ) -> Tuple[AsyncGenerator[str, None], List[Dict[str, Any]], str]:
        
        mode = AgentRouter.detect_skill_mode(query, skill_mode)
        print(f"[AgentRouter] Resolved Skill Mode: '{mode}' for query: '{query[:40]}...'")

        messages = list(chat_history)

        if mode == "ship30":
            context_str, sources = prepare_qa_context(query, top_k=4)
            system_prompt = SHIP30_SYSTEM_PROMPT
            user_prompt = prepare_ship30_prompt(query, context_str)
            messages.append({"role": "user", "content": user_prompt})
        elif mode == "artifact":
            # Artifacts generate standalone UI/code components - do NOT attach podcast source citations or reference accordions
            sources = []
            system_prompt = ARTIFACT_SYSTEM_PROMPT
            context_str, _ = prepare_qa_context(query, top_k=3)
            
            context_prefix = f"Domain Background Context:\n{context_str}\n\n" if "No specific transcript matches" not in context_str else ""
            
            user_prompt = (
                f"{context_prefix}"
                f"USER REQUEST: {query}\n\n"
                f"[SYSTEM MANDATE FOR ARTIFACT MODE]: You are operating strictly in ARTIFACT GENERATOR MODE. "
                f"You MUST generate a standalone, self-contained interactive UI component (type='html') or structured document/spreadsheet (type='markdown') "
                f"that directly addresses or implements the user request.\n"
                f"Your ENTIRE output MUST be wrapped in XML artifact tags:\n"
                f"<artifact id=\"artifact-1\" type=\"html\" title=\"Interactive UI Component\">\n"
                f"<!DOCTYPE html>\n<html>\n<head>...</head>\n<body>...</body>\n</html>\n"
                f"</artifact>\n\n"
                f"Do NOT write conversational Q&A text or introductory chat answers outside the <artifact> XML block."
            )
            messages.append({"role": "user", "content": user_prompt})
        else:
            # Grounded Q&A
            context_str, sources = prepare_qa_context(query, top_k=6)
            system_prompt = QA_SYSTEM_PROMPT
            user_prompt = f"{context_str}\n\nUSER QUESTION: {query}"
            messages.append({"role": "user", "content": user_prompt})

        stream_gen = LLMFactory.stream_chat(
            messages=messages,
            provider=provider,
            model_name=model_name,
            system_prompt=system_prompt,
            skill_mode=mode
        )

        return stream_gen, sources, mode
