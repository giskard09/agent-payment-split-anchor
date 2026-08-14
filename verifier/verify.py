#!/usr/bin/env python3
"""
Independent verifier for agent-payment-split-anchor. Trusts nothing we
assert:

  1. recomputes scope_digest from scope.json,
  2. recomputes execution_digest from execution.json (which must point at
     the recomputed scope_digest, not just carry a copy of it),
  3. queries Base mainnet for the AnchorRegistry `Anchored` event whose
     indexed `ref` equals each recomputed digest, separately,
  4. PASSES only if both digests recompute correctly, the pointer is
     consistent, and both are anchored on-chain.

Stdlib only (hashlib + urllib + json). Anchor block hints only say where to
look; the cryptographic bind (recomputed digest == on-chain ref) is the
proof.

Usage: python3 verify.py [--rpc URL]
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from payment_split_jcs import digest_hex  # noqa: E402

ANCHOR_REGISTRY = "0x49fEcA52bC634a9Ab773226D16619deC547794aa"
# keccak256("Anchored(bytes32,address,uint256)")
ANCHORED_TOPIC0 = "0xfe2289542f7a0110ac112c3a4d712afdcaaf2900a1326f4e6f340b563a0e8734"
DEFAULT_RPC = "https://mainnet.base.org"


def rpc(url, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json", "User-Agent": "agent-payment-split-anchor-verifier/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.loads(r.read())
    if "error" in out:
        raise RuntimeError(f"RPC {method} error: {out['error']}")
    return out["result"]


def check_anchor(rpc_url, ref, block_hint, head):
    logs = rpc(rpc_url, "eth_getLogs", [{
        "address": ANCHOR_REGISTRY,
        "fromBlock": hex(max(0, block_hint - 25)),
        "toBlock": hex(min(block_hint + 25, head)),
        "topics": [ANCHORED_TOPIC0, ref],
    }])
    return logs[0] if logs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc", default=os.environ.get("BASE_RPC", DEFAULT_RPC))
    args = ap.parse_args()
    art = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "artifacts"))

    scope = json.load(open(os.path.join(art, "scope.json")))
    execution = json.load(open(os.path.join(art, "execution.json")))
    anchor = json.load(open(os.path.join(art, "anchor.json")))

    # 1. Identity: recompute scope_digest over scope.json's own bytes.
    recomputed_scope = digest_hex(scope)
    print(f"recomputed scope_digest     : {recomputed_scope}")
    if recomputed_scope != anchor["scope_digest"]:
        print("\nFAIL: recomputed scope_digest does not match anchor.json")
        sys.exit(1)
    print("  scope_digest identity     : OK")

    # 2. Identity + pointer: recompute execution_digest, and require that
    # execution.json's own scope_digest field equals the digest just
    # recomputed above -- not merely equals anchor.json's copy of it.
    if execution.get("scope_digest") != recomputed_scope:
        print("\nFAIL: execution.json's scope_digest does not point at the "
              "recomputed scope_digest")
        sys.exit(1)
    recomputed_execution = digest_hex(execution)
    print(f"recomputed execution_digest : {recomputed_execution}")
    if recomputed_execution != anchor["execution_digest"]:
        print("\nFAIL: recomputed execution_digest does not match anchor.json")
        sys.exit(1)
    print("  execution_digest identity : OK")
    print("  scope pointer consistency : OK (execution -> scope, not shared preimage)")

    # 3. Sanity the two digests are genuinely distinct (not derivable from
    # each other by construction) -- a split that collapses to one value
    # would defeat the whole point.
    if recomputed_scope == recomputed_execution:
        print("\nFAIL: scope_digest == execution_digest (split did not hold)")
        sys.exit(1)

    # 4. On-chain: each digest anchored separately.
    head = int(rpc(args.rpc, "eth_blockNumber", []), 16)

    scope_log = check_anchor(args.rpc, "0x" + recomputed_scope, int(anchor["scope_block"]), head)
    if not scope_log:
        print(f"\nFAIL: no Anchored event for scope_digest near block {anchor['scope_block']}")
        sys.exit(1)
    print(f"\nscope_digest on-chain        : tx {scope_log['transactionHash']} "
          f"(block {int(scope_log['blockNumber'], 16)})")

    exec_log = check_anchor(args.rpc, "0x" + recomputed_execution, int(anchor["execution_block"]), head)
    if not exec_log:
        print(f"\nFAIL: no Anchored event for execution_digest near block {anchor['execution_block']}")
        sys.exit(1)
    print(f"execution_digest on-chain    : tx {exec_log['transactionHash']} "
          f"(block {int(exec_log['blockNumber'], 16)})")

    print("\nPASS: scope_digest and execution_digest each recompute correctly,")
    print("      the split holds (two distinct digests, one pointer not a")
    print("      shared preimage), and both are anchored on-chain separately.")
    print("      A third party can now check amount <= max_amount from these")
    print("      two independently-anchored documents, without trusting a")
    print("      self-report of either.")


if __name__ == "__main__":
    main()
