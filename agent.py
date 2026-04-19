import os
import anthropic
from dotenv import load_dotenv
from tools import TOOL_DEFINITIONS, dispatch_tool

load_dotenv()

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

SYSTEM_PROMPT = """You are a stock research analyst. When the user gives you a ticker symbol or company name:

1. Use get_stock_data to fetch current price, P/E, market cap, and other key metrics.
2. Use search_news to find recent news articles (search for the company name + "stock" or "earnings").
3. Use read_page on 1-2 of the most relevant articles to get more detail.
4. Produce a structured research report with these sections:
   - **Key Metrics** (price, P/E, market cap, 52-week range, sector)
   - **Recent News** (brief summary of what's happening)
   - **Bull Case** (3 reasons the stock could go up)
   - **Bear Case** (3 reasons the stock could go down)
   - **Overall Sentiment** (1-2 sentence verdict)

Be concise and factual. Always base your analysis on the data you retrieved."""


def _serialize_messages(messages: list) -> str:
    parts = []
    for m in messages:
        role = m["role"]
        content = m["content"]
        if isinstance(content, str):
            parts.append(f"{role}: {content}")
        elif isinstance(content, list):
            for block in content:
                if hasattr(block, "text"):
                    parts.append(f"{role}: {block.text}")
                elif hasattr(block, "type"):
                    if block.type == "tool_use":
                        parts.append(f"{role} [tool call]: {block.name}({block.input})")
                    elif block.type == "tool_result":
                        parts.append(f"{role} [tool result]: {str(block)[:200]}")
                elif isinstance(block, dict):
                    if block.get("type") == "tool_result":
                        parts.append(f"{role} [tool result]: (data)")
    return "\n".join(parts)


def maybe_summarize(messages: list, threshold: int = 10) -> None:
    if len(messages) < threshold:
        return
    old, recent = messages[:-4], messages[-4:]
    history_text = _serialize_messages(old)
    summary_response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": (
                "Summarize the following stock research conversation concisely. "
                "Preserve all key facts: tickers discussed, prices, P/E ratios, "
                "market cap, sentiment, bull/bear points, and any conclusions.\n\n"
                f"{history_text}"
            ),
        }],
    )
    summary_text = summary_response.content[0].text
    messages[:] = [
        {"role": "user", "content": f"[Conversation summary so far]\n{summary_text}"},
        {"role": "assistant", "content": "Understood, I have the full context from our prior discussion."},
    ] + recent


def run_agent(query: str, messages: list, verbose: bool = True) -> str:
    maybe_summarize(messages)
    messages.append({"role": "user", "content": query})

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )

        # Append the assistant's response to the conversation
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Extract the final text response
            for block in response.content:
                if hasattr(block, "text"):
                    return block.text
            return ""

        # stop_reason == "tool_use": execute all requested tool calls
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            if verbose:
                print(f"\n[tool] {block.name}({block.input})")

            result = dispatch_tool(block.name, block.input)

            if verbose:
                preview = result[:120] + "..." if len(result) > 120 else result
                print(f"       → {preview}")

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": result,
            })

        # Feed tool results back into the conversation
        messages.append({"role": "user", "content": tool_results})
