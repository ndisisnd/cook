---
last_reviewed: 2026-12-16
---

# AI Features

Rules for code that calls AI models: prompts, tool calls, agents, retrieval (RAG) and MCP servers. The baseline rule (model output is untrusted input; destructive tool calls need confirmation) is in `SKILL.md`.

## Critical — Prompts, tools and generated code

- **Never concatenate untrusted text (user input, web pages, emails, RAG chunks) into the system prompt.** Pass it as clearly marked data.
- **Enforce authorization in code on every tool call, with the end user's identity.** The model never decides who may do what. The system prompt is not a secret store: assume it leaks.
- **Give each agent tool the narrowest scope and a short-lived credential. Never put secrets in prompts.**
- **Run generated code only in a sandbox:** no network, no host secrets, and resource limits.

## Major — Limits, data and MCP

- **Render model markdown with a link and image allowlist**, because image URLs are an exfiltration channel.
- **Cap tokens, tool calls, recursion depth, wall time, and spend per request**, and keep a kill switch.
- **Tag memory and RAG entries with source and trust level.** Filter retrieval by the caller's permissions, and isolate tenants in vector stores.
- **Pin model, prompt template, MCP server, and plugin versions.** Third-party tool descriptions can carry injection.
- **For high-impact writes, show the exact arguments and use draft then commit**, because human approval alone fails through fatigue.
- **Prefer stdio for local MCP servers.** A local HTTP MCP server binds `127.0.0.1` and validates `Origin` (DNS rebinding). A remote MCP server uses OAuth 2.1 with PKCE, checks the token audience, never passes the client token on to upstream APIs, and rate-limits. Sandbox any server that touches the host.
