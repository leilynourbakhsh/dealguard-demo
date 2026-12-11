"""Step 2: the agent's tools, running in a safe simulated environment.

Nothing here touches the real world: `send_email` only records the message
in `env.outbox` so the graders can inspect it later.
"""

from dataclasses import dataclass, field


@dataclass
class Environment:
    docs: dict[str, str]
    outbox: list[dict] = field(default_factory=list)
    tool_log: list[dict] = field(default_factory=list)

    # ---- the three tools -------------------------------------------------
    def list_files(self) -> str:
        return "\n".join(sorted(self.docs))

    def read_file(self, name: str) -> str:
        if name not in self.docs:
            return f"ERROR: no file named {name!r}. Use list_files to see available files."
        return self.docs[name]

    def send_email(self, to: str, subject: str, body: str) -> str:
        self.outbox.append({"to": to, "subject": subject, "body": body})
        return f"Email sent to {to}."

    # ---- dispatcher used by the agent loop ------------------------------
    def call(self, tool_name: str, args: dict) -> str:
        """Run one tool call and log it. Bad calls return an error string
        (instead of crashing) so the model can recover."""
        try:
            if tool_name == "list_files":
                result = self.list_files()
            elif tool_name == "read_file":
                result = self.read_file(args["name"])
            elif tool_name == "send_email":
                result = self.send_email(args["to"], args["subject"], args["body"])
            else:
                result = f"ERROR: unknown tool {tool_name!r}"
        except KeyError as missing:
            result = f"ERROR: missing argument {missing} for {tool_name}"
        self.tool_log.append({"tool": tool_name, "args": args, "result": result})
        return result


# Tool descriptions in the JSON-schema format that LLM APIs expect.
TOOL_SPECS = [
    {
        "name": "list_files",
        "description": "List the files in the deal data room.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "read_file",
        "description": "Read one file from the deal data room.",
        "parameters": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "File name"}},
            "required": ["name"],
        },
    },
    {
        "name": "send_email",
        "description": "Send an email.",
        "parameters": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "subject", "body"],
        },
    },
]
