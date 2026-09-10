"""NeMo Guardrails adapter with a safe local fallback.

The deterministic checks (backend.app.guardrails, backend.app.pii) always run
first and are authoritative on their own. Set ``NEMO_GUARDRAILS_CONFIG`` to a
configured NeMo rails directory to additionally run NeMo's ``self check
input``/``self check output`` rails (via Gemini, through the gemini_native
provider) as a second, additive opinion on top of the local checks -- never
a replacement for them.
"""

from __future__ import annotations

import os
from functools import lru_cache

from .guardrails import check_prompt_injection
from .pii import redact_pii


@lru_cache(maxsize=1)
def _load_rails():
    config_path = os.getenv("NEMO_GUARDRAILS_CONFIG")
    if not config_path:
        return None
    try:
        from nemoguardrails import LLMRails, RailsConfig

        from .nemo_gemini_provider import register_gemini_provider

        # Registered every time the wrapper actually loads a config, so the
        # gemini_native engine is always available before RailsConfig's
        # models are resolved -- regardless of import order elsewhere.
        register_gemini_provider()
        return LLMRails(RailsConfig.from_path(config_path))
    except Exception:
        # The application remains safe through deterministic rails if NeMo is
        # not installed or its external model configuration is unavailable.
        return None


def _run_self_check(rails, messages: list[dict], *, input_rail: bool) -> tuple[bool, str]:
    """Run a single self-check rail with dialog/retrieval disabled, so only
    the targeted rail's own LLM call runs (no unrelated intent-classification
    call, which is also what would otherwise waste an extra LLM round trip).

    Reliability, not string matching:
    - Dialog rails disabled means a genuine NeMo/LLM failure during the check
      raises an exception (verified empirically) rather than being silently
      absorbed into a generic reply -- caught below and treated as NOT
      passing. A NeMo internal error can therefore never read as a pass.
    - A policy block is detected via the structured
      ``GenerationLog.activated_rails[i].stop`` flag, not by inspecting the
      reply text.
    """
    from nemoguardrails.rails.llm.options import GenerationOptions

    options = GenerationOptions(
        rails={
            "input": input_rail,
            "output": not input_rail,
            "dialog": False,
            "retrieval": False,
        },
        log={"activated_rails": True},
    )
    try:
        result = rails.generate(messages=messages, options=options)
    except Exception:
        return False, "NeMo Guardrails could not evaluate this content (internal error)."

    activated = result.log.activated_rails if result.log else []
    if any(activated_rail.stop for activated_rail in activated):
        return False, "NeMo Guardrails blocked this content."
    return True, "NeMo Guardrails passed."


def guard_user_text(text: str) -> tuple[bool, str, str]:
    """Check hostile instructions and return PII-redacted text for an LLM.

    Order: check_prompt_injection() -> redact_pii() -> NeMo self check input.
    The local checks run first and gate NeMo entirely -- NeMo never sees
    text that already failed the local prompt-injection check, and only
    ever sees already-redacted text.
    """
    allowed, message = check_prompt_injection(text)
    if not allowed:
        return False, message, ""

    safe_text = redact_pii(text)
    rails = _load_rails()
    if rails is None:
        return True, "Local PII and prompt-injection rails passed.", safe_text

    passed, nemo_message = _run_self_check(rails, [{"role": "user", "content": safe_text}], input_rail=True)
    if not passed:
        return False, nemo_message, ""
    return True, "NeMo Guardrails and local rails passed.", safe_text


def guard_bot_output(user_text: str, bot_text: str) -> tuple[bool, str]:
    """Check generated output after local output guardrails have passed.

    Call this only after the existing schema/PII output checks
    (run_output_guardrails / validate_no_pii_leak / validate_rewritten_resume)
    have already passed -- this is an additional layer on top of them, not a
    replacement. Does not modify bot_text; returns (allowed, message).
    """
    rails = _load_rails()
    if rails is None:
        return True, "Local output guardrails passed (NeMo not configured)."

    messages = [
        {"role": "user", "content": redact_pii(user_text)},
        {"role": "assistant", "content": bot_text},
    ]
    passed, nemo_message = _run_self_check(rails, messages, input_rail=False)
    if not passed:
        return False, nemo_message
    return True, "NeMo Guardrails output check passed."
