#!/usr/bin/env python3
"""Write a tiny random-weight llama-architecture GGUF model for the jouleon-llm tests.

The model is useless as a language model on purpose: it only exists so the `local` backend
can be tested end to end (load, chat template, tokenizer, grammar-constrained sampling)
without downloading a real model. It has

- a byte-level BPE vocabulary (GPT-2 style): all 256 byte tokens, a few merges of JSON
  fragments and the ChatML control tokens, so any UTF-8 prompt can be tokenized,
- one transformer block with n_embd = 32 and random f32 weights (fixed seed, deterministic),
- a ChatML chat template in `tokenizer.chat_template`.

Usage (needs `pip install gguf numpy`):

    python3 scripts/llm/make_tiny_gguf.py crates/jouleon-llm/tests/data/tiny-llama.gguf

The output is byte-for-byte reproducible for a given gguf-py version and seed.
"""

import argparse
from pathlib import Path

import numpy as np
from gguf import GGUFWriter, TokenType

N_EMBD = 32
N_HEAD = 4
N_HEAD_KV = 2
N_FF = 64
N_LAYER = 1
N_CTX = 2048
SEED = 20261130

CHATML_TEMPLATE = (
    "{% for message in messages %}"
    "{{ '<|im_start|>' + message['role'] + '\\n' + message['content'] + '<|im_end|>' + '\\n' }}"
    "{% endfor %}"
    "{% if add_generation_prompt %}{{ '<|im_start|>assistant\\n' }}{% endif %}"
)

# Merged tokens: common JSON fragments of the tool-call protocol.
MERGES: list[tuple[str, str]] = [
    ("{", '"'),
    ('"', ":"),
    ('":', '"'),
    ('"', ","),
    ("t", "o"),
    ("to", "o"),
    ("too", "l"),
    ("a", "n"),
    ("an", "s"),
]


def bytes_to_unicode() -> dict[int, str]:
    """GPT-2's reversible byte -> printable unicode character map."""
    bs = list(range(ord("!"), ord("~") + 1))
    bs += list(range(ord("¡"), ord("¬") + 1))
    bs += list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return {b: chr(c) for b, c in zip(bs, cs)}


def vocabulary() -> tuple[list[str], list[int], list[str]]:
    byte_map = bytes_to_unicode()
    tokens = [byte_map[b] for b in range(256)]
    types = [TokenType.NORMAL] * 256
    merges = []
    for left, right in MERGES:
        enc_left = "".join(byte_map[b] for b in left.encode())
        enc_right = "".join(byte_map[b] for b in right.encode())
        merges.append(f"{enc_left} {enc_right}")
        tokens.append(enc_left + enc_right)
        types.append(TokenType.NORMAL)
    for special in ("<|endoftext|>", "<|im_start|>", "<|im_end|>"):
        tokens.append(special)
        types.append(TokenType.CONTROL)
    return tokens, types, merges


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", type=Path, help="path of the .gguf file to write")
    args = parser.parse_args()

    tokens, types, merges = vocabulary()
    n_vocab = len(tokens)
    rng = np.random.default_rng(SEED)

    def rand(*shape: int) -> np.ndarray:
        return (rng.standard_normal(shape) * 0.1).astype(np.float32)

    w = GGUFWriter(str(args.output), "llama")
    w.add_name("jouleon-tiny-test-llama (random weights, test only)")
    w.add_context_length(N_CTX)
    w.add_embedding_length(N_EMBD)
    w.add_block_count(N_LAYER)
    w.add_feed_forward_length(N_FF)
    w.add_head_count(N_HEAD)
    w.add_head_count_kv(N_HEAD_KV)
    w.add_layer_norm_rms_eps(1e-5)
    w.add_rope_dimension_count(N_EMBD // N_HEAD)
    w.add_vocab_size(n_vocab)
    w.add_file_type(0)  # all f32

    w.add_tokenizer_model("gpt2")
    w.add_tokenizer_pre("default")
    w.add_token_list(tokens)
    w.add_token_types(types)
    w.add_token_merges(merges)
    w.add_bos_token_id(tokens.index("<|endoftext|>"))
    w.add_eos_token_id(tokens.index("<|im_end|>"))
    w.add_add_bos_token(False)
    w.add_chat_template(CHATML_TEMPLATE)

    head_dim = N_EMBD // N_HEAD
    w.add_tensor("token_embd.weight", rand(n_vocab, N_EMBD))
    w.add_tensor("output_norm.weight", np.ones(N_EMBD, dtype=np.float32))
    w.add_tensor("output.weight", rand(n_vocab, N_EMBD))
    for i in range(N_LAYER):
        w.add_tensor(f"blk.{i}.attn_norm.weight", np.ones(N_EMBD, dtype=np.float32))
        w.add_tensor(f"blk.{i}.attn_q.weight", rand(N_EMBD, N_EMBD))
        w.add_tensor(f"blk.{i}.attn_k.weight", rand(N_HEAD_KV * head_dim, N_EMBD))
        w.add_tensor(f"blk.{i}.attn_v.weight", rand(N_HEAD_KV * head_dim, N_EMBD))
        w.add_tensor(f"blk.{i}.attn_output.weight", rand(N_EMBD, N_EMBD))
        w.add_tensor(f"blk.{i}.ffn_norm.weight", np.ones(N_EMBD, dtype=np.float32))
        w.add_tensor(f"blk.{i}.ffn_gate.weight", rand(N_FF, N_EMBD))
        w.add_tensor(f"blk.{i}.ffn_up.weight", rand(N_FF, N_EMBD))
        w.add_tensor(f"blk.{i}.ffn_down.weight", rand(N_EMBD, N_FF))

    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    print(f"wrote {args.output} ({args.output.stat().st_size} bytes, {n_vocab} tokens)")


if __name__ == "__main__":
    main()
