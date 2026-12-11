# Claude account emergency backup (2026-12-11)
- sessions/this_session_3D_goblin_model/transcript.jsonl.gz: full transcript of "3D goblin model (cloud)" (key-looking strings redacted). One JSON event per line.
- sessions/this_session_3D_goblin_model/session_dir_subagents_toolresults.tgz: subagent transcripts and tool outputs (NOT redacted).
- sessions/<session_id>_part_NNN.md: plain-text transcripts of the other sessions (added as they finish).
- The 3D pipeline itself is on branch claude/3d-character-pipeline-backup (3d_character_pipeline/).
- sessions/sessions_index.md: list of all 13 sessions. sessions/other_sessions_text/: plain-text exports of the other sessions' user/assistant messages, tool calls (inputs cut to 500 chars) and tool results. The Mordor export cuts tool results to 500 chars; Supercheap and parts of Mordor were hand-typed by an agent (a slip is possible). Thinking blocks are empty in the source data.
