Jouleon command line and MCP server
===================================

This folder holds one program, jouleon (jouleon.exe on Windows). Nothing has to be installed:
put it in any folder and start it in a terminal.

  jouleon --help                 all commands
  jouleon mcp                    MCP server for Claude and other AI clients (stdio)

Connect it to Claude Code (use the full path of the program):

  claude mcp add --scope user jouleon -- /full/path/to/jouleon mcp

Step-by-step guide, also for Claude Desktop:
https://github.com/jouleon/jouleon/wiki/MCP-Server

Licence: AGPL-3.0-or-later or a commercial licence, see LICENSE and LICENSING.md.
Source code: https://github.com/jouleon/jouleon
