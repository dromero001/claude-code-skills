# Third-party software

This kit configures, but does not include, the following project. It is installed from its own source when the
plugin starts it.

## CodeGraph

- **Author:** Colby McHenry
- **Source:** https://github.com/colbymchenry/codegraph — npm package `@colbymchenry/codegraph`
- **Version used:** 1.6.7 (pinned in [`.mcp.json`](.mcp.json))
- **Licence:** MIT — see the licence in its repository
- **What it does here:** an MCP server that indexes a project's code as a graph, so Claude Code can look up
  definitions, callers and the impact of a change without reading files one by one.

Everything else in this repository (skills, subagents, documentation) is © 2026 David Romero under the
[MIT licence](LICENSE).
