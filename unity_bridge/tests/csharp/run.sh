#!/usr/bin/env bash
# Compile and run the C# side-channel and DiffDrive checks under Mono, outside Unity, and (re)write the golden
# file the Python tests compare against.
#
#   bash unity_bridge/tests/csharp/run.sh [ML_AGENTS_REPO] [OUT_JSON]
#
# ML_AGENTS_REPO  a checkout of https://github.com/Unity-Technologies/ml-agents at release/4.2.0
#                 (default: $ML_AGENTS_REPO, else /home/claude/dl/ml-agents-release-4.2.0/repo)
# OUT_JSON        default: unity_bridge/tests/data/csharp_golden.json
# CART_JSON       env var, default unity/com.pnw.campus-sim/Campus/cart.json if it exists, else /tmp/ue_try/cart.json
#                 (written by tools/unity_export.py)
#
# Needs csc and mono on PATH (Mono 6.12 was used: conda-forge "mono"), or CSC / MONO set to their paths.
# Compiled together: ML-Agents' own Runtime/SideChannels/{SideChannel,SideChannelManager,OutgoingMessage,
# IncomingMessage,EnvironmentParametersChannel}.cs, Runtime/{EnvironmentParameters,Sampler,UnityAgentsException}.cs
# and Runtime/Inference/Utils/{RandomNormal,Multinomial}.cs, our Runtime/Bridge/CampusSideChannel.cs,
# DiffDrive.cs and CartConfig.cs, and UnityStubs.cs (stand-ins for UnityEngine.Debug, Vector3, four Mathf functions, the
# RuntimeInitializeOnLoadMethod attribute and Academy.IsInitialized). UNITY_EDITOR is defined so the
# Editor-only parts compile too.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$here/../../.." && pwd)"
mla="${1:-${ML_AGENTS_REPO:-/home/claude/dl/ml-agents-release-4.2.0/repo}}"
out="${2:-$repo_root/unity_bridge/tests/data/csharp_golden.json}"
csc="${CSC:-csc}"
mono="${MONO:-mono}"

rt="$mla/com.unity.ml-agents/Runtime"
bridge="$repo_root/unity/com.pnw.campus-sim/Runtime/Bridge"
version="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$mla/com.unity.ml-agents/package.json" | head -1)"
commit="$(git -C "$mla" rev-parse --short HEAD 2>/dev/null || echo unknown)"

build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT

cart_json="${CART_JSON:-}"
if [ -z "$cart_json" ]; then
  if [ -f "$repo_root/unity/com.pnw.campus-sim/Campus/cart.json" ]; then
    cart_json="$repo_root/unity/com.pnw.campus-sim/Campus/cart.json"
  else
    cart_json=/tmp/ue_try/cart.json
  fi
fi

"$csc" -nologo -langversion:9.0 -define:UNITY_EDITOR -r:System.Json.dll -out:"$build/harness.exe" \
  "$rt/SideChannels/SideChannel.cs" \
  "$rt/SideChannels/SideChannelManager.cs" \
  "$rt/SideChannels/OutgoingMessage.cs" \
  "$rt/SideChannels/IncomingMessage.cs" \
  "$rt/SideChannels/EnvironmentParametersChannel.cs" \
  "$rt/EnvironmentParameters.cs" \
  "$rt/Sampler.cs" \
  "$rt/Inference/Utils/RandomNormal.cs" \
  "$rt/Inference/Utils/Multinomial.cs" \
  "$rt/UnityAgentsException.cs" \
  "$bridge/CampusSideChannel.cs" \
  "$bridge/DiffDrive.cs" \
  "$bridge/CartConfig.cs" \
  "$here/UnityStubs.cs" \
  "$here/Harness.cs"

mkdir -p "$(dirname "$out")"
"$mono" "$build/harness.exe" "$out" "com.unity.ml-agents $version ($commit)" "$("$mono" --version | head -1)" "$cart_json"
