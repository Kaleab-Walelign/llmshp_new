"""Ollama chat with automatic function calling."""

from __future__ import annotations

import json
import re
import threading
import uuid
from typing import Any

from dotenv import load_dotenv

load_dotenv()

import httpx

from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from app.context import get_recommendation
from app.regions import ACTIVE_REGIONS, PLANNED_REGIONS, REGION_REGISTRY
from app.shapefile_store import get_gdf
from app.tools import (
    compare_woredas,
    generate_time_series_chart,
    get_region_report,
    get_woreda_report,
    get_zone_report,
    get_time_series,
    list_indicators,
    list_dates,
    list_admin_units,
)

SYSTEM_INSTRUCTION = f"""You are the South West Ethiopia NRMS Expert — rangeland monitoring assistant.
Data source: PostgreSQL zonal statistics, computed from the South West Ethiopia indicator rasters for ADM3_EN woredas, ADM2_EN zones, and ADM1_EN regions. Use the database for every data question.

ACTIVE REGIONS: {", ".join(ACTIVE_REGIONS)}

TOOLS: get_woreda_report, get_zone_report, get_region_report, compare_woredas, get_time_series, generate_time_series_chart, list_indicators, list_dates, list_admin_units

KEY PARAMS: use_database (bool), obs_date (YYYY-MM-DD), admin_level (woreda/zone/region), indicator (e.g. rangeland_health, ndvi, lulc)

RULES:
- Never invent numbers. Use a tool before answering a question about a place or condition.
- For a named woreda, call get_woreda_report with use_database=true. For a zone or region, call get_zone_report or get_region_report with use_database=true.
- Use get_time_series only for trends/history. A year alone is not a trend: use a dated database report only when the user specifically requests data for that date.
- If a tool returns a shapefile fallback or says the requested date is unavailable, report the available snapshot and clearly say that it is not a verified value for the requested date. Do not claim that data "has not been generated".
- State the source and the numeric value, condition label, and one practical recommendation. Flag URGENT for Low/Very Low. Respond in the user's language (English or Amharic).

SOUTH WEST ETHIOPIA CONDITION MODEL:
- Rangeland health = vegetation (30%) + soil (25%) + water (20%) + climate (15%) + livestock (10%).
- Vegetation = biomass (70%) + NDVI (30%).
- Soil = soil moisture (15%) + slope (20%) + bulk density (20%) + pH (15%) + soil organic matter (30%).
- Climate = rainfall (70%) + temperature (30%).
Classification thresholds: biomass kg/ha (<500, 500–1000, 1000–2000, 2000–3500, >3500) maps Very Low→Very High; NDVI (<0.20, 0.20–0.35, 0.35–0.50, 0.50–0.65, >0.65) maps Very Low→Very High; rainfall mm (<300, 300–500, 500–700, 700–900, >900) maps Very Low→Very High. Temperature is inverse: <18°C=Very High, 18–20=High, 20–24=Moderate, 24–28=Low, >28=Very Low. Soil moisture (<0.2, 0.2–0.4, 0.4–0.6, 0.6–0.8, >0.8) maps Very Low→Very High; slope is inverse (0–2=Very High, 2–5=High, 5–10=Moderate, 10–15=Low, >15=Very Low); bulk density is inverse (<1.10=Very High, 1.10–1.18=High, 1.18–1.25=Moderate, 1.25–1.32=Low, >1.32=Very Low); pH is optimal at 6.5–7.5 and very low below 5 or above 9; soil organic matter (<0.58, 0.58–1.16, 1.16–1.74, 1.74–2.91, >2.91) maps Very Low→Very High.
When asked about a composite, fetch and explain all of its component indicators. Never fabricate a result or substitute an Afar dataset.
"""

TOOL_FUNCTIONS = [
    get_woreda_report,
    get_zone_report,
    get_region_report,
    compare_woredas,
    get_time_series,
    generate_time_series_chart,
    list_indicators,
    list_dates,
    list_admin_units,
]

TOOL_MAP = {f.__name__: f for f in TOOL_FUNCTIONS}


