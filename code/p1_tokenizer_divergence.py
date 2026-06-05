#!/usr/bin/env python3
"""
P1 implikacja — empiryczna rozbieżność tokenizacji znak unikodowy vs ASCII.
RUN w VS Code (wymaga sieci do pobrania słowników tokenizerów).
Daje twarde liczby tokenów do dyskusji (zamiast argumentu bajtowego).

pip install tiktoken transformers
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

PAIRS = [
    ("anti—inflammatory", "anti-inflammatory"),   # em-dash vs hyphen
    ("300–500 mg", "300-500 mg"),                  # en-dash vs hyphen
    ("post‐hoc", "post-hoc"),                       # unicode hyphen vs hyphen
    ("β-blocker", "beta-blocker"),                  # greek beta vs 'beta'
    ("5 kg", "5 kg"),                                # NBSP vs space
    ("p = 0.05", "p = 0.05"),                  # NBSP vs space
]

def report_tiktoken():
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")  # GPT-4 / text-embedding-3
    print("\n=== tiktoken cl100k_base (GPT-4, text-embedding-3) ===")
    for u, a in PAIRS:
        tu, ta = enc.encode(u), enc.encode(a)
        flag = "DIFF" if tu != ta else "same"
        print(f"  {u!r:22} {len(tu)} tok  vs  {a!r:16} {len(ta)} tok  [{flag}]")

def report_hf(model_id, label):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model_id)
    print(f"\n=== {label} ({model_id}) ===")
    for u, a in PAIRS:
        tu, ta = tok.encode(u), tok.encode(a)
        flag = "DIFF" if tu != ta else "same"
        print(f"  {u!r:22} {len(tu)} tok  vs  {a!r:16} {len(ta)} tok  [{flag}]")

if __name__ == "__main__":
    for fn in (
        report_tiktoken,
        lambda: report_hf("meta-llama/Llama-3.1-8B", "Llama 3.1"),
        lambda: report_hf("mistralai/Mistral-7B-v0.3", "Mistral 7B"),
    ):
        try:
            fn()
        except Exception as e:
            print(f"  [pominięto: {e}]")
