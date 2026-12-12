"""Optional local stdio MCP adapter. Never expose as an unauthenticated HTTP service."""
import os
from pathlib import Path
from fastmcp import FastMCP
from media import process

root = Path(os.environ['MEDIA_WORKSPACE']).resolve(strict=True)
mcp = FastMCP('media-intelligence')


@mcp.tool
def media_task(mode: str, source: str, start: float | None = None, end: float | None = None) -> dict:
    """Process a relative media file or an approved HTTPS URL; return verified artifact paths."""
    return process(root, mode, source, start, end)


if __name__ == '__main__':
    mcp.run(transport='stdio')
