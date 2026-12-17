# Issue #69 handoff: PDFs never indexed in Docker; failures read as indexed

Branch `fix/69-pdf-parsing`, worktree `voitta-rag.worktrees/fix-69-pdf-parsing`.
Gregory chose MinerU in the image (2026-12-10).

## Task

Make the Docker image parse PDFs (text layer and scanned) and make a file
that failed to index visible as failed, per file and per folder.

## Guardrails

- Do not restart or rebuild the live stack (`make docker-build` / `docker-up`)
  without Gregory's approval. Verify with a separately tagged image or a
  separate compose project (Qdrant ports 6333/6334 collide;
  `docker-compose.override.yml` is picked up automatically).
- Keep the `sample-city-notices` test folder in the live install.
- MinerU pinned to 3.0.9: last AGPL-3.0 release. 3.1.0+ use the MinerU Open
  Source License; do not bump without a licence decision.
- No tests (user rule).

## Done so far

- `IndexedFile.parse_error` (auto-added by `_migrate_missing_columns`).
  Failed = `chunk_count 0` + `parse_error`. Partial PDF failure = positive
  count + `parse_error`. Failed rows are retried on the next sync.
- `indexing.py`: parse errors and exceptions record a failure (PDF and
  standard); an empty PDF result is a failure, an empty non-PDF file is not.
  Folder status stays `indexed`; the failed count is computed at read time
  (details API, server-rendered folder status) so watcher/sync paths can't
  leave it stale. The worker re-indexes only `pending` folders, so a failing
  PDF is retried on user-triggered re-index, not on a timer.
- UI: file list shows "Failed" with reason tooltip; folder shows "· N failed";
  details panel shows the reason. MCP `list_indexed_folders` has `failed_files`.
- Dockerfile builds `/app/.mineru-venv` (CPU torch) and copies
  `scripts/mineru_parse.py`; build fails if `do_parse` cannot be imported.
- `make mineru-install` for local (`MINERU_PYTHON`, default python3.12;
  MinerU 3.0.9 needs <3.14); README "PDF parsing" section.
- Checked: 3.0.9 `do_parse` signature matches the wrapper's kwargs; changed
  modules import; templates parse; app.js passes `node --check`.

## Done when

See issue #69 "Done when".

## Verification (run 2026-12-13, isolated image voitta-rag:fix69)

Result: letter-08 (text) 2 chunks, letter-09 (image-only, OCR) 2 chunks, both
top hit for their unique phrase; truncated PDF chunk_count 0 with
"PDFium: Data format error", shown as Failed in file list/details, "1 failed"
on folder, listed in MCP failed_files. Migration adds the column to a copy of
the live DB. Image 8.97 GB (live 5.91 GB); MinerU models 1.1 GB; first parse
278 s incl. download, then 18.5 s/page. Also pinned fastmcp<4: a fresh
build pulled 4.2.9, which removed fastmcp.tools.tool and crashed startup.
Test stack (fix69-rag, fix69-qdrant, network fix69net) removed after the run.

Original plan:

1. Build a separately tagged image; confirm the MinerU import check passes.
2. Run it against a scratch data dir; upload a text PDF and an image-only
   PDF; check `indexed_files.chunk_count` and `parse_error`; search a phrase
   unique to each.
3. Existing `-1` rows in the live DB heal only after a re-index of their
   folder (restart does not reindex).

## Not addressed (peer notes, unconfirmed)

- Search scores look relative within one query.
- Header-less MCP callers see every folder (already in memory as known).
