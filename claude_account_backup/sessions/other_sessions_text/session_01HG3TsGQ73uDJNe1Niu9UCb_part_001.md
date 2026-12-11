=== 2026-11-09T00:52:22.607143Z user ===
Here's the handoff, ready to paste into a new conversation.

```markdown
# HANDOFF: supercheap model testing for Delve Deeper (offshoot conversation)

Written 2026-11-09 by Claude (Sonnet 5.5) from the mainline conversation. The new conversation has no memory of it. Read all of this before doing anything.

## 0. HARD RULES for working with this user (read first)
- The user is extremely literal. Answer exactly what is asked, literal answer first.
- A QUESTION IS NEVER A WORK ORDER. "Can we...", "what if...", "how about..." get an answer and nothing else.
- "Let's X" is a proposal to discuss, NOT permission to start. Start work only on an unmistakable go-ahead ("do it", "run it", "go ahead", "start batch N"). If a message mixes a question and a proposal, answer the question and wait.
- If an instruction is truly ambiguous, say exactly what you are unsure of and wait. A real ambiguity (like a typo'd rule) is worth one short question. Do not guess and run.
- Never launch runs, spend money, delete, or write files without an explicit instruction. Even small unrequested runs have caused serious anger.
- Never ask the user to paste secrets into chat. Do not claim you "asked" because a question was technically asked.
- The user's saved preferences: rely on web search over memory; if unsure say "I don't know, would you like me to find out?" (never just "I don't know"); take wording literally.
- "Failure is data": a model that errors or stalls is recorded as a result, not retried silently. But harness mistakes (wrong settings) must be fixed and rerun, not filed as model failures.
- Report outcomes faithfully. Say what was not verified.
- The mainline conversation handles the course assignments (Assignment #4 critic/consistency workflow, GDD edits). Do not touch that here.

## 1. Project in one paragraph
Delve Deeper is a PC/Unreal dark-pulp-fantasy first-person dungeon crawler (the user's capstone for the ELVTR course "Multi-Agent AI for Game Development"). A ten-agent Claude Code crew builds game content (the "bandit boss toll encounter"). Assignment #3 was submitted from a Sonnet 5.5 run ($11.90, 37 runs). This offshoot tests whether very cheap, mostly non-Claude models can run the same crew workflow, comparing cost, speed and quality.

## 2. Environment (EPHEMERAL: check what still exists first)
- Claude Code cloud container, 4 CPUs, 16 GB RAM. Files vanish when the container is reclaimed. Drive is the only durable store. Run at most about 6 Claude Code runs at once (each run keeps about 2 processes of about 300 MB).
- Project root: /home/user/starter_download/Delve_Deeper_Claude_Code_Starter/ (orchestration/, agent_design/development_candidates/ = ten role files, wf_test/ = the assignment run, MODEL_SETUP_COMPARISON.md).
- Test runs: /home/user/mixed_tests/ (one folder per run, <name>.stdout, progress files, scripts run_one.sh, run_wf.sh, launch_batch3.sh).
- Drive submission folder (assignment, do not modify): https://drive.google.com/drive/folders/1NE0avK0Jqj0uQiyGQUlkL_2_m_zY7798
- The earlier handoffs are in Drive folder 1WfOYXuzGFTCMBRmWa68fPMO4DVKHJL62 (HANDOFF_2026-11-07_multi-model-offshoot.md and its addendum).
- Nothing from the supercheap tests has been uploaded to Drive.

## 3. Models and gateway
- Claude models: direct Anthropic (ANTHROPIC_BASE_URL=https://api.anthropic.com, auth is host-managed; do NOT set ANTHROPIC_API_KEY for them).
- Non-Claude models go through Vercel AI Gateway. The user's key is stored as a Network secret in the environment settings (host ai-gateway.vercel.sh, Authorization Bearer); a proxy attaches it, so no key is ever in the shell. It applies to NEW sessions of this environment. Test: curl -s https://ai-gateway.vercel.sh/claude-code/v1/messages -H "content-type: application/json" -H "anthropic-version: 2023-06-01" -d '{"model":"zai/glm-5.3-flash","max_tokens":20,"messages":[{"role":"user","content":"hi"}]}'
- Gateway env for a run: ANTHROPIC_BASE_URL=https://ai-gateway.vercel.sh/claude-code ANTHROPIC_AUTH_TOKEN=placeholder ANTHROPIC_API_KEY= ANTHROPIC_MODEL=<gateway model id>
- Per-request provider choice (providerOptions.gateway order/only/sort) cannot be sent by Claude Code. Fix used: the user created a Vercel virtual model vmc/cheapglm5-3flash (GLM 5.3 Flash, provider order Relace first, requires tool use and reasoning). Relace is about $0.0335 in / $0.083 out per million tokens, against $0.15/$0.50 on Baseten, which the gateway picks by default (it routes by uptime and latency, not price).
- Real cost per request: the response and the lookup GET https://ai-gateway.vercel.sh/v1/generation?id=<gen_id> give provider and cost. Claude Code's own cost for non-Claude models is unreliable (see section 5).
- Free/stealth models: stealth/glyph-cluster returns 403 (needs a Pro plan with purchased credits).

## 4. Tooling we built (all in the project folder; copies are inside each test root)
- orchestration/invoke_agent.sh <agent> <brief> <label> --staged runs one agent as a headless `claude -p` process, with a tool allowlist (orchestration/allowlists.json), a budget cap (DD_MAX_BUDGET_USD), a log under agent_design/tests/logs/ and a row in agent_design/tests/run_ledger.csv. Extra env knobs added in this offshoot:
  - DD_MODEL_MAP="agent=model,..." sets a per-agent --model (inherited by nested runs)
  - DD_DIRECT_AGENTS="agent,..." sends those agents to direct Anthropic even when the session points at the gateway
  - DD_EFFORT_MAP="agent=level,..." sets a per-agent effort
  - at the end of each run it calls orchestration/gateway_usage.py, which writes <log>.gateway.json (real provider and cost per request, found via the gen_ ids in the session transcript). It does nothing for runs that made no gateway requests.
  The copy of invoke_agent.sh in the Drive submission is the OLDER version without these knobs.
- /home/user/mixed_tests/run_one.sh <model-id> <medium|none>: the four-agent demo with every agent on one model, via the gateway. Env: CLAUDE_CODE_MAX_OUTPUT_TOKENS (optional), PROGRESS_FILE. Medium means CLAUDE_CODE_EFFORT_LEVEL=medium; none means MAX_THINKING_TOKENS=0.
- /home/user/mixed_tests/run_wf.sh <name> <model-id> <gateway yes|no> <medium|none>: the TEN-agent workflow, sessions 1 to 3 (P0, design D1 to D3, build, content, QA, catalogue, Analyst, final packet). It writes generic H0 and D3 approval entries itself. Session 4 (the resolution round) is NOT run: that brief is specific to the original Sonnet run's defects.
- The four-agent brief is orchestration/briefs/demo-00-producer.md (Producer dispatches the Systems Designer, Narrative Designer, then QA, one revision round max). Ten-agent briefs: orchestration/briefs/wf-00-master.md, wf-01-p0.md, wf-02-design.md, wf-03-build.md, 90-analyst.md.
- Broken-input test: 23 deliberately broken copies of a run's data (stage order, bands, tolls, labelling, options, strings, profile) run against that run's own validator; "caught" means exit non-zero. It lived in the previous session's scratchpad and is gone. It was not verified that each failure was the intended one, and two mutations are the previous assistant's own readings of the brief. Rebuild it if needed.
- A cross-check: the Sonnet-only run's 31-check validator (project demo_run1_sonnet_baseline/bandit_encounter/validator/validate_encounter.py, takes a data dir arg). Several of its failures are naming conventions, not real defects.

## 5. Claude Code facts learned (version 2.1.319)
- An unknown model ID (anything non-Claude) is priced at Sonnet 5.5 rates ($2 in / $10 out per million) unless a modelPricing row exists. That inflates cost and makes --max-budget-usd trip early.
- Fix: modelPricing is a MANAGED-ONLY setting (ignored in user/project/local settings). We wrote /etc/claude-code/managed-settings.json (we run as root). It must be recreated in a fresh container. Format: {"modelPricing":{"overrides":{"<model-id>":{"input":..,"output":..,"cacheRead":..,"cacheWrite":..}}}} in USD per million tokens. It is machine-wide. Rows exist for these (cheapest-provider rates; cacheRead falls back to input when none listed, cacheWrite = input when none listed):
  vmc/cheapglm5-3flash in 0.0335 out 0.083 cacheRead 0.03; mistral/mistral-nemo 0.029/0.03; meta/llama-3.1-8b 0.02/0.05; inclusionai/ling-3.0-flash 0.021/0.063 (cacheRead 0.0042); nvidia/nemotron-3.5-lightning 0.04/0.12 (0.008); alibaba/qwen3.7-flash 0.03/0.13 (0.006, cacheWrite 0.038); openai/gpt-oss-20b 0.03/0.14; amazon/nova-micro 0.035/0.14 (0.0087); deepseek/deepseek-v4-flash-0731 0.07/0.14 (0.014); inference-net/schematron-v2-turbo 0.03/0.15; inception/mercury-2.5 0.04/0.15 (0.004); mistral/ministral-3b 0.1/0.1 (0.01); free models (reflection/beam, reflection/beam-free, humansand/ampersand-v0.1, stealth/glyph-cluster, nvidia/nemotron-3.5-lightning-free) all 0; scaledown/scaledown-extract-1 and -summarize-1 input 0.05 output 0.
  Caveat: the gateway's default routing may use a pricier provider than the cheapest one (DeepSeek went to Baseten: real $1.17 vs Claude Code est $0.60 in the ten-agent run). Trust the gateway sidecar for real cost.
- Effort: CLAUDE_CODE_EFFORT_LEVEL is sent as output_config.effort with adaptive thinking, for ANY model (verified by capturing requests). "none"/"off" are ignored. MAX_THINKING_TOKENS=0 removes the thinking parameter but effort "high" is still sent. Gateway accepts levels a model doesn't list (e.g. medium on GLM 5.3 Flash, which lists low/high/max) without error; whether it changes behavior is unproven (a quick test showed no clear effect).
- Default max output for unknown models is 32000 tokens: models with a lower limit fail with 400 (nova-micro 8192, scaledown-summarize 1000). Set CLAUDE_CODE_MAX_OUTPUT_TOKENS per model to its listed limit.
- Claude Code always streams (scaledown models reject it: no fix known).
- Prompt hooks DO work on UserPromptSubmit (tested: 10 of 10 correct; the user's guardrail idea). The hook can set `model` but no effort. Not installed anywhere permanent.
- Permission denials are mostly commands outside role allowlists: env-var prefix or absolute path on invoke_agent.sh (the allowlist matches only a command starting with orchestration/invoke_agent.sh), mkdir, python3 -c with ; or > or echo, cat/printenv/echo. Weak models also give up instead of retrying the plain form.
- Hung or timed-out runs: default outer timeout 3600 s. Successful ten-agent session 3 durations: Sonnet 22 min, Ling 27, DeepSeek 31, Haiku 40.
- Stuck vs slow: slow = new ledger rows and files keep appearing and commands differ; stuck = same command denied repeatedly, turns climbing with no new files (ministral-3b: 168 turns, 78 denials).

## 6. Selection rule for the "supercheap" set
Vercel text models with output <= $0.15 per million AND input + output <= $0.20 per million (cheapest-provider price; the user first typed >= by mistake, corrected to <=), not yet given an all-agents test. That gave 18 models, plus the free models and two scaledown models the user said to include. The user said sets are theirs to define; do not change the rule unprompted.

## 7. Results so far (single runs only; content quality noted where read)
Four-agent demo, same brief, cost = real, "caught" = broken inputs caught of 23:
- Sonnet all $0.80, 179 s, 22. Opus all $2.61, 399 s. Sonnet + Opus QA $1.26, 229 s, 22. Haiku all (medium) $0.07, 242 s, 22. Haiku + Opus QA $0.85, 305 s, 23. GLM 5.3 + Opus QA $1.47, 565 s, 20. GLM 5.3 Flash (Baseten) + Opus QA $1.59, 391 s, 21. GLM Flash via Relace (vmc) + Opus QA $1.07, 473 s, 22. All GLM Flash via vmc, max reasoning: $0.036, 446 s, 20 (its own validator only 4 checks).
- Opus QA is 59 to 97% of the cost whenever it is used.
- These eight setups (without the last one) are in MODEL_SETUP_COMPARISON.md; the batch and ten-agent results below are NOT yet in it.

The 18 supercheap models, four-agent test:
- Complete result: ling-3.0-flash ($0.017, 5:42, 20/23), nemotron-3.5-lightning ($0.33, 7:17, validator not runnable as a script), deepseek-v4-flash-0731 ($0.085, 5:13, 21/23), mercury-2.5 ($0.015, 2:17, weak validator, stage table not in the brief's format), reflection/beam (free, 3:16, 14/23, malformed options file), reflection/beam-free (free, 3:10, 10/23, wrong option columns).
- Ran but no usable result: gpt-oss-20b (only Systems Designer ran, wrong stage-table format), qwen3.7-flash (never dispatched, blocked by denials), ministral-3b (15 min, stopped partway), nemotron-lightning-free (all four ran but outputs not saved properly), mistral-nemo (claimed completed after 1 turn, no files), nova-micro (after output-cap fix the Producer said it could not find the brief).
- Errored immediately: llama-3.1-8b (400), ampersand-v0.1 (400 "Encrypted reasoning is invalid or incompatible"; untested idea: retry with thinking off), schematron-v2-turbo (no tool support), scaledown extract and summarize (400 streaming), stealth/glyph-cluster (403 plan).
- The viable four: Ling (thinking off), GLM 5.3 Flash cheap route, Haiku 5.5, DeepSeek 0731.

Ten-agent workflow (sessions 1 to 3, all on one model; sonnet column = the assignment run's first three sessions):
- Ling: $0.15 real, 48 min, all 10 roles ran, 18 of 19 key deliverables, own scripts pass, QA 20 cases 17 pass 1 defect, 55 denials; the Analyst ran but wrote malformed tool-call text, no analyst_01.md.
- GLM Flash cheap (medium): $0.41, 74 min, session 3 hit the 60-min timeout (exit 124), 9 roles (Analyst never ran), no catalogue or final packet, QA 39 cases 18 pass 21 not run 4 defects, 20 denials. See section 8.
- Haiku 5.5 (medium, direct Anthropic): $1.92 (Claude Code's figure), 48 min, all 10 roles, 19/19 deliverables, assembler and reachability scripts fail with real findings (speakers 'ui'/'log' not in profile; descent unreachable at hostile), QA 66 cases 30 pass 17 fail 14 not run 11 defects, 10 denials.
- DeepSeek 0731 (medium, gateway): $1.17 real (505 requests to Baseten), 43 min, all 10 roles, 19/19, scripts pass, QA 47 cases 19 pass 5 fail 2 defects, 30 denials.
- Sonnet reference: $7.64, about 30 min, QA 49 cases (32 pass 0 fail 17 not run over the full run), 10 defects found.
- Quality read (core content only; rules specs, UI specs, options tables and code were not read): Haiku best on GDD fidelity and labelling discipline; GLM Flash best voice but its profile spells out the dwarves-were-not-the-makers twist inside forbidden_revelations (leak risk); DeepSeek invented a debt/ledger system for the cannot-pay case and labelled invented lines "GDD"; Ling thin (9 strings), harsh hostile line, layout adds a secret door and puzzle on the descent route. None is ready to use as written.
- Gate entries (H0, D3) in these runs are generic automated fixtures ("accept recommendations as EXPERIMENTAL, invent no rules"); the original run's D3 was hand-written, so these are not exactly comparable. All entries are TEST-SIMULATED.

## 8. Open items (do NOT start any without an explicit go-ahead)
1. GLM Flash ten-agent run was about 80 to 90% done at the timeout. The last dispatch (wf-34-qa-verify) was cut off; remaining: finish that re-check, catalogue, Analyst, final packet (estimate 7 to 16 more minutes). The user wants to RESUME the same Producer session, not start a new one. The Producer session 3 transcript is 5b0ceaa4-6a51-40bc-86c7-6eac154988c2 in /root/.claude/projects/-home-user-mixed-tests-wf-glmflash-cheap/. `claude --resume <session-id>` exists; untested for a killed headless session; the runner has no resume option; --agents (staged agent JSON) and env must be passed again; send it a message that its last dispatch was cut off by the timeout. Its state.md and queue.md are stale (last written in session 2); it remembers its own work if resumed, but a fresh session would have to use the ledger and files.
2. Two runs the user ordered were never reviewed: haiku_max_all (all Haiku, max reasoning) and vmc_med_qa_haiku_max (GLM Flash cheap at medium, QA = Haiku max reasoning, direct Anthropic). In vmc_med_qa_haiku_max the Producer took 243 turns, the gateway cost for the GLM requests was $0.32, QA ran 46 turns; neither run's validator or mutation results were analyzed.
3. Add the batch and ten-agent results to MODEL_SETUP_COMPARISON.md (user said earlier: "a table in the files here"). Only on instruction.
4. Possible fixes the user has not ordered: retry ampersand-v0.1 with thinking off; give each run a longer timeout (about 70 to 75 min would have fit GLM); a stuck-run detector (flag when no ledger row or file change for about 15 min).
5. Session 4 of the ten-agent workflow was not run for the four cheap models.
6. Any new test needs: per-model max output cap if the model's limit is below 32000; a pricing row if it is a new model ID; reasoning setting = medium where the model lists medium, otherwise MAX_THINKING_TOKENS=0.

## 9. How to start
First, ask nothing and run nothing. Check what still exists (ls /home/user/mixed_tests, cat /etc/claude-code/managed-settings.json, the gateway curl in section 3). Then tell the user what survived and wait for instructions.

```

