import json
from typing import Any, Dict, List, Optional

import requests


def _format_dept_list(items: List[str]) -> str:
    if not items:
        return "none"
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _build_verified_local_narrative(
    analysis: Dict[str, Any],
    tone: str = "executive",
    custom_focus: str = "",
) -> Dict[str, Any]:
    """
    Generate a verified, structured government workload narrative strictly from
    Pandas & NumPy calculated metrics.
    """
    s = analysis["summary"]
    ins = analysis["insights"]
    depts = analysis["departments"]

    total_rec = s["total_received"]
    total_comp = s["total_completed"]
    total_pend = s["total_pending"]
    comp_rate = s["completion_rate"]
    pend_rate = s["pending_rate"]
    avg_days = s["avg_processing_days"]

    hp_dept = ins["highest_pending_dept"]
    hp_count = ins["highest_pending_count"]
    hp_share = ins["highest_pending_share"]
    lc_dept = ins["lowest_completion_dept"]
    lc_rate = ins["lowest_completion_rate"]
    hc_dept = ins["highest_completion_dept"]
    hc_rate = ins["highest_completion_rate"]
    slow_dept = ins["slowest_dept"]
    slow_days = ins["slowest_days"]
    fast_dept = ins["fastest_dept"]
    fast_days = ins["fastest_days"]
    overloaded = ins["overloaded_departments"]
    moderate = ins["moderate_departments"]
    optimal = ins["optimal_departments"]

    executive_summary = (
        f"During the reporting period, {total_rec:,} applications were received. "
        f"A total of {total_comp:,} applications were completed, while {total_pend:,} "
        f"applications remain pending. The analysis identifies {hp_dept} as the "
        f"department with the highest pending workload. Additional attention may be "
        f"required to improve processing efficiency."
    )

    if tone == "detailed":
        executive_summary += (
            f" Across all {s['department_count']} reporting departments, the overall "
            f"completion rate stands at {comp_rate:.2f}% (pending backlog rate of {pend_rate:.2f}%), "
            f"with an average turnaround time of {avg_days:.2f} days. {hp_dept} accounts for "
            f"{hp_count:,} pending applications ({hp_share:.1f}% of the total backlog), "
            f"whereas {hc_dept} leads departmental efficiency with a {hc_rate:.2f}% completion rate."
        )
    elif tone == "action_plan":
        executive_summary += (
            f" With an overall completion rate of {comp_rate:.2f}% and {total_pend:,} pending cases, "
            f"immediate backlog triage should prioritize {hp_dept} ({hp_count:,} pending) and "
            f"{slow_dept} ({slow_days:.1f} days average processing)."
        )

    # Department performance breakdown
    dept_performance: List[str] = []
    sorted_by_comp = sorted(depts, key=lambda d: (-d["completion_rate"], d["processing_days"]))
    for d in sorted_by_comp:
        dept_performance.append(
            f"{d['department']}: Received {d['received']:,}, completed {d['completed']:,} "
            f"({d['completion_rate']:.2f}% completion rate), with {d['pending']:,} pending "
            f"applications and an average turnaround of {d['processing_days']:.1f} days "
            f"[Status: {d['status']}]."
        )

    # Workload problems
    workload_problems: List[str] = []
    if overloaded:
        workload_problems.append(
            f"Overloaded department(s) detected: {_format_dept_list(overloaded)}. "
            f"These units show combined pressure from elevated pending volumes and longer turnaround cycles."
        )
    else:
        workload_problems.append(
            "No single department crossed the critical overload threshold (pressure score >= 70), "
            "though uneven backlog distribution still requires monitoring."
        )

    if moderate:
        workload_problems.append(
            f"Moderate-pressure department(s) on watchlist: {_format_dept_list(moderate)}."
        )

    workload_problems.append(
        f"Processing bottleneck: {slow_dept} records the slowest average processing time at "
        f"{slow_days:.1f} days compared to {fast_dept} at {fast_days:.1f} days "
        f"(overall departmental average: {avg_days:.2f} days)."
    )

    if lc_dept != hp_dept:
        workload_problems.append(
            f"Completion gap: {lc_dept} has the lowest completion rate at {lc_rate:.2f}%, "
            f"trailing top-performing {hc_dept} ({hc_rate:.2f}%) by {hc_rate - lc_rate:.2f} percentage points."
        )
    else:
        workload_problems.append(
            f"Dual pressure in {lc_dept}: it carries both the largest pending count ({hp_count:,}) "
            f"and the lowest completion rate ({lc_rate:.2f}%)."
        )

    # Pending applications highlight
    top_pending = sorted(depts, key=lambda d: d["pending"], reverse=True)
    pending_highlights: List[str] = [
        f"Total pending applications stand at {total_pend:,} ({pend_rate:.2f}% of all {total_rec:,} received applications)."
    ]
    for d in top_pending[:3]:
        if d["pending"] > 0:
            pending_highlights.append(
                f"{d['department']} holds {d['pending']:,} pending applications "
                f"({d['pending_share']:.1f}% of all pending cases; {d['pending_rate']:.2f}% of its own intake)."
            )

    # Actionable recommendations grounded in verified metrics
    recommendations: List[str] = [
        f"Reallocate temporary processing staff or overtime shifts to {hp_dept} to clear its "
        f"{hp_count:,} pending applications ({hp_share:.1f}% of total backlog).",
        f"Audit workflow bottlenecks in {slow_dept}, where average processing takes {slow_days:.1f} days, "
        f"and benchmark against {fast_dept} ({fast_days:.1f} days) to standardize fast-track approvals.",
    ]

    if lc_rate < 80.0:
        recommendations.append(
            f"Establish a weekly SLA target to raise {lc_dept}'s completion rate from {lc_rate:.2f}% "
            f"toward the top departmental benchmark of {hc_rate:.2f}%."
        )

    if optimal:
        recommendations.append(
            f"Document best practices from optimal-performing department(s) ({_format_dept_list(optimal)}) "
            f"for cross-department adoption."
        )

    if custom_focus.strip():
        recommendations.append(
            f"Custom Review Note ('{custom_focus.strip()}'): Focus upcoming supervisory review on "
            f"{hp_dept} ({hp_count:,} pending) and {slow_dept} ({slow_days:.1f} processing days)."
        )

    return {
        "executive_summary": executive_summary,
        "department_performance": dept_performance,
        "workload_problems": workload_problems,
        "pending_highlights": pending_highlights,
        "recommendations": recommendations,
        "engine_used": "Verified Local NLG Engine (Built-in)",
        "ai_status": "generated_locally",
    }