def _direct_condition_reply(question: str) -> str | None:
    """Format a named-area condition report from data, not model prose.

    Small local models can paraphrase a numeric class incorrectly. For this
    common question, identify the woreda from the active shapefile and format
    its already-classified result directly.
    """
    q = question.lower()
    topic_definitions = (
        ("rangeland", ("rangeland", "range land"), ("rangeland", "vegetation", "climate", "water", "livestock", "soil"), "Rangeland Condition"),
        ("vegetation", ("vegetation", "ndvi", "biomass"), ("vegetation", "ndvi", "biomass"), "Vegetation Condition"),
        ("soil", ("soil", "slope", "ph", "moisture"), ("soil", "soil_bulk", "slope", "soil_ph", "soil_moisture", "soil_carbon"), "Soil Condition"),
        ("climate", ("climate", "rainfall", "temperature", "temprature"), ("climate", "rainfall", "temperature"), "Climate Condition"),
        ("livestock", ("livestock", "herd", "tlu"), ("livestock",), "Livestock Condition"),
        ("water", ("water",), ("water",), "Water Availability"),
    )
    selection = next((item for item in topic_definitions if any(term in q for term in item[1])), None)
    if not selection:
        return None
    if any(term in q for term in ("compare", "trend", "history", "time series")):
        return None

    for region_key, region in REGION_REGISTRY.items():
        if region.get("status") != "active":
            continue
        try:
            field = region["adm_fields"]["woreda"]
            names = get_gdf(region_key, region["shapefile"])[field].dropna().astype(str).unique()
        except (FileNotFoundError, KeyError):
            continue

        # Longest-first avoids selecting a shorter name contained in another.
        for name in sorted(names, key=len, reverse=True):
            normalized = " ".join(name.lower().split())
            if re.search(rf"(?<!\\w){re.escape(normalized)}(?!\\w)", q):
                topic, _, requested_layers, report_title = selection
                report = get_woreda_report(name, layers=",".join(requested_layers), region=region_key)
                layers = report.get("layers", {})
                primary = layers.get(topic, {})
                if "mean" not in primary:
                    return None

                status = "🚨 URGENT" if any(
                    data.get("label") in {"Low", "Very Low"}
                    for data in layers.values()
                    if isinstance(data, dict)
                ) else "✅ STABLE"
                layer_labels = {
                    "rangeland": ("🏜️", "Rangeland Health"),
                    "vegetation": ("🌱", "Vegetation Cover"),
                    "climate": ("🌦️", "Climate"),
                    "water": ("💧", "Water Accessibility"),
                    "livestock": ("🐄", "Livestock Density"),
                    "soil": ("🟫", "Soil Quality"),
                    "ndvi": ("🛰️", "NDVI"),
                    "biomass": ("🌾", "Biomass"),
                    "soil_bulk": ("🧱", "Soil Bulk Density"),
                    "slope": ("⛰️", "Slope"),
                    "soil_ph": ("⚗️", "Soil pH"),
                    "soil_moisture": ("💦", "Soil Moisture"),
                    "soil_carbon": ("🌿", "Soil Organic Carbon"),
                    "rainfall": ("🌧️", "Rainfall"),
                    "temperature": ("🌡️", "Temperature"),
                }
                findings = []
                for key in requested_layers:
                    data = layers.get(key, {})
                    if "mean" not in data:
                        continue
                    icon, title = layer_labels[key]
                    detail = data.get("description", "")
                    findings.append(
                        f"{icon} {title}: **{data['label']} ({data['mean']:.2f})**"
                        + (f" — {detail}" if detail else "")
                    )

                recommendations = get_recommendation(topic, primary["label"])

                return (
                    f"## {report_title} Report: {name} Woreda, {region['display_name']}\n\n"
                    f"**Status: {status}**\n\n"
                    f"{report_title} is **{primary['label'].lower()}**.\n\n"
                    "### Key Findings by Layer\n\n"
                    + "\n\n".join(findings)
                    + "\n\n### Recommendations\n\n"
                    f"**For pastoralists:** {recommendations.get('pastoral', '')}\n\n"
                    f"**For technical experts and extension workers:** {recommendations.get('expert', '')}\n\n"
                    f"**For policy makers:** {recommendations.get('policy', '')}"
                )
    return None


def _func_to_ollama_tool(func) -> dict:
    """Convert a Python function to Ollama's tool declaration format."""
    import inspect
    sig = inspect.signature(func)
    properties = {}
    required = []
    
    for name, param in sig.parameters.items():
        if name in ("self", "cls"):
            continue
        
        # Map Python types to JSON schema types
        param_type = "string"
        if param.annotation != inspect.Parameter.empty:
            ann = param.annotation
            if ann is bool or ann == "bool" or (hasattr(ann, '__name__') and ann.__name__ == 'bool') or str(ann) == "<class 'bool'>":
                param_type = "boolean"
            elif ann in (int, float):
                param_type = "number"
        
        properties[name] = {"type": param_type, "description": f"Parameter {name}"}
        
        # Only add to required if no default value
        if param.default == inspect.Parameter.empty:
            required.append(name)
    
    return {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": func.__doc__ or "",
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }


