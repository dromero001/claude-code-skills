# 1. Keep the data in a JSON file

Status: accepted (2026-10-02)

## Context
A few hundred entries per year; one user; no server.

## Decision
Store everything in one JSON file in the user's home folder, rewritten on every change.

## Consequences
Simple to read and back up. Two processes writing at once can lose an entry. Every change rewrites the
whole file.
