---
name: improve-claude-md
description: Review the current session's chat history, find where Claude made mistakes and where the user's prompts were unclear, propose CLAUDE.md improvements and prompting tips one by one for approval, then apply the approved ones and update the AI mistakes log and prompting lessons.
argument-hint: "[optional focus, e.g. 'ADR writing' or 'explanations']"
disable-model-invocation: true
---

# Improve CLAUDE.md and my prompting from this session

You are an expert in prompt engineering and in working with AI coding assistants. Review this session from two
sides: what Claude did wrong, and how the user's prompts could have been clearer. The user is an intern learning
to engineer with AI, so this is also feedback for them.

Optional focus from the user: $ARGUMENTS
(If empty, review everything.)

## 1. Analysis phase

Review the chat history in your context window, then read `CLAUDE.md`, `docs/ai-mistakes-log.md` and
`docs/notes/prompting-lessons.md` (if it exists).

**Claude's side.** Look for:
- Inconsistencies in Claude's responses
- Misunderstandings of the user's requests
- Places where Claude could have given more detailed or more accurate information
- Corrections the user had to make, and rules the user stated (e.g. "don't do X", "always do Y")
- Rules already in `CLAUDE.md` that Claude did not follow (say so; the fix may be wording, not a new rule)
- Outdated or duplicated content in `CLAUDE.md` (ADR files are the source of truth; `CLAUDE.md` only points to them)

**The user's side.** Look for prompts that caused extra work or a wrong result:
- Missing context: Claude had to guess something the user knew (a file, a constraint, an earlier decision)
- Unclear goal or no "done when": Claude did too much, too little, or the wrong thing
- Several unrelated tasks in one prompt
- Vague words ("fix it", "make it better") where a concrete request was possible
- Accepting Claude's output without checking it, or asking Claude to decide something the user should decide
- Repeating the same explanation across sessions (a sign it belongs in `CLAUDE.md`)

Also note 1-2 prompts that worked well and why, so the user knows what to keep doing.

**Decide the cause.** For each problem, say whether it came from Claude, the prompt, or both. This decides the fix:
Claude's mistakes get a `CLAUDE.md` change; prompt problems get a prompting tip. Don't blame the user for
Claude's mistake, or the reverse.

Base every finding on something that actually happened in this session. Quote the relevant words briefly. Don't
invent problems, and don't list more than the 5 most important prompting points.

## 2. Interaction phase

Present the findings as two numbered lists.

**A. CLAUDE.md suggestions.** For each:
a) The issue: what happened, briefly
b) The specific change or addition to `CLAUDE.md`
c) How this would improve Claude's performance

**B. Prompting tips.** For each:
a) The prompt (short quote) and what it caused
b) What was missing or unclear
c) A better version of that prompt
d) The general habit behind it, in one sentence

Be direct: the goal is learning and to be honest so the user can improve.

Then **stop and wait** for the user's feedback on each number (yes / no / change). Do not edit any file before that.
If the user asks for a change, refine the suggestion and confirm it again.

## 3. Implementation phase

For each approved `CLAUDE.md` change:
a) State which section of `CLAUDE.md` you are modifying
b) Show the new or modified text
c) Explain how it addresses the issue

Rules while implementing:
- Keep `CLAUDE.md` short: it is loaded into every session. Move details to `docs/notes/` instead of growing it.
- Keep every file public-safe: no secrets, internal URLs or client data (the repo is public).
- For every Claude mistake found in the analysis that is not already in `docs/ai-mistakes-log.md`, add a row:
  date, what went wrong, who caught it and how, the fix.
- For each approved prompting tip, add it to `docs/notes/prompting-lessons.md` (create the file if needed):
  date, the habit, a short before/after example. Merge with an existing lesson instead of repeating it, and
  note when the same lesson comes up again, since that shows a habit hasn't changed yet.
- If you change anything beyond the approved items, list it separately and say so.

## 4. Output format

<analysis>
[Claude's issues and prompting issues, each with its cause, marked approved / rejected]
</analysis>

<improvements>
[For each approved CLAUDE.md improvement:
1. Section being modified
2. New or modified instruction text
3. How this addresses the identified issue]
</improvements>

<prompting_lessons>
[The approved prompting tips, as added to docs/notes/prompting-lessons.md]
</prompting_lessons>

<final_instructions>
[The complete, updated CLAUDE.md, incorporating all approved changes]
</final_instructions>

Your goal is to make both sides of the collaboration better: Claude more consistent, and the user's prompts clearer.
Be thorough in the analysis, clear in the explanations, and precise in the changes.