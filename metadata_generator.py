
def generate_metadata(game: str, topic: str, language: str = "en"):
    game = game.strip()[:60]
    topic = topic.strip()[:200]

    if not game or not topic:
        raise ValueError("Game and topic are required")

    if language == "hi":
        title = f"{game} में {topic} 🔥"
        description = (
            f"देखिए {game} का शानदार {topic} गेमप्ले! "
            "वीडियो पसंद आए तो Like और Subscribe करें।"
        )
        hashtags = [
            "#Gaming", "#HindiGaming", "#GamingShorts",
            f"#{game.replace(' ', '')}", "#Gameplay"
        ]
    else:
        title = f"{game} - {topic} 🔥 #Shorts"
        description = (
            f"Watch this exciting {game} gameplay: {topic}! "
            "Like, share and subscribe for more gaming videos."
        )
        hashtags = [
            "#Gaming", "#GamingShorts", "#Gameplay",
            f"#{game.replace(' ', '')}", "#Shorts"
        ]

    return {
        "game": game,
        "title": title,
        "description": description,
        "hashtags": hashtags,
        "note": "AI-assisted template suggestions; review before publishing."
    }
  
