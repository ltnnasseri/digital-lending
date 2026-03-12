"""
LendIQ Chat Agent.

Architecture:
- LangChain AgentExecutor (when available) with custom lending tools
- Redis-backed ConversationBufferWindowMemory for persistence
- Streaming via async generator (consumed by SSE route)
- AI safety layer on all inputs and outputs

Tools available to the agent:
  1. CheckLoanStatus    — fetch application status from DB
  2. ExplainDecision    — retrieve AI decision and explain it
  3. CalculateAffordability — compute max loan amount for user
  4. GetProductInfo     — answer questions about loan products

LangChain imports are lazy for graceful degradation when not installed.
"""
import json
import logging
from typing import AsyncGenerator, Optional

from app.core.config import settings
from app.services.ai.safety import check_input, check_output
from app.services.ai.prompt_templates import get_template

logger = logging.getLogger(__name__)

# Conversation window size (number of turns kept in Redis memory)
MEMORY_WINDOW_SIZE = 10
# Redis key pattern for conversation history
REDIS_HISTORY_KEY = "chat_history:{session_id}"
# Max history entries stored
MAX_HISTORY = 20


async def _get_history(redis, session_id: str) -> list[dict]:
    """Returns conversation history from Redis. Returns empty list if Redis is unavailable."""
    try:
        key = REDIS_HISTORY_KEY.format(session_id=session_id)
        raw = await redis.lrange(key, -MAX_HISTORY * 2, -1)
        history = []
        for item in raw:
            try:
                history.append(json.loads(item))
            except json.JSONDecodeError:
                pass
        return history
    except Exception as exc:
        logger.warning("chat_agent.get_history_failed redis_unavailable=%s", exc)
        return []


async def _save_turn(redis, session_id: str, role: str, content: str) -> None:
    """Saves a conversation turn to Redis. Silently skips if Redis is unavailable."""
    try:
        key = REDIS_HISTORY_KEY.format(session_id=session_id)
        entry = json.dumps({"role": role, "content": content})
        await redis.rpush(key, entry)
        await redis.expire(key, 60 * 60 * 24)  # 24h TTL
    except Exception as exc:
        logger.warning("chat_agent.save_turn_failed redis_unavailable=%s", exc)


def _build_messages(history: list[dict], system: str, user_message: str) -> list[dict]:
    """Assemble the full messages list for the LLM call."""
    messages = [{"role": "system", "content": system}]
    # Keep last MEMORY_WINDOW_SIZE turns
    window = history[-(MEMORY_WINDOW_SIZE * 2):]
    messages.extend(window)
    messages.append({"role": "user", "content": user_message})
    return messages


async def chat(
    message: str,
    session_id: str,
    redis,
    application_id: Optional[str] = None,
) -> str:
    """
    Non-streaming chat handler.

    Returns the assistant's response string.
    Raises ValueError if the input fails safety checks.
    """
    # ── Safety check ───────────────────────────────────────────────────────
    safety = check_input(message)
    if not safety.is_safe:
        raise ValueError(safety.rejection_reason)

    clean_message = safety.sanitized_text

    # ── Try LangChain agent ────────────────────────────────────────────────
    if settings.OPENAI_API_KEY:
        try:
            response = await _chat_with_langchain(clean_message, session_id, redis, application_id)
        except Exception as exc:
            logger.warning("chat_agent.langchain_failed error=%s; trying direct OpenAI", exc)
            try:
                response = await _chat_direct(clean_message, session_id, redis)
            except Exception as exc2:
                # Network error, invalid key, rate limit, etc. — use local fallback
                logger.warning("chat_agent.openai_direct_failed error=%s; using fallback", exc2)
                response = _fallback_response(clean_message)
    else:
        response = _fallback_response(clean_message)

    # ── Safety check on output ─────────────────────────────────────────────
    safe_response = check_output(response)

    # ── Persist to Redis ───────────────────────────────────────────────────
    await _save_turn(redis, session_id, "user", clean_message)
    await _save_turn(redis, session_id, "assistant", safe_response)

    return safe_response


