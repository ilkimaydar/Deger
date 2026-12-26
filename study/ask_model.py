#!/usr/bin/env python3
"""A hundred queries for each table, written by an open language model that knows the names and the ranges of the attributes and nothing else.
usage: ask_model.py out/written.json        (llama-cpp-python 0.3.38; the model file is loaded from huggingface.co and its SHA-256 is printed)"""
import hashlib, json, os, sys, time, urllib.request

MODELS = ["https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf", "https://huggingface.co/unsloth/Qwen3-8B-GGUF/resolve/main/Qwen3-8B-Q4_K_M.gguf"]
ROUNDS, EACH = int(os.environ.get("ROUNDS", 10)), 10
PROMPT = """You help to tune a database. A table holds {what}. Every record has these attributes:
{attributes}
Write {n} different range queries that users of this table will probably send. A query may limit one attribute, several or all of them. Answer with a JSON list of {n} objects. The keys of an object are the attributes that the query limits. The value of an attribute is a pair [low, high]; use null for an open end{extra}. Write nothing else. /no_think"""
TABLES = {
    "gbif": dict(what="observations of animals, plants and other organisms from all over the world", extra=". The value of taxon is a name and not a pair", attributes="""- taxon: scientific name of a taxon of any rank (kingdom, phylum, class, order, family, genus or species); it stands for all records below it
- lon: longitude in degrees, from -180 to 180
- lat: latitude in degrees, from -90 to 90
- date: day of the observation, from "1700-01-01" to "2026-11-30\"""", schema=dict(taxon="text", lon="number", lat="number", date="day")),
    "stack": dict(what="the questions and answers of the site Stack Overflow", extra="", attributes="""- posttypeid: 1 for a question, 2 for an answer
- creationdate: day on which the post was written, from "2008-07-31" to "2020-12-31"
- score: votes for minus votes against, from about -200 to about 30000
- answercount: number of answers to a question, from 0 to about 500""", schema=dict(posttypeid="number", creationdate="day", score="number", answercount="number"))}
KIND = dict(text={"type": "string"}, number={"type": "array", "items": {"type": ["number", "null"]}, "minItems": 2, "maxItems": 2}, day={"type": "array", "items": {"type": ["string", "null"]}, "minItems": 2, "maxItems": 2})

if __name__ == "__main__":
    from llama_cpp import Llama, LlamaGrammar
    t0, path, MODEL = time.time(), os.environ.get("MODEL_FILE", "model.gguf"), MODELS[0]
    for MODEL in MODELS if not os.path.exists(path) else []:
        try:
            urllib.request.urlretrieve(MODEL, path)
            break
        except OSError as e:
            print(MODEL, e, flush=True)
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 24):
            h.update(b)
    print("model", MODEL, os.path.getsize(path), "bytes, sha256", h.hexdigest(), round(time.time() - t0), "s", flush=True)
    lm = Llama(path, n_ctx=4096, n_threads=os.cpu_count(), seed=1, verbose=False)
    out = dict(model=MODEL, model_sha256=h.hexdigest(), temperature=0.8, top_p=0.95, prompts={}, queries={}, answers={})
    for name, t in TABLES.items():
        prompt = PROMPT.format(n=EACH, what=t["what"], attributes=t["attributes"], extra=t["extra"])
        out["prompts"][name], out["queries"][name], out["answers"][name] = prompt, [], []
        item = {"type": "object", "properties": {c: KIND[k] for c, k in t["schema"].items()}, "additionalProperties": False}
        try:
            grammar = LlamaGrammar.from_json_schema(json.dumps({"type": "array", "items": item, "minItems": EACH, "maxItems": EACH}), verbose=False)
        except Exception as e:
            grammar = print("without a grammar:", e, flush=True)
        for r in range(ROUNDS):
            a = lm.create_chat_completion([dict(role="user", content=prompt)], temperature=0.8, top_p=0.95, max_tokens=1800, seed=1000 + r, grammar=grammar)
            text = a["choices"][0]["message"]["content"]
            out["answers"][name].append(text)
            try:
                got = [q for q in json.loads(text[text.index("["):]) if isinstance(q, dict) and q]
            except ValueError:
                got = []
            out["queries"][name] += got
            print(f"{time.time() - t0:6.0f} s {name} round {r + 1}: {len(got)} queries, {a['usage']['completion_tokens']} tokens; first {json.dumps(got[:2])[:300]}", flush=True)
            os.makedirs(os.path.dirname(sys.argv[1]) or ".", exist_ok=True)
            json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
