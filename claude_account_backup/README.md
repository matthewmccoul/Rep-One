# Claude account emergency backup (2026-12-11)
- sessions/this_session_3D_goblin_model/transcript.jsonl.gz: full transcript of "3D goblin model (cloud)" (key-looking strings redacted). One JSON event per line.
- sessions/this_session_3D_goblin_model/session_dir_subagents_toolresults.tgz: subagent transcripts and tool outputs (NOT redacted).
- sessions/<session_id>_part_NNN.md: plain-text transcripts of the other sessions (added as they finish).
- The 3D pipeline itself is on branch claude/3d-character-pipeline-backup (3d_character_pipeline/).
- sessions/sessions_index.md: list of all 13 sessions. sessions/other_sessions_text/: plain-text exports of the other sessions' user/assistant messages, tool calls (inputs cut to 500 chars) and tool results. The Mordor export cuts tool results to 500 chars; Supercheap and parts of Mordor were hand-typed by an agent (a slip is possible). Thinking blocks are empty in the source data.
- Session "AI content generation with human creative direction" (session_01HG3TsERHgp66w1CX1ZvQFZ) is huge: parts 001-004 cover 2026-12-09 07:35 to 2026-12-10 19:22 only; older events (2026-11-29 onwards) are in *_older_part_NNN.md if present.
- sessions/full_tool_results/: FULL (untruncated) tool results extracted from the raw saved pages, per session; see INDEX.md. The text exports in other_sessions_text/ have truncated tool results; these files have the complete ones.
- sessions/all_events_full/: EVERY event (all kinds) of all other sessions, complete and untruncated, redacted for key-like strings; INDEX.md maps files to sessions. This supersedes the truncated text exports and full_tool_results/. Every session's first event matches its creation time, so each starts at the beginning.
- this_session transcript.jsonl.gz was refreshed on 2026-12-11 (later than the first copy).