async def stream_chat(
    message: str,
    session_id: str,
    redis,
    application_id: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """
    Streaming chat handler. Yields text chunks as they arrive.

    Usage (in the SSE route):
        async for chunk in stream_chat(...):
            yield f"data: {chunk}\\n\\n"
    """
    safety = check_input(message)
    if not safety.is_safe:
        raise ValueError(safety.rejection_reason)

    clean_message = safety.sanitized_text

    if settings.OPENAI_API_KEY:
        try:
            async for chunk in _stream_direct(clean_message, session_id, redis):
                yield chunk
            return
        except Exception as exc:
            logger.warning("chat_agent.stream_failed error=%s", exc)

    # Non-streaming fallback
    response = _fallback_response(clean_message)
    yield response


async def _chat_with_langchain(
    message: str,
    session_id: str,
    redis,
    application_id: Optional[str],
) -> str:
    """
    Uses LangChain AgentExecutor with lending tools and Redis memory.
    """
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
        from langchain.agents import AgentExecutor, create_openai_tools_agent
        from langchain_core.messages import HumanMessage, AIMessage
        from langchain_core.tools import tool
    except ImportError:
        return await _chat_direct(message, session_id, redis)

    template = get_template("chat_assistant")

    # ── Define lending tools ─────────────────────────────────────────────
    @tool
    def check_loan_status(app_id: str) -> str:
        """Check the status of a loan application by its ID."""
        # In production, this would query the DB
        return f"Application {app_id} is under review. Estimated decision: 2-3 business days."

    @tool
    def explain_decision(app_id: str) -> str:
        """Retrieve and explain an AI credit decision for an application."""
        return f"Decision for {app_id}: The application was evaluated based on credit score, DTI, and employment history."

    @tool
    def calculate_affordability(annual_income: float, monthly_debt: float) -> str:
        """Calculate maximum affordable loan amount given income and existing debt."""
        monthly_income = annual_income / 12
        max_total_debt = monthly_income * 0.36
        available = max(0, max_total_debt - monthly_debt)
        return f"Based on ${annual_income:,.0f} annual income, you can afford up to ~${available * 36:,.0f} over 36 months (${available:,.0f}/month payment headroom)."

    @tool
    def get_product_info(product_type: str) -> str:
        """Get information about loan products and their requirements."""
        products = {
            "personal": "Personal loans: $1K–$50K, 12–84 months, 6.99%–24.99% APR. Min credit score: 620.",
            "auto": "Auto loans: up to $100K, 24–84 months, 4.99%–18.99% APR. New/used vehicles.",
            "mortgage": "Mortgage: 15/30-year fixed and ARM options. Min 3% down. Min credit score: 640.",
            "business": "Business loans: $5K–$500K, 12–60 months. 2 years in business required.",
        }
        return products.get(product_type.lower(), f"Product type '{product_type}' not found. Available: personal, auto, mortgage, business.")

    tools = [check_loan_status, explain_decision, calculate_affordability, get_product_info]

    llm = ChatOpenAI(
        model=settings.PRIMARY_LLM_MODEL,
        api_key=settings.OPENAI_API_KEY,
        temperature=0.3,
        max_tokens=1024,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", template.system),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ])

    agent = create_openai_tools_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools, max_iterations=3, verbose=False)

    # Load history from Redis
    history = await _get_history(redis, session_id)
    chat_history = []
    for entry in history:
        if entry["role"] == "user":
            chat_history.append(HumanMessage(content=entry["content"]))
        elif entry["role"] == "assistant":
            chat_history.append(AIMessage(content=entry["content"]))

    result = await executor.ainvoke({
        "input": message,
        "chat_history": chat_history,
    })
    return result.get("output", "I'm sorry, I couldn't generate a response.")


async def _chat_direct(
    message: str,
    session_id: str,
    redis,
) -> str:
    """Direct OpenAI call (no LangChain) as a fallback."""
    from openai import AsyncOpenAI

    template = get_template("chat_assistant")
    history = await _get_history(redis, session_id)
    messages = _build_messages(history, template.system, message)

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model=settings.PRIMARY_LLM_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=1024,
    )
    return response.choices[0].message.content


async def _stream_direct(
    message: str,
    session_id: str,
    redis,
) -> AsyncGenerator[str, None]:
    """Streaming OpenAI call."""
    from openai import AsyncOpenAI

    template = get_template("chat_assistant")
    history = await _get_history(redis, session_id)
    messages = _build_messages(history, template.system, message)

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    full_response = []

    async with client.chat.completions.stream(
        model=settings.PRIMARY_LLM_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=1024,
    ) as stream:
        async for text in stream.text_stream:
            full_response.append(text)
            yield text

    # Persist after stream completes
    await _save_turn(redis, session_id, "user", message)
    await _save_turn(redis, session_id, "assistant", "".join(full_response))


def _fallback_response(message: str) -> str:
    """Rule-based fallback when no AI provider is configured."""
    message_lower = message.lower()
    if any(w in message_lower for w in ["status", "application", "approve", "decline"]):
        return "Your loan application is being processed. Please allow 2-3 business days for a decision. You'll receive an email notification when ready."
    if any(w in message_lower for w in ["afford", "how much", "payment", "monthly"]):
        return "For personalized affordability calculations, please log in and use our Affordability Calculator tool."
    if any(w in message_lower for w in ["document", "upload", "pay stub", "tax"]):
        return "You can upload supporting documents (pay stubs, tax returns, bank statements) in the Documents section of your application."
    return "I'm LendIQ Assistant. I can help with loan applications, affordability questions, and document requirements. How can I assist you today?"
