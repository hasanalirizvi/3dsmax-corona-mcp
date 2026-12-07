/*
 * 3dsmax-corona-mcp: Non-Blocking TCP Listener for Autodesk 3ds Max
 * Compatible with 3ds Max 2022 - 2026+ (Corona Renderer, V-Ray & Standard)
 *
 * Usage:
 *   1. In 3ds Max: Scripting -> Run Script -> Select mcp_listener.ms
 *   2. Click "Start MCP Server" in the floating rollout window.
 */

global MCP_Server_State
if MCP_Server_State == undefined do (
    struct MCPServerStruct (
        listener = undefined,
        timer = undefined,
        port = 9876,
        isRunning = false
    )
    MCP_Server_State = MCPServerStruct()
)

fn mcpEscapeJson str = (
    local out = str as string
    out = substituteString out "\\" "\\\\"
    out = substituteString out "\"" "\\\""
    out = substituteString out "\n" "\\n"
    out = substituteString out "\r" "\\r"
    out = substituteString out "\t" "\\t"
    return out
)

fn mcpExecuteCommand scriptCode = (
    local resultStr = ""
    local statusStr = "ok"
    try (
        local execVal = execute scriptCode
        if execVal != undefined then (
            resultStr = execVal as string
        ) else (
            resultStr = "Executed successfully"
        )
    ) catch (
        statusStr = "error"
        resultStr = getCurrentException()
    )
    local jsonReply = "{\"status\":\"" + statusStr + "\",\"result\":\"" + (mcpEscapeJson resultStr) + "\"}\n"
    return jsonReply
)

fn mcpPollClients sender args = (
    if MCP_Server_State.isRunning and MCP_Server_State.listener != undefined do (
        try (
            if (MCP_Server_State.listener.Pending()) do (
                local client = MCP_Server_State.listener.AcceptTcpClient()
                local stream = client.GetStream()
                local reader = dotNetObject "System.IO.StreamReader" stream (dotNetClass "System.Text.Encoding").UTF8
                local writer = dotNetObject "System.IO.StreamWriter" stream (dotNetClass "System.Text.Encoding").UTF8
                writer.AutoFlush = true

                local incomingLine = reader.ReadLine()
                if incomingLine != undefined and incomingLine.Length > 0 do (
                    local decodedBytes = (dotNetClass "System.Convert").FromBase64String incomingLine
                    local maxScriptCode = (dotNetClass "System.Text.Encoding").UTF8.GetString decodedBytes
                    local responseJson = mcpExecuteCommand maxScriptCode
                    writer.Write responseJson
                )

                writer.Close()
                reader.Close()
                client.Close()
            )
        ) catch (
            format "[MCP Listener Error] %\n" (getCurrentException())
        )
    )
)

fn startMCPServer portNum:9876 = (
    if MCP_Server_State.isRunning do (
        format "[MCP] Server is already running on port %\n" MCP_Server_State.port
        return true
    )
    try (
        local ipAddr = (dotNetClass "System.Net.IPAddress").Parse "127.0.0.1"
        MCP_Server_State.listener = dotNetObject "System.Net.Sockets.TcpListener" ipAddr portNum
        MCP_Server_State.listener.Start()

        MCP_Server_State.timer = dotNetObject "System.Windows.Forms.Timer"
        MCP_Server_State.timer.Interval = 50 -- Poll every 50ms without blocking UI
        dotNet.addEventHandler MCP_Server_State.timer "Tick" mcpPollClients
        MCP_Server_State.timer.Start()

        MCP_Server_State.port = portNum
        MCP_Server_State.isRunning = true
        format "[MCP] Server started on 127.0.0.1:%\n" portNum
        return true
    ) catch (
        format "[MCP] Failed to start server: %\n" (getCurrentException())
        return false
    )
)

fn stopMCPServer = (
    try (
        if MCP_Server_State.timer != undefined do (
            MCP_Server_State.timer.Stop()
            MCP_Server_State.timer.Dispose()
            MCP_Server_State.timer = undefined
        )
        if MCP_Server_State.listener != undefined do (
            MCP_Server_State.listener.Stop()
            MCP_Server_State.listener = undefined
        )
        MCP_Server_State.isRunning = false
        format "[MCP] Server stopped.\n"
    ) catch (
        format "[MCP] Error stopping server: %\n" (getCurrentException())
    )
)

try (destroyDialog mcpServerRollout) catch ()

rollout mcpServerRollout "3ds Max MCP Bridge" width:240 height:115 (
    label lblTitle "Claude MCP Socket Server" pos:[15,12] width:210
    label lblStatus "Status: Stopped (Port 9876)" pos:[15,34] width:210
    button btnStart "Start Server" pos:[15,62] width:100 height:32
    button btnStop "Stop Server" pos:[125,62] width:100 height:32 enabled:false

    on btnStart pressed do (
        if (startMCPServer portNum:9876) do (
            lblStatus.text = "Status: Listening on :9876"
            btnStart.enabled = false
            btnStop.enabled = true
        )
    )

    on btnStop pressed do (
        stopMCPServer()
        lblStatus.text = "Status: Stopped"
        btnStart.enabled = true
        btnStop.enabled = false
    )

    on mcpServerRollout close do (
        stopMCPServer()
    )
)

createDialog mcpServerRollout
