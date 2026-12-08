<p align="center"><img src="https://raw.githubusercontent.com/open-orbit/orbit/main/docs/brand/orbit-logo.png" width="360" alt="Open ORBIT logo"></p>

# ORBIT MCP

Experimental Model Context Protocol server for one operator-selected local
composed-twin snapshot. The server uses the official Python SDK and stdio.
Read tools are available by default. Use `--allow-proposals` to expose the
fourth tool, which computes a proposal without mutating the twin. The process
exposes no HTTP endpoint and accepts neither filenames nor arbitrary external
URLs from tools.

Install the [Python SDK](https://github.com/open-orbit/orbit-python) and
[Planner](https://github.com/open-orbit/orbit-planner) packages first, then
`python -m pip install .`. Configure a host to run `orbit-mcp /absolute/path/to/planning-site.json`.
Use the commands below for the Python SDK and separate Node JSON-RPC clients.

```sh
python -m unittest discover -s tests -v
node tests/independent-client.mjs python
```

See [mcp.json](mcp.json) for protocol version, startup and permissions. Approval
is evaluated separately from the agent exchange. A proposal is never live
execution authority. See the [agent contracts](https://github.com/open-orbit/orbit-planner/blob/main/src/orbit_planner/contracts/tools.json).
