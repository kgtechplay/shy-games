from app.schemas.game import GameItem


def get_game_catalog() -> list[GameItem]:
    return [
        GameItem(
            id="quizzo",
            name="Quizzo",
            path="/games/quizzo",
            tag="LLM Quiz",
            accent="sunrise",
            description="Topic-based quiz adventures with text and voice-friendly gameplay.",
            modes=["Text", "Audio", "Mixed"],
            status="Ready for build",
        ),
        GameItem(
            id="puzzles",
            name="Puzzles",
            path="/games/puzzles",
            tag="Logic",
            accent="meadow",
            description="A flexible home for visual puzzles, patterns, and challenge boards.",
            modes=["Text", "Visual"],
            status="Placeholder",
        ),
        GameItem(
            id="riddles",
            name="Riddles",
            path="/games/riddles",
            tag="Word Play",
            accent="berry",
            description="Short brain teasers, clever clues, and explain-the-answer moments.",
            modes=["Text", "Audio"],
            status="Placeholder",
        ),
        GameItem(
            id="maths",
            name="Maths",
            path="/games/maths",
            tag="Numbers",
            accent="tide",
            description="Quick-fire arithmetic, patterns, and level-based number challenges.",
            modes=["Text", "Audio", "Mixed"],
            status="Placeholder",
        ),
        GameItem(
            id="read-a-story",
            name="Read a Story",
            path="/games/read-a-story",
            tag="Reading",
            accent="gold",
            description="Story moments, guided reading, and audio narration with follow-up play.",
            modes=["Text", "Audio", "Mixed"],
            status="Placeholder",
        ),
    ]
