# EasyWorship 7 Media Sidekick — Strict Agent Contract

## Source of Truth
Before planning or writing code, always consult:
- @docs/master_blueprint_portable_handoff.md
- @docs/build_roadmap_quality_gates.md

## Mandatory 2026 Stack Overrides
- Create the virtual environment using Python 3.12 (`py -3.12 -m venv .venv`).
- Portable `/bin` contains: `yt-dlp.exe`, `ffmpeg.exe`, `ffprobe.exe`, and `deno.exe` (v2.3.0+ for yt-dlp YouTube JS challenges). Check `yt-dlp.exe`, `ffmpeg.exe`, and `deno.exe` in startup health badges.
- Use `ddgs` (`from ddgs import DDGS`) instead of the deprecated `duckduckgo-search` package.
- Serve compiled, local dark-mode CSS/JS from `/static` — NEVER use Tailwind CDN or any external CDN.

## Non-Negotiable Architecture Rules
1. Sidekick Only: NEVER read, write, or touch EasyWorship's `Songs.db`. Only integrate via EW7 watched folders (`Resources\Videos`, `Resources\Audio`) and clipboard blank-line (`\n\n`) slide text.
2. Atomic Media Pipeline: Always download, encode (H.264 + AAC), trim, and normalize inside `/temp` first, then atomically move finished files into the target EW7 folder. Clean up `/temp` after completion.
3. Dev-PC Auto-Fallback: If configured EW7 folders do not exist on this PC, automatically create and use `./dev_ew7/Videos` and `./dev_ew7/Audio` and display a yellow "Dev Mode" badge in the header.
4. Update-Safe Data: Store `config.json`, `vault.db`, and `exports/` strictly inside `/data`.
5. No Scope Creep: Do NOT modify or build anything from `/reference_v1_1/` until the user explicitly starts Slice 4.

## Continuous Testing & Architect Feedback Protocol
- Build strictly ONE slice at a time. Present your implementation plan and wait for approval before editing files.
- Write and run `pytest` tests continuously while implementing each module and API endpoint — never leave testing until the end.
- Do NOT declare a slice complete until:
  1. Full `pytest` suite passes with zero failures.
  2. App serves cleanly at `http://127.0.0.1:8000` with zero external CDN requests and zero browser console errors.
  3. You update `docs/build_roadmap_quality_gates.md` with completed items and exact test output.
  4. You print a concise "ARCHITECT AUDIT REPORT" (Files Changed, Pytest Output, Live/Offline Check, Known Risks) so the user can paste it to their lead architect for review.
- STOP after the report and wait for explicit user approval before starting the next slice.