def _build_llm_prompt(analysis: Dict[str, Any], tone: str, custom_focus: str) -> str:
    s = analysis["summary"]
    ins = analysis["insights"]
    depts = analysis["departments"]

    fact_sheet = {
        "summary": s,
        "insights": ins,
        "departments": [
            {
                "department": d["department"],
                "received": d["received"],
                "completed": d["completed"],
                "pending": d["pending"],
                "completion_rate_pct": d["completion_rate"],
                "processing_days": d["processing_days"],
                "status": d["status"],
            }
            for d in depts
        ],
    }

    focus_line = f"\nAdditional focus requested: {custom_focus.strip()}" if custom_focus.strip() else ""
    return (
        "You are a senior public-sector operations analyst. Using ONLY the verified JSON statistics below, "
        f"write a clear, professional '{tone}' narrative report summarizing total applications, completed vs pending counts, "
        "department performance, overloaded departments, and concrete recommendations. "
        "Do NOT invent, round inaccurately, or add any statistics not present in the JSON.\n\n"
        f"VERIFIED_STATISTICS:\n{json.dumps(fact_sheet, indent=2)}{focus_line}"
    )


def _try_hf_transformers_local(prompt: str, model_id: str) -> Optional[str]:
    """Attempt local Hugging Face Transformers text generation if library is installed."""
    try:
        from transformers import pipeline  # type: ignore
    except ImportError:
        return None

    generator = pipeline("text2text-generation", model=model_id)
    result = generator(prompt[:1800], max_new_tokens=220, do_sample=False)
    if result and isinstance(result, list) and "generated_text" in result[0]:
        return result[0]["generated_text"].strip()
    return None


def _try_hf_inference_api(prompt: str, token: str, model_id: str) -> str:
    url = f"https://api-inference.huggingface.co/models/{model_id}"
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        url,
        headers=headers,
        json={"inputs": prompt, "parameters": {"max_new_tokens": 350}},
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    if isinstance(data, list) and data and "generated_text" in data[0]:
        return data[0]["generated_text"].strip()
    if isinstance(data, dict) and "generated_text" in data:
        return str(data["generated_text"]).strip()
    raise ValueError(f"Unexpected Hugging Face API response format: {data}")


