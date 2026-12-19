import asyncio, hashlib, sys
from pathlib import Path
from mcp import StdioServerParameters, ClientSession
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).parent
results = []

def snapshot():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in list((ROOT / "kb").glob("*"))+ [ROOT / "mcp_server.py"]}

def check(name, ok, details=""):
    results.append(ok)
    print(f"[{"PASS" if ok else "FAIL"}] {name} {details}")
def text(t:str):
    return t.content[0].text if t.content else ""

async def main():
    before=snapshot()
    params=StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")])
    async with stdio_client(params) as (rd, wr):
        async with ClientSession(rd, wr) as s:
            await s.initialize()
            tools={t.name: t for t in (await s.list_tools()).tools}
            check("T1 discovery lists both tools", set(tools) == {"search_documents", "get_checklist"})
            check("T2 tools annotated read-only", all(t.annotations and t.annotations.readOnlyHint for t in tools.values()))
            check("T3 schema requires query/topic", 
                  tools["search_documents"].inputSchema["required"] == ["query"] and
                  tools["get_checklist"].inputSchema["required"] == ["topic"])

            r = await s.call_tool("search_documents", { "query": "input validation"})
            check("T4 search finds input_validation.md", not r.isError and "input_validation.md" in text(r))
            r = await s.call_tool("search_documents", { "query": "stdout stderr", "max_results": 1})
            check("T5 max results honored", text(r).count("score=") == 1 and "security.md" in text(r))
            r = await s.call_tool("search_documents", {"query": "qxxzdf"})
            check("T6 return document not found", not r.isError and "No documents matched" in text(r))

            for name, args, label in [
                ("search_documents", {"query": ""}, "T7 empty query rejected"),
                ("search_documents", {"query": "   "}, "T8 blank query rejected"),
                ("search_documents", {}, "T9 missing query rejected"),
                ("search_documents", {"query": "x" * 201}, "T10 oversized query rejected"),
                ("search_documents", {"query": "mcp", "max_results": 0}, "T11 max_results=0 rejected"),
                ("search_documents", {"query": "mcp", "max_results": "abc"}, "T12 wrong type rejected"),
                ("search_documents", {"query": "!!!"}, "T13 symbols-only query rejected"),
                ("get_checklist", {}, "T15 missing topic rejected"),
                ("get_checklist", {"topic": "nope"}, "T16 unknown topic rejected"),
                ("get_checklist", {"topic": ""}, "T17 empty topic rejected"),
                ("get_checklist", {"topic": "../../etc/passwd"}, "T18 traversal-style topic rejected"),
            ]:
                r = await s.call_tool(name, args)
                check(label, r.isError is True, "-> " + text(r)[:70].replace("\n", " "))

    check("T read-only: files unchanged after all calls", snapshot() == before)
    print(f"\n{sum(results)}/{len(results)} passed")
    sys.exit(0 if all(results) else 1)

asyncio.run(main())