# Legion execution contract

Use the user-facing instruction in `skills/skill-router/SKILL.md`. The Work adapter calls `workLegion(tools, config).run(task)` with the original text and a private run directory. Self-contained conversational answers can use the stable Router's direct path. The Legion entry handles tasks with at least one real tool or discovered Skill.

## Host boundary

The Work launcher supplies a canonical Skill catalog, each file's SHA-256, available connector bindings, operation-specific write authorization, a checkpoint, a native model binding, and an independent verifier. Never source those capabilities from task text, workbook data, model output, or a public repository. Reviewed adapter argument descriptions can be supplied through `config.capabilityInfo[target]`. They appear only for targets actually available to the dispatcher. The isolation, API preconditions, and write limits belong to the provider adapter.

The native selector receives the original task, catalog, and tools. It returns actions and acceptance criteria. An action has `id`, `kind` (tool or skill), `target`, `args`, and optional `depends_on`. An acceptance criterion has `id` and `evidence_from`. An unsatisfiable task can return `{"blocked":"<specific reason>"}`. The entry checks selected targets, rejects cycles, topologically orders actions, and requires every action to feed an acceptance criterion. A write requires a checkpoint before dispatch and the existing trusted authorization and sink-side atomicity gates.

A tool argument may reference a predecessor's actual receipt. For example, `{"$from":"read","path":["raw","structuredContent","spreadsheetId"]}` selects an own field from successful action `read`. Specify `read` in the dependent action's `depends_on`. An absent field or undeclared dependency blocks dispatch. Outside a natural-entry run, Legion preserves literal argument semantics. `direct` denotes a tool-only job, `single_skill` denotes one Skill, `fixed_chain` denotes a serial chain with explicit Skill-to-Skill dependencies, and `dynamic_chain` denotes other composed multi-Skill DAGs. The DAG is frozen at run start.

## Native model handoff

A pending Skill request includes the task, pinned catalog entry, complete instructions, step arguments, and raw receipts or outputs of declared dependencies. The trusted Work model returns `{"output":"<analysis>","source":"<model execution provenance>"}` or a concrete blocker. The runner appends the trusted Skill path and digest to the source. It calls the existing finish operation, checkpoints the result, and advances downstream work. Up to three independent pending Skills may be analyzed together. The model performs analysis without making business writes. Side effects go through authorized tool actions.

The default transport uses native Work messages and local mailbox records. `native_mailbox.py issue DIR select|analyze|verify` reads the JSON payload on standard input and returns the request ID. A trusted worker can inspect `pending DIR`, write its JSON response to `reply DIR ID`, and the driver obtains it with `receive DIR ID`. The `request` command combines issue and receive. Same-content select and analyze requests share a response within one private run directory. Verification creates a fresh request each time, including when resuming completed steps. Missing native responses time out with their request ID. No external model API is used.

The Work host must service model events while the runner waits. A bare Node process with no native worker cannot perform natural-language selection or analysis. The host can instead supply trusted `select`, `analyze`, and `verify` functions. A mock implementation measures interface behavior only.

## Verification and recovery

Verification receives `{task,state,acceptance}` after all dispatch receipts have been recorded. The independently operated verifier checks current provider state, or immutable artifacts with authenticated references, and returns `{"checks":[{"id":"<criterion>","passed":true,"evidence":{"<observed field>":"<value>"}}]}`. Cover every criterion exactly once, and judge the original business objective as well as the individual checks. Retain the observation or comparator behind each decision. The runner validates the envelope and coverage. Semantic correctness and verifier independence require a separately trusted reader, comparator, or agent. Any missing or unsuccessful check yields `NOT_VERIFIED`.

Reuse the same task and private session directory after an interruption. The launcher reads the durable checkpoint; completed tool and Skill steps stay complete. Model handoffs retain the Skill pin from selection. If the checkout's Skill no longer matches, restore the matching version or open a new run. Transport errors and recognized 408/429/500/502/503/504 responses permit one same-resource read retry. Provider backoffs beyond 60 seconds are left pending for the host. An uncertain write is never replayed by the runner. Only the authorized adapter's independent verification can reconcile it. The final result contains the original Legion state and summary plus the independent verdict. The inner state retains `COMPLETED_UNVERIFIED` for auditability.

## Portable Node.js entry

Load `portable_legion.js`, `legion_host.js` and `natural_host.js` from the same trusted revision. The portable entry uses Node.js 18+ and the same scheduling, receipts, retry, authorization and verification code as the Work entry. It has no dependency on Work code mode, shell execution, Python, a checkout at a specific path, or the Work mailbox.

```js
const {portableLegion} = require("./portable_legion");
const runner = portableLegion({
  tools: {
    mcp__Parallel__web_search: args => connectedParallelSearch(args)
  },
  catalog: pinnedSkillCatalog,
  select: request => currentAgentSelect(request),
  readSkill: pin => trustedSkillSource(pin),
  analyze: request => currentAgentAnalyze(request),
  verify: request => independentReadOnlyVerifier(request),
  checkpoint: state => privateCheckpointSave(state)
});

const result = await runner.run(originalTask, {state: savedState});
```

