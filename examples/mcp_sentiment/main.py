"""MCP adapter example: expose a sentiment capability as an MCP tool.

An AI agent (Claude Desktop, Claude Code, any MCP client) can call this
capability as a native tool — no API wrapper needed.

Run as stdio MCP server (add to your MCP client config):
    python examples/mcp_sentiment/main.py

Claude Desktop config (~/.claude/claude_desktop_config.json):
    {
      "mcpServers": {
        "sentiment": {
          "command": "python",
          "args": ["<absolute-path>/examples/mcp_sentiment/main.py"]
        }
      }
    }

To test without a client, use the MCP inspector:
    npx @modelcontextprotocol/inspector python examples/mcp_sentiment/main.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))

from pydantic import BaseModel

from launchpad import Capability, capability
from launchpad.adapters.mcp import McpAdapter


class SentimentInput(BaseModel):
    text: str


class SentimentOutput(BaseModel):
    label: str          # positive | negative | neutral
    confidence: float   # 0.0 – 1.0
    reasoning: str


@capability(
    name="analyze-sentiment",
    version="1.0",
    description=(
        "Analyzes the sentiment of the provided text. "
        "Returns a label (positive, negative, or neutral), a confidence score, "
        "and a short reasoning string."
    ),
)
class SentimentAnalysis(Capability[SentimentInput, SentimentOutput]):
    def run(self, input: SentimentInput) -> SentimentOutput:
        text = input.text.lower()

        positive_words = {"great", "love", "excellent", "good", "happy", "amazing", "fantastic"}
        negative_words = {"bad", "hate", "terrible", "awful", "horrible", "disappointing", "poor"}

        words = set(text.split())
        pos = len(words & positive_words)
        neg = len(words & negative_words)

        if pos > neg:
            return SentimentOutput(
                label="positive",
                confidence=min(0.6 + pos * 0.1, 0.99),
                reasoning=f"Found {pos} positive signal(s): {words & positive_words}",
            )
        elif neg > pos:
            return SentimentOutput(
                label="negative",
                confidence=min(0.6 + neg * 0.1, 0.99),
                reasoning=f"Found {neg} negative signal(s): {words & negative_words}",
            )
        else:
            return SentimentOutput(
                label="neutral",
                confidence=0.5,
                reasoning="No strong positive or negative signals detected.",
            )


if __name__ == "__main__":
    manifest = Path(__file__).parent / "launchpad.yml"
    McpAdapter.from_manifest(SentimentAnalysis, manifest).serve()
