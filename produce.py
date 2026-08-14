#!/usr/bin/env python3
"""
Build the two-digest split for an agent payment and emit the digests that get
anchored on-chain, separately.

PROVENANCE / HONESTY: this is a self-generated worked example, built in
response to Walter Hawkins's request on scitt@ietf.org (2026-08-14) for
concrete evidence of a scope/execution digest split. All data below is
synthetic. This is NOT a real agent payment settled in production. See
PROVENANCE.md.

The construction:

  scope_digest     = SHA-256(JCS({agent_id, payee, max_amount, scope_id,
                                   valid_from, valid_until}))
                      -- the authorization: what this agent is allowed to
                      spend, to whom, and for how long.

  execution_digest = SHA-256(JCS({amount, payee, settlement_timestamp,
                                   scope_digest}))
                      -- the settled payment: what actually moved, pointing
                      at scope_digest (not sharing its preimage).

Neither digest is derivable from the other. A third party who has both
scope.json and execution.json can check amount <= max_amount, payee
consistency, and the validity window independently -- without trusting
whatever the agent (or its operator) chooses to self-report about the same
transaction.
"""
import json
import os

from payment_split_jcs import digest_hex

OUT = os.path.join(os.path.dirname(__file__), "artifacts")
ANCHOR_REGISTRY = "0x49fEcA52bC634a9Ab773226D16619deC547794aa"


def main():
    os.makedirs(OUT, exist_ok=True)

    # --- scope: the authorization, independent of any particular payment ---
    scope = {
        "agent_id": "agent:demo-payments-agent@0.1.0",
        "payee": "wallet:evm:0x000000000000000000000000000000000BEEF1",
        "max_amount": "500.00",  # exact decimal string, never a JSON float
        "scope_id": "agent-payment-split-anchor:scope-conformance-demo-001",
        "valid_from": "2026-08-14T00:00:00Z",
        "valid_until": "2026-09-14T00:00:00Z",
    }
    scope_digest = digest_hex(scope)

    # --- execution: the settled payment, pointing at scope_digest ----------
    execution = {
        "amount": "480.00",  # <= scope.max_amount -- checkable by a third party
        "payee": "wallet:evm:0x000000000000000000000000000000000BEEF1",
        "settlement_timestamp": "2026-08-14T12:00:00Z",
        "scope_digest": scope_digest,
    }
    execution_digest = digest_hex(execution)

    def w(name, data):
        with open(os.path.join(OUT, name), "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")

    w("scope.json", scope)
    w("execution.json", execution)
    # exact canonical bytes each digest is computed over (transparency):
    with open(os.path.join(OUT, "scope.canonical"), "wb") as f:
        from payment_split_jcs import jcs
        f.write(jcs(scope))
    with open(os.path.join(OUT, "execution.canonical"), "wb") as f:
        from payment_split_jcs import jcs
        f.write(jcs(execution))

    manifest = {
        "description": (
            "Worked example: scope/execution digest split for an agent "
            "payment, both anchored separately on Base mainnet -- so the "
            "aggregate limit is checkable by a third party, not self-reported."
        ),
        "provenance": (
            "Self-generated, built in response to Walter Hawkins's request on "
            "scitt@ietf.org (2026-08-14, draft-hawkins-scitt-attested-agent-"
            "payment-00). All data synthetic. NOT a real agent payment settled "
            "in production."
        ),
        "scope_digest": scope_digest,
        "execution_digest": execution_digest,
        "scope_anchor_ref_bytes32": "0x" + scope_digest,
        "execution_anchor_ref_bytes32": "0x" + execution_digest,
        "anchor_registry": ANCHOR_REGISTRY,
        "anchor_chain": "Base mainnet (chainId 8453)",
        "digest_construction": {
            "scope_digest": "SHA-256(JCS({agent_id, payee, max_amount, scope_id, valid_from, valid_until}))",
            "execution_digest": "SHA-256(JCS({amount, payee, settlement_timestamp, scope_digest}))",
        },
    }
    w("manifest.json", manifest)

    print("=== agent-payment-split-anchor : producer ===")
    print(f"scope_digest     : {scope_digest}")
    print(f"execution_digest : {execution_digest}")
    print(f"ANCHOR (scope)   : 0x{scope_digest}")
    print(f"ANCHOR (exec)    : 0x{execution_digest}")
    print(f"artifacts ->     : {OUT}/")


if __name__ == "__main__":
    main()
