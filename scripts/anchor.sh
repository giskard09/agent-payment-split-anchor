#!/usr/bin/env bash
# Anchor scope_digest and execution_digest into AnchorRegistry on Base
# mainnet, as two separate transactions. Permissionless anchor(bytes32).
# Reads both refs from artifacts/manifest.json.
#
# Requires: foundry (cast) and OWNER_PRIVATE_KEY in the environment (never
# committed). The signer address is the anchoredBy recorded on-chain.
set -euo pipefail

REGISTRY="0x49fEcA52bC634a9Ab773226D16619deC547794aa"
RPC="${BASE_RPC:-https://mainnet.base.org}"
ART="$(cd "$(dirname "$0")/.." && pwd)/artifacts"

SCOPE_REF="$(python3 -c 'import json;print(json.load(open("'"$ART"'/manifest.json"))["scope_anchor_ref_bytes32"])')"
EXEC_REF="$(python3 -c 'import json;print(json.load(open("'"$ART"'/manifest.json"))["execution_anchor_ref_bytes32"])')"

: "${OWNER_PRIVATE_KEY:?set OWNER_PRIVATE_KEY in env}"

echo "Anchoring scope_digest:     $SCOPE_REF"
cast send "$REGISTRY" "anchor(bytes32)" "$SCOPE_REF" \
  --rpc-url "$RPC" \
  --private-key "$OWNER_PRIVATE_KEY" \
  --json

echo "Anchoring execution_digest: $EXEC_REF"
cast send "$REGISTRY" "anchor(bytes32)" "$EXEC_REF" \
  --rpc-url "$RPC" \
  --private-key "$OWNER_PRIVATE_KEY" \
  --json
