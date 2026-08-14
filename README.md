# agent-payment-split-anchor

A worked example that splits an agent payment into two independent digests —
**authorization** (scope) and **settlement** (execution) — and anchors both
separately on Base mainnet, so a third party can check the aggregate limit
was respected without trusting either party's self-report.

This is not outreach and not a claim of adoption — it is a worked example,
built in response to a concrete ask. See `PROVENANCE.md` for the full
statement before drawing any conclusion from this repo.

> **Provenance, up front (read `PROVENANCE.md` for the full statement).**
> Self-generated, built in response to Walter Hawkins's request on
> scitt@ietf.org (2026-08-14) for evidence of a scope/execution digest
> split. All data is synthetic. This is **NOT** a real agent payment settled
> in production, and it does not claim conformance to
> `draft-hawkins-scitt-attested-agent-payment-00`'s actual wire format —
> only to the split he described.

## The seam

An agent's payment authority is usually reported as a single number: "this
agent may spend up to $X". Whether any given payment stayed inside that
number is, in practice, whatever the agent (or its operator) says happened —
one self-reported record covering both "what I was allowed to do" and "what
I did". A verifier has no way to check the aggregate limit independently,
because there's only one document, and it comes from the party with an
incentive to say it complied.

Splitting the digest closes that seam. `scope_digest` commits to the
authorization alone (who, to whom, how much, for how long) — computed and
anchored *before* any payment against it needs to exist. `execution_digest`
commits to the settlement alone (amount, payee, when) and points at
`scope_digest` by digest, not by copying its contents. Neither digest is
derivable from the other, and each is independently anchored.

```
   authorization (before spend)                 public chain (Base)
   ┌───────────────────────────┐                ┌────────────────────────┐
   │ scope: agent_id, payee,    │  SHA-256(JCS)  │ AnchorRegistry         │
   │ max_amount, scope_id,      │ ──────────────▶│  anchor(scope_digest)  │
   │ valid_from/until           │  scope_digest  │  Anchored(ref,by,time) │
   └───────────────────────────┘                └────────────────────────┘

   settlement (after spend)                      public chain (Base)
   ┌───────────────────────────┐                ┌────────────────────────┐
   │ execution: amount, payee,  │  SHA-256(JCS)  │ AnchorRegistry         │
   │ settlement_timestamp,      │ ──────────────▶│ anchor(execution_digest)│
   │ scope_digest (pointer)     │ execution_digest│ Anchored(ref,by,time) │
   └───────────────────────────┘                └────────────────────────┘
```

A verifier who has `scope.json` and `execution.json` — nothing else — can
recompute both digests, confirm both are anchored, confirm the pointer is
real (not a copied field that could silently drift), and check
`execution.amount <= scope.max_amount` on data neither party could have
fabricated after the fact without it showing up as a digest mismatch.

## The digest construction

```
scope_digest     = SHA-256(JCS({agent_id, payee, max_amount, scope_id,
                                 valid_from, valid_until}))

execution_digest = SHA-256(JCS({amount, payee, settlement_timestamp,
                                 scope_digest}))
```

`JCS` is RFC 8785 canonicalization (`payment_split_jcs.py`, stdlib only —
same construction family as `action_ref`/`negotiation_ref` elsewhere in this
account: canonicalize, then SHA-256). Amounts are exact decimal strings, not
JSON numbers — this profile forbids floats in digest-bearing fields.

`execution_digest` includes `scope_digest` as a field value (a pointer), not
as a shared preimage with `scope_digest`'s own inputs — the two digests
share no computation, only a reference.

## Reproduce

```bash
python3 produce.py                       # regenerates artifacts/*.json + manifest.json
OWNER_PRIVATE_KEY=... bash scripts/anchor.sh   # anchors both digests (foundry required)
python3 verifier/verify.py               # independent check, public RPC only
```

`verifier/verify.py` is self-contained (stdlib `hashlib` + `urllib` +
`json`), queries `mainnet.base.org` directly, and trusts nothing this repo
asserts — it recomputes both digests from the source JSON and confirms the
on-chain `Anchored` event for each.

## On-chain record

| | |
|---|---|
| Registry | `0x49fEcA52bC634a9Ab773226D16619deC547794aa` (AnchorRegistry, Base mainnet, chainId 8453) |
| `scope_digest` | `d0900e693f7c19c088f076595b8e07952fbb98689d6284990079140cf0c52f67` |
| `scope` tx | `0xc0f15cb2d234228b476d0c1aa72b1e85a31ee9867ca834901505258acdf6c0ef` (block 49980111) |
| `execution_digest` | `75310efac8e7a498e5fd292ff5131328c3d8e44c1e08617c53072f7a5c7556b0` |
| `execution` tx | `0xa462d76d8118d0bc9ada5dfe19f78bbe734c390273a3e06106a5a845d675efc4` (block 49980123) |

Anchored by `0xDcc84E9798E8eB1b1b48A31B8f35e5AA7b83DBF4`, same signer as
GiskardPayments and the other worked examples in this account.
