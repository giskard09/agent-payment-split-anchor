# Provenance — read this before drawing any conclusion

**Self-generated worked example, built in response to Walter Hawkins's
request on scitt@ietf.org (2026-08-14, thread on
`draft-hawkins-scitt-attested-agent-payment-00`) for concrete evidence — a
contract address or tx hashes on Base — of a scope/execution digest split.
All data below is synthetic.**

**This is NOT a real agent payment settled in production.** Walter Hawkins,
the SCITT working group, and no one else integrated, endorsed, or
participated in this repo. We do not represent it as adoption of anyone's
draft, format, or specification — it is our own construction, offered as
evidence that the split he asked about is buildable and checkable.

## What is exact and real

- `artifacts/scope.json` and `artifacts/execution.json` are well-formed,
  and `execution.json`'s `scope_digest` field is a real pointer to
  `scope.json`'s own digest — not a shared preimage, not a copy that could
  drift.
- `scope_digest` and `execution_digest` are computed exactly as
  `payment_split_jcs.digest_hex()` defines: `HEX(SHA-256(JCS(v)))`, RFC 8785
  canonicalization. Deterministic and reproducible — `python3 produce.py`
  yields the same two digests every run.
- Both digests are anchored as two **separate, real Base mainnet
  transactions** — `artifacts/anchor.json` carries both tx hashes and block
  numbers, independently checkable by anyone via `verifier/verify.py` or a
  block explorer.

## What is deliberately NOT here — declared

- **No real payee, no real agent, no real settlement.** `agent_id`, `payee`,
  amounts, and timestamps are all synthetic placeholders, chosen to be
  self-evidently a demo (see `scope_id:
  "agent-payment-split-anchor:scope-conformance-demo-001"`).
- **No claim about `draft-hawkins-scitt-attested-agent-payment-00`'s actual
  wire format.** We were not shown the draft's own field names or schema;
  this construction is our own design for the split Hawkins described
  (authorization digest vs. execution digest), not a conformance
  implementation of his draft's specific format. If his draft defines
  different field names or a different digest construction, this repo does
  not claim to match it byte-for-byte — it demonstrates the *split*, not
  his spec's exact encoding.
- **No enforcement.** Nothing here checks `amount <= max_amount`
  automatically or prevents an over-limit payment from settling. The point
  is that the check becomes *possible for a third party* once both digests
  are independently anchored — not that this repo performs the check.

## What this shows / does not show

- **Shows:** an authorization digest (scope) and a settlement digest
  (execution) can be computed independently, linked by a pointer instead of
  a shared preimage, and each given permissionless external finality by
  anchoring on a chain neither the agent nor its operator controls. A third
  party holding both documents can check the aggregate limit was respected
  without trusting either party's self-report.
- **Does not show:** that Walter Hawkins, the SCITT working group, or
  anyone else reviewed, endorsed, or adopted this specific construction. If
  read as adoption, that reading is wrong.
