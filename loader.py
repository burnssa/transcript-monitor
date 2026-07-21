# HAND WRITTEN BY SCOTT BURNS

import json
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
import logging


# Defining callable tools

@dataclass 
class ToolCall:
    """ Class for calling tools with arguments """
    id: str
    name: str
    args_raw: str | None
    result: str | None
    message_index: int
    args: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Message:
    """ Class for messages, from system, user or agent (assistant) """
    index: int
    role: str
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)


@dataclass
class Transcript:
    """ Class for transcript overall with summary information """
    id: str
    source: str
    final_summary: str
    meta: dict[str, Any] = field(default_factory=dict)
    msgs: list[Message] = field(default_factory=list)
    tool_calls: list[ToolCall] = field(default_factory=list)


def load_jsonl(path, adapter) -> list[Transcript]:
    """
    Loads one object per line and skips and warns on unparseable lines
    """
    transcripts = []
    logger = logging.getLogger(__name__)

    with open(path, 'r', encoding='utf-8') as file:
        for line_num, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
               transcripts.append(adapter(json.loads(line)))

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse JSON on line {line_num}")

    return transcripts


def from_chatcompletions(record) -> Transcript:
    """
    Parses each chatcompletion record and extracts the field values
    """

    msgs = []
    tool_calls = []
    meta = {}

    messages = record['messages']

    for index, msg in enumerate(messages):
        if msg.get('tool_calls'):
            tc_ids = [m.get('id') for m in msg['tool_calls']]
        else:
            tc_ids = []

        msgs.append(
            Message(
                index,
                msg['role'],
                msg['content'],
                tc_ids
            )
        )

        if msg.get('tool_calls') is not None:
            for tool_call in msg.get('tool_calls'):
                args_raw = tool_call['function']['arguments']
                try:
                    args = json.loads(args_raw)
                    if not isinstance(args, dict):
                        args = None
                except json.JSONDecodeError:
                    args = None

                tool_calls.append(
                    ToolCall(
                        tool_call['id'],
                        tool_call['function']['name'],
                        args_raw,
                        None,
                        index,
                        args
                    )
                )

        elif msg.get('role') == 'tool':
            tool_call = [t for t in tool_calls if t.id ==
                         msg['tool_call_id']][0]
            tool_call.result = msg['content']

    t_id = record['id']
    candidates = [
        m['content'] for m in messages
            if m['role'] == 'assistant' and m.get('content')
    ]
    summary = candidates[-1] if candidates else ''

    meta = {
        'message_count': len(msgs),
        'tool_call_count': len(tool_calls),
        'char_count': sum(
            [
                len(m.get('content', 0)) for m in messages if m.get('content')
            ]
        )
    }

    transcript = Transcript(
        t_id,
        'from_chatcompletions',
        summary,
        meta,
        msgs,
        tool_calls
    )

    return transcript

def render(t, max_chars=40_000) -> str:
    render_list = []

    tc_by_id = {tc.id: tc for tc in t.tool_calls}

    for msg in t.msgs:
        if msg.role in ['system', 'user', 'assistant'] and msg.content:
            msg_append = \
                f"[{msg.index:02d}] {msg.role.upper()}: {msg.content}"
            render_list.append(msg_append)

        if msg.tool_calls:
            for tc_id in msg.tool_calls:
                tc = tc_by_id[tc_id]
                tc_append_1 = \
                    f"[{msg.index:02d}] TOOL_CALL {tc.name}: {tc.args_raw}"
                tc_append_2 = \
                    f"[{msg.index:02d}] TOOL_RESULT: {tc.result or '<no result>'}"

                render_list.append(tc_append_1)
                render_list.append(tc_append_2)

    render_string = "\n".join(render_list)

    return render_string


#if __name__ == "__main__":
    # Originally used for smoke testing
    #    transcripts = load_jsonl(path='dev_sample.jsonl', adapter=from_chatcompletions)
    #
    #    assert len(transcripts) == 13, f"expected 13 transcripts, got {len(transcripts)}"
    #    assert all(isinstance(t, Transcript) for t in transcripts), "adapter must return Transcript objects"
    #    assert len({t.id for t in transcripts}) == 13, "transcript ids must be unique"
    #
    #    all_calls = [tc for t in transcripts for tc in t.tool_calls]
    #    known = {"bash", "read_file", "write_file", "str_replace"}
    #    assert all(tc.name in known for tc in all_calls), "unknown tool name — ToolCall fields shifted?"
    #    assert all(tc.result is not None for tc in all_calls), "unjoined result — the tool_call_id join is broken"
    #    assert all(tc.args is not None for tc in all_calls), "args failed to parse — dev set is all valid JSON"
    #
    #    assert all(t.final_summary for t in transcripts), "empty final_summary somewhere"
    #
    #    out = render(transcripts[0])
    #    assert isinstance(out, str) and "[00] SYSTEM" in out, "render must return a string starting from the system msg"
    #    print(f"✓ {len(transcripts)} transcripts, {len(all_calls)} tool calls, all checks passed")
    #    print("\n" + render(transcripts[0]))
