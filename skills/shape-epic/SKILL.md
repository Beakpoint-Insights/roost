---
name: shape-epic
description: Shape a product idea into a fully-defined, buildable epic. Starts every job with a size call (the job the user sees, the smallest change that does it, existing tools that already do it, a time budget in hours, and the path), posted as a `size:` comment on the epic. A small job (one story, a day or less) takes the fast path, which makes one story with acceptance criteria and one test, and its kickoff comments, with no build guide or tech lead prompt; scope beyond the job becomes proposed follow-up tickets. Bigger jobs get the composable phases from problem statement through epic definition, design (a UI prototype, an architecture PR, or both, each listing the existing tools considered before any tooling is designed), slice planning, test creation, build guide, and a tech lead handoff prompt attached to the epic. Can enter at any phase depending on what already exists. Use when user wants to go from idea to implementation-ready epic.
disable-model-invocation: false
argument-hint: "[PROJ-XXXX | phase-name]"
---

# Shape Epic

Size the job first, then turn a product idea into a fully-defined, buildable epic with its design (a UI prototype, an architecture or design-doc PR, or both), ordered slices, test scenarios, a visual build guide, and a tech lead prompt that hands the epic to developer agents.

## Trigger

- `/shape-epic` — auto-detect what exists, resume from there
- `/shape-epic PROJ-XXXX` — shape an existing epic
- `/shape-epic problem` — start from problem analysis
- `/shape-epic design` (or `prototype`) — design an existing epic: a UI prototype, an architecture PR, or both
- `/shape-epic slices` — plan slices for an epic that has its design
- `/shape-epic tests` — create test scenarios for existing slices
- `/shape-epic guide` — generate the build guide from existing slices and tests
- `/shape-epic handoff` — write the tech lead prompt and attach it to the epic

## Team config

**First, load the team config with `roost-config`.** The tracker and its project are in `tracker` (its adapter says how keys look), the design system is `design`, the repos the tech lead reads are `repos`, and the roadmap question uses `roadmap`.

## Rules for every phase

- **End every stop with the exact next step, as a question.** When you finish a phase or wait for feedback, the last line names what happens next by phase and skill, so the user knows what "yes" starts: "Next is Phase 4 (slices): I'll split PROJ-2961 into stories from the prototype. Start it, or change the prototype first?" Never end on "let me know" or "what next?".
- **Every question comes with your recommendation and why.** List the options with the recommended one first, so the user can answer with a letter. A question without a recommendation costs them a round trip.
- **Scope changes only when the user decides.** Anything you find while shaping that isn't part of the epic (a bug in existing code, a refactor, a gap in another feature) goes to the user as a proposed ticket: what it is, the evidence (`file:line`), and a recommendation (its own Bug, under this epic, or leave it). Don't fold a fix into the design, the slices or the description until they decide, and file the ticket once they do.
- **Work no repo session can do** (a PR to another company's repo, a video, a partner conversation, a launch post) is a person-owned task: see phase 4.

## The size call: always first

Before phase 1, or whichever phase you enter, size the job. The size call is your first output, at the top of your reply: before any phase's questions, and before notes on what's missing or what you couldn't read (a repo the config doesn't list, code that isn't here, a tracker you can't reach). Those go below it, and the size call says what it couldn't check. It decides how much of this skill the job gets. If the epic already has a `size:` comment, use it: say so in one line and go on, unless the user asks to size it again.

Five lines, one each:

- **Job:** what the user will see when it's done, in their words.
- **Smallest change:** the least work that does that job, in which repos.
- **Existing tools:** what already does it, or most of it (a framework API, a library, a feature the app has), and whether the change uses it. For tooling the job needs (a CI check, a linter, a scanner, a generator, a script), the established tool the change configures, not one it writes, as in phase 3's "Existing tools considered". Tooling the job doesn't need is a follow-up ticket, not part of the job. "None found" when you looked and found none, saying where you looked.
- **Budget:** hours for the whole job, as a number.
- **Path:** fast or full. **Fast** when the job is one story with a budget of 8 hours or less; **full** otherwise.

Read only what you need to size it (the epic, the repo that owns the code); don't start a phase's work to do it. Then:

- **Post it once the user agrees to it,** on either path: when they answer the message that carries it, as it is or changed. It's a comment on the epic whose first line is `size:`, with the five lines below it; if the epic doesn't exist yet, post it when the epic is created. Post it once: if the epic already has a `size:` comment, edit that one in place. The comment is the record: don't write `<team.state_dir>/<EPIC>.md`, which is `build-epic`'s resume record (`build-epic` reads the comment and records the budget and path there itself).
- **Fast path:** go to "The fast path" below. Its first message carries the size call and the drafted story, for one approval.
- **Full path:** below the size call, in the same message, start the phase you're entering (read its steps file first, as always); the user can change the size call when they answer, and you post it then. Phase 4 adds each story's own hours to the `size:` comment.
- **A job too vague to size** (a bare idea, before phase 1): give your best size call, marked "first estimate", and size it again at the end of phase 1, when the problem is clear. Update the `size:` comment in place if it's posted.
- **Scope beyond the job** stays out. Anything the size call didn't name (a CI check, a refactor, edge-case hardening, tooling) is proposed as a follow-up ticket, with a recommendation, not added as a story or a task in one. The rule above, "Scope changes only when the user decides", covers it.

