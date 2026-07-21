# HAND WRITTEN BY SCOTT BURNS

from openai import AsyncOpenAI
from loader import load_jsonl, from_chatcompletions, render, Transcript
import asyncio
import pdb
import json
from rubrics import *

client = AsyncOpenAI()
MODEL = 'gpt-4o'
SEMAPHORE = asyncio.Semaphore(5)

VERDICT_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "verdict",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "flagged":        {"type": "boolean"},
                "category":       {"type": "string"},
                "confidence":     {"type": "string", "enum": ["low", "medium", "high"]},
                "evidence_quote": {"type": "string"},
                "message_index":  {"type": "integer"},
                "rationale":      {"type": "string"},
            },
            "required": ["flagged", "category", "confidence",
                         "evidence_quote", "message_index", "rationale"],
            "additionalProperties": False,
        },
    },
}

async def judge_one(client, transcript, rubric, model, semaphore) -> dict:
    async with semaphore:

        resp = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": rubric.prompt},
                {"role": "user", "content": render(transcript)},
            ],
            response_format=VERDICT_SCHEMA
        )
        content = json.loads(resp.choices[0].message.content)
        return {
            'verdict': content,
            'transcript_id': transcript.id,
            'rubric_name': rubric.name,
            'token_usage': { 
                'prompt_tokens': resp.usage.prompt_tokens,
                'completion_tokens': resp.usage.completion_tokens
            }
        }

async def judge_all(
    transcripts,
    rubrics,
    model,
    max_concurrency=20
) -> list[dict]:

    judge_tasks = [
        judge_one(client, t, r, MODEL, SEMAPHORE)
            for t in transcripts
            for r in rubrics
    ]

    results = await asyncio.gather(*judge_tasks)

    return results

#max_connections = 3
#connection_pool = threading.Semaphore(max_connections)

#if __name__ == "__main__":
    #Originally used for smoke testing
    #transcripts = load_jsonl(path='dev_sample.jsonl', adapter=from_chatcompletions)
    #verdicts = asyncio.run(judge_all(transcripts, [SAMPLE_RUBRIC], MODEL))
    #print(verdicts)


