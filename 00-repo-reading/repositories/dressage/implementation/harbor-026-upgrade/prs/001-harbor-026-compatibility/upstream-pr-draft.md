# Upgrade the Dressage Harbor integration to 0.26.0

Part of #44

Move the exact Harbor pin from `0.18.0` to `0.26.0` while preserving local bwrap rollouts and Slime training-sample collection. JobPlan pre-warming and GPU idle-time benchmarks are follow-up work.

## Review focus

- **Trial routing.** Harbor resolves the endpoint and credential separately. Dressage binds and checks them together on each trial's agent config copy. In supported jobs, Dressage supplies both values.
- **Training seed.** The bundled training profile exposed an existing overflow in `base + request sequence`. The Gateway wraps only out-of-range sums and carries the selected seed through protocol conversion.

## Validation on `06d4c24`

The candidate wheel loaded with Harbor 0.26.0 and BlackboxServer 1.1.0. `python -m pytest -q tests/integrations/harbor` ran **189 passing tests**, with **8 opt-in E2E cases deselected**.

| Entry point | Observed result |
| --- | --- |
| Normal CLI rollout | The request reached the Proxy. Reward 1, one bundle committed, route released. |
| CLI cancellation after the request reached the Proxy | SIGINT produced CANCEL then END. Zero bundles committed, route released. |
| Slime rollout with one retry | The JobResult, manifest, reward and returned sample all identified attempt 2. Its four trainable tokens matched the selected trajectory. |

These runs used bwrap, Claude Code and a local inference fixture. Live E2B and GPU weight updates remain unverified.

<details>
<summary>Review the 10 commits individually</summary>

| Commit | Failure | Fix or regression check |
| --- | --- | --- |
| [8827b11](https://github.com/dextermayhewjd/Dressage-contrib/commit/8827b11) | bwrap rejected preflight options | Forward options to Harbor before running bwrap checks. |
| [8023acd](https://github.com/dextermayhewjd/Dressage-contrib/commit/8023acd) | Logs could be copied onto themselves | Direct mounts need zero downloads, alternate mounts one. Both preserve the bytes. |
| [600b8cd](https://github.com/dextermayhewjd/Dressage-contrib/commit/600b8cd) | Verifier fixture used agent mounts | Test-only. Assert the mount targets for each role. |
| [e6c0ce4](https://github.com/dextermayhewjd/Dressage-contrib/commit/e6c0ce4) | Verifier assumed an `environment/` directory | Harbor uploads tests into an empty `/tests` and returns reward 1. |
| [8f51d19](https://github.com/dextermayhewjd/Dressage-contrib/commit/8f51d19) | First log write failed with automount off | Create sandbox-owned output directories and recover the Oracle log. |
| [a1087bb](https://github.com/dextermayhewjd/Dressage-contrib/commit/a1087bb) | Install and runtime checks required 0.18.0 | Pin 0.26.0 and verify CLI plugin discovery and DAPO startup. |
| [b589289](https://github.com/dextermayhewjd/Dressage-contrib/commit/b589289) | Re-enabling loopback failed before inference | Start the relay when loopback is already up. |
| [73347a1](https://github.com/dextermayhewjd/Dressage-contrib/commit/73347a1) | Codex could pair the old endpoint with the trial token | Verify the endpoint and credential on the trial copy. |
| [e0a2a04](https://github.com/dextermayhewjd/Dressage-contrib/commit/e0a2a04) | Terminus-2 could omit `/v1` in `both` mode | Both explicit Chat format settings reach `/v1/chat/completions`. |
| [06d4c24](https://github.com/dextermayhewjd/Dressage-contrib/commit/06d4c24) | Generated seeds could exceed signed int64 | Preserve legal values across three protocols. Listing models leaves the sequence unchanged. |

</details>

## Compatibility and maintainer input

The tested 0.18 checkpoint was rejected on 0.26. Use a separate output directory when trying the upgrade. An empty host directory mounted at `/logs` also remains a known compatibility gap.

1. Should a live E2B rollout pass before switching the pin?
2. NeMo is unsupported, but an explicit protocol override can still select it. A generated workflow can expose the trial token in debug logs. Should Dressage reject NeMo before allocating a credential?
