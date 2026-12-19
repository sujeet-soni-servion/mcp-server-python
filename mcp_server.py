import re
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

KB_DIR=Path(__file__).parent / "kb"
MAX_QUERY_LEN=200
READ_ONLY=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                          idempotentHint=True, openWorldHint=False)

mcp = FastMCP("Knowledge server")

CHECKLISTS = {
    "mcp-server": ["Define tool names, descriptions and input schemas",
                   "Mark read-only tools with readOnlyHint",
                   "Validate all inputs (type, length, range)",
                   "Return clear errors for invalid input",
                   "Log to stderr only (stdio transport)",
                   "Test discovery and every tool with an MCP client"],
    "security-review": ["Apply least privilege (read-only where possible)",
                        "Block path traversal and injection",
                        "Keep secrets out of outputs",
                        "Limit input and output sizes"],
    "release": ["Run all tests", "Update documentation", "Tag the version",
                "Verify rollback plan"],
}

def _tokens(text:str) -> list[str]:
    return re.findall(r"[a-b0-9]+", text.lower())

@mcp.tool(annotations=READ_ONLY)
def search_documents(query:str, max_results:int=3) -> str:
    """Search the local knowledge base (markdown files) for a query.

    Args:
        query: Search text, 1-200 characters, e.g. "input validation".
        max_results: Number of results to return, 1-10 (default 3).
    Returns matching document names with a relevance score and snippet.
    Read-only: never modifies any file.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query is required and must be non-empty string")
    if len(query) > MAX_QUERY_LEN:
        raise ValueError(f"query too long (max {MAX_QUERY_LEN} characters)")
    if not isinstance(max_results, int) or isinstance(max_results, bool) \
                                        or not 1 <= max_results <= 10:
        raise ValueError("max_results must be an integer between 1 and 10")
    terms= set(_tokens(query))
    if not terms:
        raise ValueError("terms must contain letters or number")
    if not KB_DIR.is_dir():
        raise RuntimeError("knowledge base directory is unavailable")

    hits = []
    for f in sorted(KB_DIR.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        words = _tokens(text)
        score = sum(words.count(t) for t in terms)
        if score:
            hits.append((score, f.name, " ".join(text.split())[:200]))
    if not hits:
        return f"No documents matched '{query}'."
    hits.sort(key=lambda h: (-h[0], h[1]))
    return "\n\n".join(f"[{n}] score={s}\n{snip}..." for s, n, snip in hits[:max_results])

@mcp.tool(annotations=READ_ONLY)
def get_checklist(topic:str) -> str:
    """Retrieve checklist for a topic. Read-only.
    
    Args:
        topic: One of "mcp-server", "security-review", "release"
         (case-insensitive). Use "list" to see available topics. """

    if not isinstance(topic, str) or not topic.strip():
        raise ValueError(f"topic must be an non-empty string")

    key= topic.strip().lower()
    if key == "list":
        return "Available topics: " + ", ".join(sorted(CHECKLISTS))
    if key not in CHECKLISTS:
        raise ValueError(f"Unknown topic: '{topic}'. Available topics: " + ", ".join(sorted(CHECKLISTS)))
    return "\n".join("- [ ] {item}" for item in CHECKLISTS[key])

if __name__ == "__main__":
    mcp.run(transport="stdio")