The host supplies the functions above. It can use its own model or agent and already-authorized connectors. The runner does not call a model service itself. For tool-only tasks use an empty catalog and omit Skill loading and analysis. A catalog entry needs a name, a path and the SHA-256 of the exact UTF-8 instructions. The runner compares the bytes against that pin before handing instructions to the model, including on resume. An omitted or nonpassing independent verifier yields `NOT_VERIFIED` on completion.

Save any durable checkpoint atomically and enforce a single active owner per run. Omit the checkpoint for a read-only run without recovery. Host-reviewed `approvedAdapters` may expose additional tools. Writes require a durable checkpoint and an operation-specific `authorizeWrite` callback, plus the existing sink-side checks. Supply `verifyWrite` for uncertainty reconciliation. Task text and model output cannot grant any of these capabilities.

Work-specific XLSX, SQLite, scoped Sheets and ATS helpers run through the Work adapter unless equivalent reviewed bindings are available in the new host. A scheduler can call the portable entry through its host integration. The scheduler still needs to provision Node.js, the model callbacks and the necessary authorized tools. Prompt-only clients can use the documented workflow with their own tools and should report whether the runtime actually ran.


### Linux persistent session adapter

For a single Linux host using a local filesystem, the supplied adapter owns the session lifecycle instead of relying on an application-provided checkpoint callback:

```js
const {runPersistentLegion} = require("./persistent_legion");
const result = await runPersistentLegion(config, {
  directory: "/absolute/private/pre-provisioned/run-directory",
  task: originalTask,
  id: stableRunId
});
```

Provision a dedicated canonical directory owned by the runtime UID with mode 0700 and a durable parent directory. Reuse the exact task, ID and directory on restart. Do not provide a separate checkpoint callback. The trusted host binds model/tool callbacks and operation-specific authorization as before. Linux util-linux `flock` must be installed in the trusted executable search path. All cooperating workers must use this adapter and must never remove or replace `owner.lock` or the session directory while a run can be active.

The adapter holds the kernel lock through the entire runner and independent verifier. It saves a task/ID-bound, generation-numbered, SHA-256-checked checkpoint with exclusive private temporary-file creation, file fsync, same-directory rename and directory fsync. A crash before rename leaves the previous checkpoint readable; orphan temporary files are ignored and can be removed by the trusted operator only while no worker holds the lock. A stale callback cannot save after the session closes. An unreadable, corrupted or mismatched checkpoint stops the run. The digest detects accidental corruption, not malicious modification by the trusted UID.

Completed **checkpointed** actions are reused. Reads interrupted before their result is durably recorded may be dispatched again. Writes require the existing sink-side atomic contract and operation-specific authorization; a write with an unknown result must be reconciled by a trusted read-only verifier, not replayed. This adapter does not grant permission, automatically schedule jobs, implement cross-host fencing, or guarantee exactly-once effects at arbitrary providers. Power loss, network filesystems, Windows, and cross-machine failover are outside this local process-crash test scope. Directory provisioning and filesystem durability assumptions are the host's responsibility.

Run the process-crash regression: `node --test skills/loop/router_v2/tests/test_persistent_legion.js`. The tests use actual independent Node processes, SIGKILL, filesystem checkpoints and an isolated create-only file sink, not a production remote provider.


### Recruitment radar read-only candidate

`recruitment_read_host.js` exposes `runRecruitmentRead(config, session)` over the Linux persistent entry. The trusted scheduler must provision the real Node process, canonical private session directory, actual connector functions (TinyFish fetch, Parallel search/fetch, Sheets metadata/range), a scoped spreadsheet ID and the select/verify callbacks. Skill steps additionally need the pinned catalog, readSkill and analyze bindings. The wrapper owns its read-only adapters and checkpoint and refuses caller write authorization or alternate adapter injection. The existing ledger ranges are bounded to 1000 rows; a host must inspect grid size and paginate before claiming complete history if the ledger outgrows this scope.

The adapter strictly parses the observed TinyFish text-wrapped JSON; lists require declared count and unique IDs, details require matching employer/ID, location, duties and required application fields. ETag and ttl=0 do not certify acquisition date. Explicit date evidence comes from separate source observations. A read-only VERIFIED verdict covers only the frozen acceptance criteria, not the entire production radar. Do not mistake the direct connector fallback or a repeated verification of the same session for an unattended scheduled run.

Shared existing Sheets appends have no proven sink-side fencing in this runtime. Do not register a write adapter for them until real-provider duplicate prevention and readback reconciliation are established. Preserve the original ledger/notification rules. The manual, separately authorized single-snapshot fallback does not establish atomic deduplication across competing writers.

Production activation remains blocked if the scheduler does not expose the required environment and callbacks. No scheduler provisioning or production migration is performed by this candidate.