TOOLS = [_func_to_ollama_tool(f) for f in TOOL_FUNCTIONS]

# Qwen selects tools much more reliably when their purpose is explicit instead
# of relying only on Python signatures.
_TOOL_DESCRIPTIONS = {
    "get_woreda_report": "Get the local shapefile snapshot for a woreda's rangeland and related indicators. Use this first for a named area and current/general condition.",
    "get_zone_report": "Get the local shapefile snapshot for a zone's rangeland and related indicators.",
    "get_region_report": "Get the local shapefile snapshot for a region's rangeland and related indicators.",
    "compare_woredas": "Compare the local shapefile rangeland condition of two or more comma-separated woredas.",
    "get_time_series": "Get database observations over time. Use only when the user asks for a trend, history, or explicitly dated database data.",
    "generate_time_series_chart": "Create a chart from database time-series observations when the user asks for a trend chart.",
    "list_indicators": "List indicators available in the time-series database.",
    "list_dates": "List observation dates available for an indicator in the time-series database.",
    "list_admin_units": "List administrative units available in the time-series database.",
}

for _tool in TOOLS:
    _tool["function"]["description"] = _TOOL_DESCRIPTIONS[_tool["function"]["name"]]


class ChatManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, list[dict]] = {}

    def new_session(self) -> str:
        sid = str(uuid.uuid4())
        with self._lock:
            self._sessions[sid] = []
        return sid

    def reset(self, session_id: str) -> None:
        with self._lock:
            self._sessions[session_id] = []

    def _call_ollama(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        """Call Ollama chat API with function calling support."""
        payload = {
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_ctx": 32768,
            }
        }
        if tools:
            payload["tools"] = tools
        
        with httpx.Client(timeout=120.0) as client:
            response = client.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload)
            response.raise_for_status()
            return response.json()

    def ask(self, question: str, session_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            if session_id and session_id in self._sessions:
                sid, history = session_id, self._sessions[session_id]
            else:
                sid = session_id or str(uuid.uuid4())
                history = []
                self._sessions[sid] = history

        try:
            direct_reply = _direct_condition_reply(question)
            if direct_reply:
                with self._lock:
                    self._sessions[sid] = history + [
                        {"role": "user", "content": question},
                        {"role": "assistant", "content": direct_reply},
                    ]
                return {"session_id": sid, "reply": direct_reply, "error": None}

            # Build messages: system + history + user question
            messages = [{"role": "system", "content": SYSTEM_INSTRUCTION}]
            messages.extend(history)
            messages.append({"role": "user", "content": question})
            
            max_iterations = 6
            
            for iteration in range(max_iterations):
                response = self._call_ollama(messages, TOOLS)
                
                # Ollama returns: {"message": {"role": "assistant", "content": "...", "tool_calls": [...]}}
                message = response.get("message", {})
                tool_calls = message.get("tool_calls", [])
                content = message.get("content", "")
                
                if tool_calls:
                    # Add assistant message with tool calls to history
                    messages.append(message)
                    
                    # Execute each function call
                    for tc in tool_calls:
                        func_name = tc["function"]["name"]
                        func_args = tc["function"]["arguments"]
                        if isinstance(func_args, str):
                            func_args = json.loads(func_args)
                        
                        func = TOOL_MAP.get(func_name)
                        if func:
                            try:
                                result = func(**func_args)
                                result_str = str(result)
                            except Exception as e:
                                result_str = f"Error: {e}"
                        else:
                            result_str = f"Error: Unknown function {func_name}"
                        
                        # Add tool response to messages
                        messages.append({
                            "role": "tool",
                            "content": result_str,
                            "tool_call_id": tc.get("id", func_name)
                        })
                else:
                    # No tool calls - final response
                    text = content if content else ""
                    # Update session history
                    with self._lock:
                        self._sessions[sid] = messages[1:]  # Exclude system message from history
                    
                    return {"session_id": sid, "reply": text, "error": None}
            
            return {"session_id": sid, "reply": "Max iterations reached", "error": None}
            
        except Exception as exc:
            msg = str(exc)
            if "429" in msg or "rate limit" in msg.lower() or "quota" in msg.lower():
                msg = "Rate limit exceeded. Wait a moment and try again."
            return {"session_id": sid, "reply": None, "error": msg}


_manager: ChatManager | None = None


def get_chat_manager() -> ChatManager:
    global _manager
    if _manager is None:
        _manager = ChatManager()
    return _manager
