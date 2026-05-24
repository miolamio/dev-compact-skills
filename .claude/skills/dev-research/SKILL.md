---
name: dev-research
description: Use when the user wants to investigate a topic, gather external sources, capture notes, or document evidence — produces a structured research package under `.dev/research/<topic>/`.
argument-hint: [topic]
---

Create or update a research package for:

$ARGUMENTS

Use this location, with a UTC date:

`.dev/research/<YYYYMMDD-topic-slug>/`

Create or update:

- `brief.md`
- `notes.md`
- `sources.md`
- `snippets/`
- `artifacts/`
- `repos/`

Research package format:

## brief.md

- Research question
- Context
- Constraints
- Current hypothesis
- Summary
- Recommendation
- Follow-up

## sources.md

For every source, record:

- name
- URL or repo URL
- date accessed
- relevant version / branch / commit if applicable
- why it matters

For external repos specifically, use a `## Repos` section with one entry per repo:

```md
## Repos

- name: <name>
- url: <git URL>
- branch: <branch>
- commit: <pinned commit SHA>
- purpose: <why it matters for this investigation>
```

## notes.md

Use concise notes with links to evidence.

If cloning external repos for analysis, put them in:

`.dev/research/<topic>/repos/`

or, if reused across multiple investigations:

`.dev/external/repos/`

Never treat `.dev/research` as final team documentation. If the result is durable, recommend promoting it to tracked docs.
