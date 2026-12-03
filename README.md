<p align="center">
  <img alt="CodeParse" src="static/logo.svg" width="560">
</p>

<p align="center">
  <img alt="Lines of Code" src="https://aschey.tech/tokei/github/cmgoffena13/codeparse?category=code">
  <a href="https://github.com/cmgoffena13/codeparse/actions"><img alt="Build Status" src="https://github.com/cmgoffena13/codeparse/actions/workflows/build-release.yml/badge.svg"></a>
  <img alt="License" src="https://img.shields.io/badge/license-MIT-informational?style=flat">
</p>

CodeParse is a codebase indexer that gives agents fast, accurate, and compact context on your Python codebases while reducing token usage. It parses your codebase and stores the relationships of your code in a local SQLite database.

<div align="center">
  <img alt="Benchmark" src="static/benchmark.png">
  <br>
  <small>See the <a href="#benchmark-evaluation">Benchmark Evaluation</a> section for more details.</small>
</div>

## Install MCP Server and Skill

macOS / Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/cmgoffena13/codeparse/main/install.sh | sh
codeparse install
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/cmgoffena13/codeparse/main/install.ps1 | iex
codeparse install
```

Installs (and overwrites) `~/.local/bin/codeparse` on macOS/Linux, or `%LOCALAPPDATA%\codeparse\codeparse.exe` on Windows. From source: `make compile` → `dist/codeparse`.

## Tools

| Tool | Description |
| --- | --- |
| `get_entry_points` | Return the project entry points. |
| `get_directory_tree` | Return the directory tree. |
| `get_file_symbol_tree` | Return the symbol tree of one file. |
| `get_symbol` | Return one symbol's definition with dependent and dependency counts. |
| `get_symbol_at_lines` | Return the symbol that covers a line range in a file. |
| `get_symbol_relations` | Return dependents or dependencies for one symbol. |
| `get_import_relations` | Return dependents or dependencies for one module. |
| `get_class_tree` | Return the inheritance tree for a class. |
| `search_symbols` | Full Text Search symbol names. |

## Resources

| Resource | Description |
| --- | --- |
| `skill://codeparse/SKILL.md` | Guided exploration skill for navigating Python codebases. |
| `workspace://codeparse/root` | Absolute path of the workspace this MCP server is indexing. |
| `stats://codeparse/sessions` | Per-session markdown table of files with tool calls and a tokens-saved range. |

## Commands

| Command | Description |
| --- | --- |
| `install` | Register the MCP server in installed clients and write the skill. |
| `uninstall` | Remove the codeparse MCP server, skill, indexes, and binary. |
| `update` | Replace the binary with the latest release (`--version` optional) and update the skill. |
| `init` | Fully index the workspace.  |
| `mcp` | Start the MCP server (used by MCP host). |

## Benchmark Evaluation

In-Progress

Ten questions found in `eval/tasks.json` are evaluated against the [SQLMesh](https://github.com/TobikoData/sqlmesh) repo using a baseline agent and an agent with the CodeParse MCP server and skill.

| Model | Baseline Avg Tokens | CodeParse Avg Tokens | Token Reduction |
| --- | --- | --- | --- |
| Grok 4.7 High Fast | 185,371 | 119,572 | -35% |
| Opus 5.5 Medium | ... | ... | ... |


## Running the Evaluation

Cursor Default Model: `grok 4.7`  
Claude Defualt Model: `opus 5.5 medium`

 - `make eval-smoke cursor` will run all 10 questions and evaluate.
 - `make eval cursor` will run all 10 questions on repeat (10 times) and evaluate. 

