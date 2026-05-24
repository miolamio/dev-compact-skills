---
name: dev-review
description: Use when the user wants to record a code review locally — for a branch, PR, commit range, or file set. Produces a structured review package under `.dev/reviews/` with findings, evidence, checklist, and optional patch notes.
argument-hint: [branch, PR, commit range, or files]
---

Create a code review package for:

$ARGUMENTS

Use this location, with a UTC date:

`.dev/reviews/<YYYYMMDD-target-slug>/`

Create or update:

- `review.md`
- `findings.md`
- `checklist.md`
- `evidence/`
- `patches/`

`review.md` structure:

# Code Review

## Scope

## Summary

## Files reviewed

## Main concerns

## Detailed findings

## Evidence

## Recommendation

`findings.md` structure:

# Findings

## Critical

## High

## Medium

## Low

## Notes

## Suggested follow-up

For each finding include:

- severity
- file
- location
- issue
- impact
- recommendation
- evidence

Keep review notes local unless the user asks to convert them into a PR comment, GitHub review, issue, or tracked document.