=== 2026-11-09T00:52:27.607143Z assistant ===
[thinking block]

=== 2026-11-09T00:52:27.895245Z assistant ===
I'll do the read-only survival check from section 9.

=== 2026-11-09T00:52:28.742481Z assistant ===
TOOL: Bash {"command": "ls -la /home/user/mixed_tests 2>&1 | head -50; echo ---; ls /home/user/starter_download/Delve_Deeper_Claude_Code_Starter/ 2>&1; echo ---; cat /etc/claude-code/managed-settings.json 2>&1 | head -20", "description": "Check which test folders and settings survived"}

=== 2026-11-09T00:52:29.827257Z assistant ===
TOOL: Bash {"command": "curl -s -m 30 https://ai-gateway.vercel.sh/claude-code/v1/messages -H \"content-type: application/json\" -H \"anthropic-version: 2023-06-01\" -d '{\"model\":\"zai/glm-5.3-flash\",\"max_tokens\":20,\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}]}'; echo; ls /root/.claude/projects/ 2>&1 | head", "description": "Test gateway access and list saved sessions"}

=== 2026-11-09T00:52:32.558300Z user ===
TOOL_RESULT: ls: cannot access '/home/user/mixed_tests': No such file or directory
---
ls: cannot access '/home/user/starter_download/Delve_Deeper_Claude_Code_Starter/': No such file or directory
---
cat: /etc/claude-code/managed-settings.json: No such file or directory

