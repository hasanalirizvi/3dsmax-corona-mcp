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

Setup Guide
1. Start the Listener inside 3ds Max
1. Open Autodesk 3ds Max.
2. Go to Scripting → Run Script... and select max_plugin/mcp_listener.ms.
3. In the 3ds Max MCP Bridge popup dialog, click Start Server (listens on 127.0.0.1:9876).

2. Install Python Dependencies
git clone [https://github.com/hasanalirizvi/3dsmax-corona-mcp.git](https://github.com/hasanalirizvi/3dsmax-corona-mcp.git)
cd 3dsmax-corona-mcp
pip install -r requirements.txt

3. Connect to Claude Desktop
Add the following to your claude_desktop_config.json:
{
  "mcpServers": {
    "3dsmax-corona": {
      "command": "python",
      "args": ["/absolute/path/to/3dsmax-corona-mcp/server.py"]
    }
  }
}

Example Prompts in Claude
"Inspect my current 3ds Max scene and tell me which renderer is active."
"Build a 500x600x300 interior studio room, assign a matte warm concrete shader to the walls, and set up a 3800K Corona studio key light."
"Place a 28mm Corona camera at eye level facing the center of the room and render a 1280x720 preview."