def _try_openai_api(prompt: str, api_key: str, model_name: str) -> str:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": "You write accurate government workload narrative reports using strictly verified numbers.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


def _try_gemini_api(prompt: str, api_key: str, model_name: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_name}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def generate_narrative_report(
    analysis: Dict[str, Any],
    tone: str = "executive",
    engine: str = "local_nlg",
    custom_focus: str = "",
    api_credentials: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Generate an AI workload narrative report.
    Always produces verified structured sections via Pandas/NumPy statistics, and
    optionally enriches the executive narrative via Hugging Face Transformers,
    Hugging Face Inference API, OpenAI, or Gemini when selected and configured.
    """
    if not analysis.get("has_data"):
        raise ValueError("No workload dataset is available for narrative generation.")

    creds = api_credentials or {}
    base_narrative = _build_verified_local_narrative(
        analysis=analysis, tone=tone, custom_focus=custom_focus
    )
    prompt = _build_llm_prompt(analysis=analysis, tone=tone, custom_focus=custom_focus)

    if engine == "hf_local":
        model_id = creds.get("hf_model") or "google/flan-t5-base"
        try:
            ai_text = _try_hf_transformers_local(prompt, model_id)
            if ai_text:
                base_narrative["ai_enhancement"] = ai_text
                base_narrative["engine_used"] = f"Hugging Face Transformers ({model_id})"
                base_narrative["ai_status"] = "hf_local_success"
            else:
                base_narrative["ai_notice"] = (
                    "Optional 'transformers' package is not installed in this environment. "
                    "Used Verified Local NLG Engine instead. Run 'pip install transformers torch' to enable local HF models."
                )
                base_narrative["ai_status"] = "fallback_local"
        except Exception as exc:
            base_narrative["ai_notice"] = (
                f"Local Hugging Face pipeline unavailable ({exc}). Used Verified Local NLG Engine instead."
            )
            base_narrative["ai_status"] = "fallback_local"

    elif engine == "hf_api":
        token = creds.get("api_key", "").strip()
        model_id = creds.get("hf_model") or "google/flan-t5-base"
        if not token:
            base_narrative["ai_notice"] = (
                "No Hugging Face API token provided. Used Verified Local NLG Engine instead."
            )
            base_narrative["ai_status"] = "fallback_local"
        else:
            try:
                ai_text = _try_hf_inference_api(prompt, token, model_id)
                base_narrative["ai_enhancement"] = ai_text
                base_narrative["engine_used"] = f"Hugging Face Inference API ({model_id})"
                base_narrative["ai_status"] = "hf_api_success"
            except Exception as exc:
                base_narrative["ai_notice"] = (
                    f"Hugging Face API request failed ({exc}). Used Verified Local NLG Engine instead."
                )
                base_narrative["ai_status"] = "fallback_local"

    elif engine == "openai":
        api_key = creds.get("api_key", "").strip()
        model_name = creds.get("openai_model") or "gpt-4o-mini"
        if not api_key:
            base_narrative["ai_notice"] = (
                "No OpenAI API key provided. Used Verified Local NLG Engine instead."
            )
            base_narrative["ai_status"] = "fallback_local"
        else:
            try:
                ai_text = _try_openai_api(prompt, api_key, model_name)
                base_narrative["executive_summary"] = ai_text
                base_narrative["engine_used"] = f"OpenAI API ({model_name})"
                base_narrative["ai_status"] = "openai_success"
            except Exception as exc:
                base_narrative["ai_notice"] = (
                    f"OpenAI API request failed ({exc}). Used Verified Local NLG Engine instead."
                )
                base_narrative["ai_status"] = "fallback_local"

    elif engine == "gemini":
        api_key = creds.get("api_key", "").strip()
        model_name = creds.get("gemini_model") or "gemini-2.0-flash"
        if not api_key:
            base_narrative["ai_notice"] = (
                "No Gemini API key provided. Used Verified Local NLG Engine instead."
            )
            base_narrative["ai_status"] = "fallback_local"
        else:
            try:
                ai_text = _try_gemini_api(prompt, api_key, model_name)
                base_narrative["executive_summary"] = ai_text
                base_narrative["engine_used"] = f"Google Gemini API ({model_name})"
                base_narrative["ai_status"] = "gemini_success"
            except Exception as exc:
                base_narrative["ai_notice"] = (
                    f"Gemini API request failed ({exc}). Used Verified Local NLG Engine instead."
                )
                base_narrative["ai_status"] = "fallback_local"

    return base_narrative
