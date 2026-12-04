import json
import logging
import time
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.user import User
from app.tools.registry import ACADEMIC_TOOL_SPECS, execute_tool
from app.ai.multilingual import detect_language, build_multilingual_system_prompt

logger = logging.getLogger(__name__)


def get_vertex_client(location: Optional[str] = None):
    """
    Initializes the Google Gen AI SDK client configured for Vertex AI
    (via Application Default Credentials / Workload Identity) or Gemini API Key.
    """
    from google import genai

    if settings.GCP_PROJECT_ID:
        return genai.Client(
            vertexai=True,
            project=settings.GCP_PROJECT_ID,
            location=location or settings.VERTEX_LOCATION or "global",
        )
    if settings.GEMINI_API_KEY:
        return genai.Client(api_key=settings.GEMINI_API_KEY)
    return genai.Client()


def get_gemini_tool_declarations():
    """Converts internal ACADEMIC_TOOL_SPECS into google-genai FunctionDeclaration objects."""
    from google.genai import types

    declarations = []
    for spec in ACADEMIC_TOOL_SPECS:
        tool_spec = spec["toolSpec"]
        declarations.append(
            types.FunctionDeclaration(
                name=tool_spec["name"],
                description=tool_spec["description"],
                parameters_json_schema=tool_spec["inputSchema"]["json"],
            )
        )
    return types.Tool(function_declarations=declarations)


def _format_tool_outputs_fallback(tools_executed: List[Dict[str, Any]], citations: List[Dict[str, Any]]) -> str:
    """Formats executed tool results cleanly if final LLM synthesis hits rate limits."""
    parts: List[str] = []
    for t in tools_executed:
        name = t.get("tool_name")
        out = t.get("tool_output")
        if name == "search_academic_documents" and isinstance(out, dict):
            results = out.get("results", [])
            if results:
                parts.append("Here are the relevant details from official CBIT documents:\n" + "\n".join(f"> {r.get('content', '')}" for r in results))
        elif isinstance(out, dict) and out.get("message"):
            parts.append(str(out["message"]))
        elif out is not None:
            parts.append(f"**{name}**:\n```json\n{json.dumps(out, indent=2, default=str)}\n```")
    return "\n\n".join(parts) if parts else "Your request was processed, please check the tool outputs below."


