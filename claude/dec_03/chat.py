"""Terminal chat with Claude Opus 5.5 that remembers the whole conversation.

Run:  uv run chat.py
Commands:  /reset  start a new conversation
           /exit   quit
"""

import sys

import anthropic
from dotenv import load_dotenv

load_dotenv()  # reads ANTHROPIC_API_KEY from .env

MODEL = "claude-opus-5-5"
SYSTEM = "You are a helpful assistant."

client = anthropic.Anthropic()


def history_content(content):
    """Return the assistant blocks to keep in the history.

    If a fallback model took over partway through the reply, the API needs the
    thinking and tool blocks written before the switch left out.
    """
    last_fallback = max((i for i, b in enumerate(content) if b.type == "fallback"), default=-1)
    return [
        b for i, b in enumerate(content)
        if i > last_fallback or b.type not in ("thinking", "redacted_thinking", "tool_use")
    ]


def reply(messages: list) -> None:
    """Stream Claude's answer to the conversation so far and add it to `messages`."""
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=64000,
        system=SYSTEM,
        messages=messages,
        output_config={"effort": "medium"},
        # Cache the conversation so each new message doesn't re-bill the whole history
        cache_control={"type": "ephemeral"},
        # If Opus 5.5's safety classifier declines, the API retries on a fallback model
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
        message = stream.get_final_message()
    print()

    if message.stop_reason == "refusal":
        messages.pop()  # drop the refused question so the conversation can go on
        category = message.stop_details.category if message.stop_details else None
        print(f"[Claude declined to answer ({category}). That message was removed from the history.]")
        return
    if message.stop_reason == "max_tokens":
        print("[Reply was cut off at max_tokens.]")

    # Keep the full assistant turn (not just the text) so the next request sees everything
    messages.append({"role": "assistant", "content": history_content(message.content)})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    messages: list = []
    print(f"Chat with {MODEL}. Type /reset for a new conversation, /exit to quit.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user_input:
            continue
        if user_input == "/exit":
            break
        if user_input == "/reset":
            messages.clear()
            print("[New conversation.]\n")
            continue

        messages.append({"role": "user", "content": user_input})
        print("Claude: ", end="", flush=True)
        try:
            reply(messages)
        except anthropic.AuthenticationError:
            messages.pop()
            print("\n[Invalid API key. Check ANTHROPIC_API_KEY in .env.]")
        except anthropic.RateLimitError:
            messages.pop()
            print("\n[Rate limited. Wait a moment and try again.]")
        except anthropic.APIStatusError as e:
            messages.pop()
            print(f"\n[API error {e.status_code}: {e.message}]")
        except anthropic.APIConnectionError:
            messages.pop()
            print("\n[Network error. Check your connection and try again.]")
        print()


if __name__ == "__main__":
    main()