=== 2026-11-09T00:52:33.684654Z user ===
TOOL_RESULT: {"id":"gen_01M6YWNS6E5PS8GDCYCSJRTH7X","type":"message","role":"assistant","content":[{"type":"thinking","thinking":"Let me consider how to respond to this greeting effectively.\n\nThe user has initiated contact with a simple \""}],"model":"zai/glm-5.3-flash","stop_reason":"max_tokens","stop_sequence":null,"usage":{"input_tokens":14,"output_tokens":20},"provider_metadata":{"baseten":{"acceptedPredictionTokens":13,"rejectedPredictionTokens":11},"gateway":{"routing":{"originalModelId":"zai/glm-5.3-flash","resolvedProvider":"baseten","fallbacksAvailable":["boundless","deepinfra","digitalocean","fireworks","friendli","gmicloud","inference-net","modal","morph","novita","parasail","pareto","particle","relace","runinfra","runware","sail-research","streamlake","telnyx","tencent","togetherai","wafer","zai"],"canonicalSlug":"zai/glm-5.3-flash","finalProvider":"baseten","modelAttemptCount":1,"modelAttempts":[{"canonicalSlug":"zai/glm-5.3-flash","success":true,"providerAttemptCount":1,"providerAttempts":[{"provider":"baseten","credentialType":"system","success":true,"startTime":1794185553337,"endTime":1794185553557,"providerRequestId":"54ca701a1bdcae5ce7abc882b1b6c0b07e712","statusCode":200,"providerResponseId":"chatcmpl-4b334bb3c478454d857b70ff80df40b0"}]}],"totalProviderAttemptCount":1,"clientSessionId":"41d79d9d0d8710c168bf23b1229f5d51","clientSessionIdSource":"fingerprint"},"cost":"0.0000121","marketCost":"0.0000121","surchargeCost":"0","gatewayCost":"0.0000121","inferenceCost":"0.0000121","inputInferenceCost":"0.0000021","outputInferenceCost":"0.00001","generationId":"gen_01M6YWNS6E5PS8GDCYCSJRTH7X"}}}
-home-user