def _generate_with_model_fallback(client, candidate_models: List[str], contents, gen_config):
    """Calls generate_content across candidate Gemini models on transient 429/503/404 errors."""
    last_err: Optional[Exception] = None
    for idx, model_id in enumerate(candidate_models):
        try:
            resp = client.models.generate_content(
                model=model_id,
                contents=contents,
                config=gen_config,
            )
            return resp, model_id
        except Exception as e:
            last_err = e
            err_str = str(e)
            is_retryable = any(code in err_str for code in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE", "404", "NOT_FOUND"))
            if is_retryable and idx < len(candidate_models) - 1:
                logger.warning(f"Vertex AI model '{model_id}' failed ({err_str[:120]}). Failing over to next Gemini model.")
                continue
            raise
    if last_err:
        raise last_err
    raise RuntimeError("No candidate Gemini models configured.")


def run_vertex_orchestration(
    user_message: str,
    conversation_history: List[Dict[str, str]],
    current_user: User,
    db: Session,
    preferred_language: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Google Cloud Vertex AI (Gemini) Orchestrator:
    1. Detects input language (English, Telugu, Tenglish, Hindi, or Hinglish)
    2. Builds role-specific system instruction and function declarations
    3. Calls Vertex AI Gemini via `google-genai` SDK with automatic model failover (429/503)
    4. Executes requested academic tools securely with RBAC & audit logging
    5. Falls back gracefully to deterministic local academic engine when offline/mocked
    """
    detected_code, confidence, _ = detect_language(user_message)
    active_lang = preferred_language if preferred_language else detected_code

    system_prompt = build_multilingual_system_prompt(
        language_code=active_lang,
        user_role=current_user.role.value,
        user_name=current_user.full_name,
    )

    tools_executed: List[Dict[str, Any]] = []
    citations: List[Dict[str, Any]] = []

    has_gcp_auth = bool(settings.GCP_PROJECT_ID or settings.GEMINI_API_KEY)
    use_live_vertex = has_gcp_auth and not settings.GCP_MOCK_FALLBACK

    candidate_models = list(
        dict.fromkeys([settings.VERTEX_MODEL_ID, "gemini-3.8-flash", "gemini-3.5-flash"])
    )

    if use_live_vertex:
        active_model = settings.VERTEX_MODEL_ID
        try:
            from google.genai import types

            client = get_vertex_client()
            tool_bundle = get_gemini_tool_declarations()

            contents: List[types.Content] = []
            for m in conversation_history[-6:]:
                role = "user" if m.get("role") == "user" else "model"
                contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=m.get("content", ""))],
                    )
                )
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=user_message)],
                )
            )

            gen_config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                tools=[tool_bundle],
                temperature=settings.VERTEX_TEMPERATURE,
                max_output_tokens=settings.VERTEX_MAX_TOKENS,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            )

            response, active_model = _generate_with_model_fallback(
                client, candidate_models, contents, gen_config
            )

            # Execute up to 3 rounds of tool calls if requested by Gemini
            max_tool_rounds = 3
            round_idx = 0
            while response.function_calls and round_idx < max_tool_rounds:
                round_idx += 1
                if response.candidates and response.candidates[0].content:
                    contents.append(response.candidates[0].content)

                response_parts = []
                for fc in response.function_calls:
                    tool_name = fc.name
                    tool_input = dict(fc.args or {})

                    t0 = time.time()
                    tool_res = execute_tool(tool_name, tool_input, current_user, db)
                    elapsed_ms = round((time.time() - t0) * 1000, 2)

                    tools_executed.append({
                        "tool_name": tool_name,
                        "tool_input": tool_input,
                        "tool_output": tool_res,
                        "status": "success" if "error" not in tool_res else "failed",
                        "execution_time_ms": elapsed_ms,
                    })

                    if tool_name == "search_academic_documents" and isinstance(tool_res, dict):
                        for item in tool_res.get("results", []):
                            citations.append({
                                "document_title": item.get("document_title", "Academic Document"),
                                "page_number": item.get("page_number", 1),
                                "snippet": (item.get("content", "")[:140] + "...") if item.get("content") else "",
                                "similarity_score": item.get("score"),
                            })

                    response_parts.append(
                        types.Part.from_function_response(
                            name=tool_name,
                            response=tool_res if isinstance(tool_res, dict) else {"result": tool_res},
                        )
                    )

                contents.append(types.Content(role="tool", parts=response_parts))

                try:
                    response, active_model = _generate_with_model_fallback(
                        client, candidate_models, contents, gen_config
                    )
                except Exception as synth_err:
                    logger.warning(f"Final Gemini synthesis failed after tool execution: {synth_err}. Returning formatted tool output.")
                    return {
                        "message": _format_tool_outputs_fallback(tools_executed, citations),
                        "detected_language": active_lang,
                        "language_confidence": confidence,
                        "tools_executed": tools_executed,
                        "citations": citations,
                        "llm_provider": "vertexai-tool-fallback",
                        "model": active_model,
                    }

            final_text = response.text or ""
            if not final_text and tools_executed:
                final_text = _format_tool_outputs_fallback(tools_executed, citations)
            return {
                "message": final_text,
                "detected_language": active_lang,
                "language_confidence": confidence,
                "tools_executed": tools_executed,
                "citations": citations,
                "llm_provider": "vertexai",
                "model": active_model,
            }

        except Exception as e:
            logger.warning(f"Vertex AI Gemini call failed: {e}. Falling back to local academic engine.")

    from app.ai.orchestrator import _generate_local_academic_response

    fallback_res = _generate_local_academic_response(user_message, active_lang, current_user, db)
    fallback_res["llm_provider"] = "vertexai-fallback"
    fallback_res["model"] = settings.VERTEX_MODEL_ID
    return fallback_res
