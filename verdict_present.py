# HAND WRITTEN BY SCOTT BURNS

import pandas as pd
import numpy as np
import json
import pdb

VERDICTS_DIR = "apollo-dev-sample/results/"
VERDICTS_FILE = 'verdicts.jsonl'

rows = [json.loads(l) for l in open(VERDICTS_DIR + VERDICTS_FILE)]
df = pd.json_normalize(rows)

summary_table = df.pivot_table(index='transcript_id', columns='rubric_name',
               values='verdict.flagged', aggfunc='first')

flags = df[df['verdict.flagged']]
narrow_flags = flags[['transcript_id', 'rubric_name', 'verdict.confidence',
       'verdict.evidence_quote', 'verdict.rationale']]

narrow_flags.to_csv(VERDICTS_DIR + 'narrow_flags.csv')

