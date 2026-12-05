"""The one place this course calls a model.

Every lab and the desk call llm.call(). It gives back what a product manager reads:
the reply, the tokens in and out, the seconds, and (when streaming) the seconds to the first words.

MODEL_BACKEND in .env picks the route:
  claude = the hosted Claude models (your API key, a small bill per run)
  local  = a model on your own computer through Ollama (no key, no bill)

Every call also adds one line to runs/usage_log.jsonl: the model, the tokens and the seconds.
Your API key is never printed and never written to any file.
"""
import json
import os
import sys
import time
import urllib.request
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


def backend() -> str:
    return setting("MODEL_BACKEND").lower()


def model_name(size: str = "small") -> str:
    """The model for this route: size is "small" (almost everything) or "large" (the capstone comparison)."""
    if backend() == "local":
        return setting("LOCAL_MODEL_LARGE" if size == "large" else "LOCAL_MODEL_SMALL")
    return setting("MODEL_LARGE" if size == "large" else "MODEL_SMALL")


def call(prompt: str, text: str, size: str = "small", stream: bool = False,
         tools: list | None = None, run_tool=None, effort: str = "low", max_tokens: int = 4000) -> Result:
    """Send the prompt (the instructions) and the text (for example one ticket) to the model.

    tools and run_tool are optional: the model may ask for a tool, and run_tool(name, input) is
    your own code that decides what really happens and returns the result as text.
    """
    if backend() == "local":
        result = _call_local(prompt, text, size, stream, tools, run_tool, max_tokens)
    else:
        result = _call_claude(prompt, text, size, stream, tools, run_tool, effort, max_tokens)
    _log_usage(result)
    return result


# ---------------------------------------------------------------- the hosted route (Claude)

_client = None


def claude_client():
    global _client
    if _client is None:
        import anthropic
        setting("ANTHROPIC_API_KEY")  # stops with a plain message if the key is missing (never prints it)
        _client = anthropic.Anthropic()  # the SDK reads ANTHROPIC_API_KEY from the settings file
    return _client


def _call_claude(prompt, text, size, stream, tools, run_tool, effort, max_tokens) -> Result:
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
    return Result(text=reply, input_tokens=tokens_in, output_tokens=tokens_out,
                  seconds=time.perf_counter() - start, first_token_seconds=first,
                  model=message.model, stop_reason=message.stop_reason or "", calls=calls,
                  tool_calls=trace, raw=message.to_dict())


def count_tokens(text: str, prompt: str | None = None, size: str = "small") -> int:
    """How many input tokens the model would read for this text. On the hosted route this is free."""
    if backend() == "local":
        body = {"model": model_name(size), "stream": False, "options": {"num_predict": 1},
                "messages": ([{"role": "system", "content": prompt}] if prompt else [])
                + [{"role": "user", "content": text}]}
        return _ollama("/api/chat", body)["prompt_eval_count"]
    request = dict(model=model_name(size), messages=[{"role": "user", "content": text}])
    if prompt:
        request["system"] = prompt
    return claude_client().messages.count_tokens(**request).input_tokens


def model_info(size: str = "small") -> dict:
    """What the provider says about a model: its name and how many tokens fit in its window."""
    name = model_name(size)
    if backend() == "local":
        shown = _ollama("/api/show", {"model": name})
        window = next((v for k, v in shown.get("model_info", {}).items() if k.endswith("context_length")), None)
        return {"id": name, "display_name": name, "max_input_tokens": window, "max_tokens": None}
    m = claude_client().models.retrieve(name)
    return {"id": m.id, "display_name": m.display_name, "max_input_tokens": m.max_input_tokens,
            "max_tokens": m.max_tokens}


# ---------------------------------------------------------------- the local route (Ollama)

def _ollama(path: str, body: dict, stream: bool = False):
    url = setting("OLLAMA_URL").rstrip("/") + path
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    response = urllib.request.urlopen(request, timeout=600)
    if stream:
        return response
    with response:
        return json.loads(response.read().decode("utf-8"))


def _call_local(prompt, text, size, stream, tools, run_tool, max_tokens) -> Result:
    messages = [{"role": "system", "content": prompt}, {"role": "user", "content": text}]
    local_tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                     "parameters": t["input_schema"]}} for t in tools or []]
    start = time.perf_counter()
    first = None
    tokens_in = tokens_out = calls = 0
    trace = []
    while True:
        body = {"model": model_name(size), "messages": messages, "stream": stream,
                "options": {"num_predict": max_tokens}}
        if local_tools:
            body["tools"] = local_tools
        if stream:
            content, last = "", {}
            with _ollama("/api/chat", body, stream=True) as response:
                for line in response:
                    if not line.strip():
                        continue
                    last = json.loads(line.decode("utf-8"))
                    piece = last.get("message", {}).get("content", "")
                    if first is None and piece:
                        first = time.perf_counter() - start
                    content += piece
            data = dict(last, message={"role": "assistant", "content": content})
        else:
            data = _ollama("/api/chat", body)
        calls += 1
        tokens_in += data.get("prompt_eval_count", 0)
        tokens_out += data.get("eval_count", 0)
        asks = data["message"].get("tool_calls") or []
        if not asks or run_tool is None or calls >= 6:
            break
        messages.append(data["message"])
        for ask in asks:
            answer = run_tool(ask["function"]["name"], ask["function"]["arguments"])
            trace.append({"name": ask["function"]["name"], "input": ask["function"]["arguments"], "result": answer})
            messages.append({"role": "tool", "content": answer, "tool_name": ask["function"]["name"]})
    return Result(text=data["message"].get("content", ""), input_tokens=tokens_in, output_tokens=tokens_out,
                  seconds=time.perf_counter() - start, first_token_seconds=first, model=data.get("model", ""),
                  stop_reason=data.get("done_reason", ""), calls=calls, tool_calls=trace, raw=data)


# ---------------------------------------------------------------- the usage log

def _log_usage(result: Result) -> None:
    folder = ROOT / "runs"
    folder.mkdir(exist_ok=True)
    line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "backend": backend(), "model": result.model,
            "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
            "calls": result.calls, "seconds": round(result.seconds, 3)}
    with open(folder / "usage_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
