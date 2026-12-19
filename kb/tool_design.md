# Tool Design
Every MCP tool has a name, a description and a JSON Schema for its inputs. Clients discover tools through tools/list. Good descriptions tell the model when to call the tool. Mark read-only tools with the readOnlyHint annotation so clients know they do not modify state.