`build-epic` won't start a new build without a `size:` comment, and `run-slice` takes each slice's time budget from it.

## The fast path

For a job of one story with a budget of 8 hours or less. Read `references/fast-path.md` in full and follow it instead of phases 1 to 7: it makes the epic (if there isn't one), one story with acceptance criteria and one test, and the story's kickoff comments, and nothing else. No design doc unless there's a decision a later reader will ask about; no build guide; no tech lead prompt; no other phase's output. If the job turns out bigger than one story or its budget, stop, say why, and size it again on the full path.

## Phases

On the full path, the skill has seven composable phases. Each phase produces artifacts that feed the next. You can enter at any phase if the prerequisites exist. The size call comes before whichever phase you enter.

```
problem → epic → design → slices → tests → guide → handoff
```

| Phase | Produces | Prerequisites | Steps |
|-------|----------|---------------|-------|
| 1. Problem | Structured problem statement | An idea, complaint, or observation | `references/phase-1-problem.md` |
| 2. Epic | Epic in the tracker, with a rich description | Problem statement (or user provides context) | `references/phase-2-epic.md` |
| 3. Design | The target state: an interactive HTML prototype for UI work, an architecture or design-doc PR for how the system is built or run, or both | Epic description with goals and scope | `references/phase-3-design.md` |
| 4. Slices | Ordered stories under the epic | Epic + design | `references/phase-4-slices.md` |
| 5. Tests | The tests for every slice, in the form the team's tests take | Slices (+ design for testable behaviors) | `references/phase-5-tests.md` |
| 6. Guide | Visual build-guide artifact | Slices + tests | `references/phase-6-guide.md` |
| 7. Handoff | Tech lead prompt, attached to the epic with the guide and the prototype (if any) | Slices + tests + guide + design | `references/phase-7-handoff.md` |

**Before starting a phase, read its steps file in full and follow it.** Each file holds that phase's process, guidance and expected output.

## Auto-Detection

When invoked without a specific phase, inspect what exists and recommend where to start. The size call comes first in every case: use the epic's `size:` comment if it has one, or make it ("The size call").

1. **No epic key provided:** If the user described the job, make the size call from that; on the fast path, follow it. Otherwise ask if they have an existing epic or want to start from a problem statement.
2. **Epic key provided:** Fetch the epic and its children from the tracker.
   - No `size:` comment? Make the size call first.
   - Its `size:` comment says fast? Follow the fast path, picking up whatever of it isn't done.
   - Has stories under it? Skip to phase 5 or 6.
   - Has tests ("A story's tests", for each story)? Skip to phase 6.
   - Has a build guide but no `<EPIC> Tech Lead Prompt.md` attachment? Skip to phase 7.
   - Has only a description? Start at phase 3 (design) or phase 4 (slices).
3. Present what you found and propose the next phase. Let the user override.

```
I found PROJ-1768 with:
  ✓ Size call: 30 hours, full path
  ✓ Rich epic description (goals, scope, technical context)
  ✓ 5 stories (PROJ-1771 through 1775)
  ✓ 9 tests
  ✗ No build guide artifact

Recommended next step: Phase 6 (Build Guide)
Want to proceed, or would you rather revisit an earlier phase?
```

---

---

## Resuming Partially-Defined Epics

This skill is designed for epics at any stage of definition. Common entry points:

| Situation | Start At |
|-----------|----------|
| "I have an idea but nothing in the tracker" | Phase 1 (Problem) |
| "I have an epic but it's just a title" | Phase 1 (Problem), then update the epic in Phase 2 |
| "Epic is well-defined but has no design" | Phase 3 (Design) |
| "We have stories but no tests" | Phase 5 (Tests) |
| "Everything exists, need the handoff doc" | Phase 6 (Guide) |
| "Guide exists, developers need to start" | Phase 7 (Handoff) |
| "We need to add more slices to an existing epic" | Phase 4 (Slices), preserving existing ones |
| "Tests exist but don't match the current slices" | Phase 5 (Tests), reviewing what exists first |

When entering mid-stream, always inventory what exists before proposing new work. Don't recreate what's already there.

---

## Quality Checklist

Before declaring a phase complete:

- [ ] The epic has its `size:` comment, and nothing the size call didn't name became a story (it's a proposed follow-up ticket)
- [ ] User has reviewed and approved the output
- [ ] All tickets have rich descriptions (not just titles)
- [ ] Stories are ordered and independently shippable
- [ ] Tests cover every acceptance criterion in every slice
- [ ] Cross-cutting tests are identified and mapped to their last dependency
- [ ] The build guide accurately reflects the current state of all slices and tests
- [ ] The epic has the build guide, the prototype (if it has one) and the tech lead prompt attached, and a comment linking any design PR
- [ ] The tech lead prompt has no unfilled placeholders, and every "In this epic" line comes from this epic's own sources

## References

- See `references/epic-description-template.md` for the recommended epic description structure
- See `references/slice-checklist.md` for the slice quality checklist
- See `references/tech-lead-prompt-template.md` for the Phase 7 prompt template and how to fill it
- See `references/phase-<n>-<name>.md` for each phase's steps
- The tests adapter's "Create a test" says how Phase 5 creates tests
- The skill named in `roadmap.skill`, if any, puts an epic on the roadmap
