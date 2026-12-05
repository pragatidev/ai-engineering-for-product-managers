"""The one place this course calls a model.

Every lab and the desk call llm.call(). It gives back what a product manager reads:
the reply, the tokens in and out, the seconds, and (when streaming) the seconds to the first words.

Every call goes to the hosted Claude models with your API key from .env. MODEL_SMALL does almost all the
work; MODEL_LARGE is used only in the capstone, to compare two models.

Every call also adds one line to runs/usage_log.jsonl: the model, the tokens and the seconds.
Your API key is never printed and never written to any file.
"""
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")  # reads your settings file

# Some model replies hold characters a Windows terminal can't show; print a "?" instead of crashing.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")


@dataclass
class Result:
    text: str                                   # the reply, as plain text
    input_tokens: int                           # tokens the model read
    output_tokens: int                          # tokens the model wrote (its thinking counts here too)
    seconds: float                              # the whole wait, start to finish
    first_token_seconds: float | None = None    # the wait before the first words (only when stream=True)
    model: str = ""                             # the model name the provider sent back
    stop_reason: str = ""                       # why the model stopped
    calls: int = 1                              # model calls made (more than 1 when it used tools)
    tool_calls: list = field(default_factory=list)  # each tool call: name, input, and what our code returned
    raw: dict = field(default_factory=dict)     # the last reply exactly as it came back, as JSON data


def setting(name: str) -> str:
    """Read one setting from .env, with a plain message if it is missing."""
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"{name} is missing. Copy .env.sample to .env and fill it in.")
    return value


def model_name(size: str = "small") -> str:
    """The model to use: size is "small" (almost everything) or "large" (the capstone comparison)."""
    return setting("MODEL_LARGE" if size == "large" else "MODEL_SMALL")


_client = None


def claude_client():
    global _client
    if _client is None:
        import anthropic
        setting("ANTHROPIC_API_KEY")  # stops with a plain message if the key is missing (never prints it)
        _client = anthropic.Anthropic()  # the SDK reads ANTHROPIC_API_KEY from the settings file
    return _client


def call(prompt: str, text: str, size: str = "small", stream: bool = False,
         tools: list | None = None, run_tool=None, effort: str = "low", max_tokens: int = 4000) -> Result:
    """Send the prompt (the instructions) and the text (for example one ticket) to the model.

    tools and run_tool are optional: the model may ask for a tool, and run_tool(name, input) is
    your own code that decides what really happens and returns the result as text.
    """
    client = claude_client()
    messages = [{"role": "user", "content": text}]
    start = time.perf_counter()
    first = None
    tokens_in = tokens_out = calls = 0
    trace = []
    while True:
        request = dict(model=model_name(size), max_tokens=max_tokens, system=prompt,
                       messages=messages, output_config={"effort": effort})
        if tools:
            request["tools"] = tools
        if stream:
            with client.messages.stream(**request) as live:
                for piece in live.text_stream:
                    if first is None and piece:
                        first = time.perf_counter() - start
                message = live.get_final_message()
        else:
            message = client.messages.create(**request)
        calls += 1
        tokens_in += message.usage.input_tokens
        tokens_out += message.usage.output_tokens
        asks = [block for block in message.content if block.type == "tool_use"]
        if message.stop_reason != "tool_use" or not asks or run_tool is None or calls >= 6:
            break
        # The model asked for a tool. Our code runs it and sends the result back.
        messages.append({"role": "assistant", "content": message.content})
        results = []
        for ask in asks:
            answer = run_tool(ask.name, ask.input)
            trace.append({"name": ask.name, "input": ask.input, "result": answer})
            results.append({"type": "tool_result", "tool_use_id": ask.id, "content": answer})
        messages.append({"role": "user", "content": results})
    reply = "".join(block.text for block in message.content if block.type == "text")
    result = Result(text=reply, input_tokens=tokens_in, output_tokens=tokens_out,
                    seconds=time.perf_counter() - start, first_token_seconds=first,
                    model=message.model, stop_reason=message.stop_reason or "", calls=calls,
                    tool_calls=trace, raw=message.to_dict())
    _log_usage(result)
    return result


def count_tokens(text: str, prompt: str | None = None, size: str = "small") -> int:
    """How many input tokens the model would read for this text. Counting is free."""
    request = dict(model=model_name(size), messages=[{"role": "user", "content": text}])
    if prompt:
        request["system"] = prompt
    return claude_client().messages.count_tokens(**request).input_tokens


def model_info(size: str = "small") -> dict:
    """What the provider says about a model: its name and how many tokens fit in its window."""
    m = claude_client().models.retrieve(model_name(size))
    return {"id": m.id, "display_name": m.display_name, "max_input_tokens": m.max_input_tokens,
            "max_tokens": m.max_tokens}


def _log_usage(result: Result) -> None:
    folder = ROOT / "runs"
    folder.mkdir(exist_ok=True)
    line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": result.model,
            "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
            "calls": result.calls, "seconds": round(result.seconds, 3)}
    with open(folder / "usage_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