=== 2026-11-09T00:52:39.179949Z assistant ===
Here's what survived, and what didn't.

**Gone (the container was reclaimed):**
- `/home/user/mixed_tests/` is missing. That includes every run folder, `.stdout` file and progress file, and the scripts `run_one.sh`, `run_wf.sh` and `launch_batch3.sh`.
- The project folder `/home/user/starter_download/Delve_Deeper_Claude_Code_Starter/` is missing. That includes `orchestration/` with `invoke_agent.sh` and `gateway_usage.py`, the ten role files, `wf_test/` and `MODEL_SETUP_COMPARISON.md`.
- `/etc/claude-code/managed-settings.json` is missing, so none of the `modelPricing` rows exist. Claude Code would price non-Claude models at Sonnet 5.5 rates until it's recreated.
- The only saved Claude Code session folder is `/root/.claude/projects/-home-user`, which belongs to this conversation. The GLM Flash Producer session `5b0ceaa4-…` is not there, so open item 1 (resuming it) can't be done as described.
- Nothing from the supercheap tests was uploaded to Drive, so the run outputs and results are lost. The only record of the results is the handoff text itself.

**Works:**
- The Vercel gateway key. My test request to `zai/glm-5.3-flash` returned 200 with a gateway cost of $0.0000121.
- It routed to Baseten, not Relace, as the handoff said it would by default. The `vmc/cheapglm5-3flash` virtual model is the fix for that. I didn't test it.

**Not checked:**
- Whether the Drive folders from section 2 still hold the older handoffs and the submission. I can look if you want.
- Whether `claude` is installed in this container.

I haven't created or run anything. Would you like me to check the Drive folders and `claude`? And how do you want to proceed on rebuilding the folder and scripts, since the submission folder in Drive may be the only place the starter project survives?
