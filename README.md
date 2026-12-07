# 3dsmax-corona-mcp

An open-source **Model Context Protocol (MCP)** server that connects **Claude Desktop** and **Claude Code** directly to **Autodesk 3ds Max** — enabling AI-assisted architectural scene building, Corona & V-Ray PBR material creation, studio/daylight lighting rigs, camera framing, and live MAXScript automation.

## Architecture

```text
┌────────────────────────┐      stdio (MCP)      ┌──────────────────────────┐
│  Claude Desktop / CLI  │ ◄───────────────────► │  server.py (FastMCP)     │
└────────────────────────┘                       └────────────┬─────────────┘
                                                              │ TCP :9876
                                                              │ (Base64 UTF-8)
                                                              ▼
                                                 ┌──────────────────────────┐
                                                 │  3ds Max Viewport / VFB  │
                                                 │  (mcp_listener.ms)       │
                                                 └──────────────────────────┘
