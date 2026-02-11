"""Application constants and Discord API configuration."""

# Discord API
DISCORD_API_BASE = "https://discord.com/api/v10"
DISCORD_CDN_BASE = "https://cdn.discordapp.com"

# API Rate Limits
RATE_LIMIT_PER_SECOND = 50
MESSAGES_PER_REQUEST = 100

# API Endpoints
ENDPOINTS = {
    "me": "/users/@me",
    "guilds": "/users/@me/guilds",
    "guild_channels": "/guilds/{guild_id}/channels",
    "messages": "/channels/{channel_id}/messages",
    "channel": "/channels/{channel_id}",
}

# Channel Types
CHANNEL_TYPE_TEXT = 0
CHANNEL_TYPE_CATEGORY = 4
CHANNEL_TYPE_ANNOUNCEMENT = 5
CHANNEL_TYPE_FORUM = 15

TEXT_CHANNEL_TYPES = {CHANNEL_TYPE_TEXT, CHANNEL_TYPE_ANNOUNCEMENT, CHANNEL_TYPE_FORUM}

# AI Model Token Limits (context window)
MODEL_TOKEN_LIMITS = {
    "claude-opus-4.6": 200_000,
    "claude-sonnet-4.5": 200_000,
    "gpt-5.3": 200_000,
    "gpt-5.2": 200_000,
    "gemini-3-pro": 2_000_000,
    "gemini-3-flash": 2_000_000,
}

# Default chunk sizes (practical, not max context)
DEFAULT_CHUNK_TOKENS = 4_000
MAX_CHUNK_TOKENS = 32_000
CHUNK_OVERLAP_TOKENS = 200

# Recommended chunk tokens per model (based on context window & practical quality)
# Rule: ~2% of context window, min 4K, max 32K
MODEL_RECOMMENDED_CHUNKS = {
    "claude-opus-4.6": 4_000,     # 200K ctx → conservative for quality
    "claude-sonnet-4.5": 8_000,   # 200K ctx → faster model, bigger chunks OK
    "gpt-5.3": 4_000,             # 200K ctx → conservative for quality
    "gpt-5.2": 8_000,             # 200K ctx → lighter model, bigger chunks OK
    "gemini-3-pro": 16_000,       # 2M ctx → very large context window
    "gemini-3-flash": 32_000,     # 2M ctx → largest context, max throughput
}

# Tiktoken encoding for different model families
TIKTOKEN_ENCODINGS = {
    "claude": "cl100k_base",
    "gpt-5": "o200k_base",
    "gpt-4": "o200k_base",
    "gemini": None,  # Use character approximation
}

# Common bot IDs (well-known Discord bots)
KNOWN_BOT_IDS = {
    "235148962103951360",  # Avrae (D&D)
    "572301609305112596",  # Dice Maiden
    "432610292342587392",  # Mudae
    "234395307759108106",  # Rhythm
    "252128902418268161",  # Rythm
    "184405311681986560",  # NotSoBot
    "292953664492929025",  # Carl-bot
    "159985870458322944",  # MEE6
    "557628352828014614",  # Arcane
    "536991182035746816",  # ProBot
}

# Known RP bot IDs (these should be KEPT, not filtered)
KNOWN_RP_BOT_IDS = {
    "431544605209788416",  # Tupperbox
    "833410625689280573",  # PluralKit
}

# OOC patterns (Out of Character)
DEFAULT_OOC_PATTERNS = [
    r"^\(\(.*\)\)$",       # ((double parens))
    r"^\(.*\)$",           # (single parens) - full line only
    r"^//\s",              # // prefix
    r"^\[OOC\]",           # [OOC] prefix
    r"^\[잡담\]",           # [잡담] prefix
    r"^OOC:\s",            # OOC: prefix
]

# Bot command patterns
DEFAULT_BOT_COMMAND_PATTERNS = [
    r"^![\w]+",            # !command
    r"^/[\w]+",            # /command
    r"^\$[\w]+",           # $command
    r"^\.[\w]+",           # .command
    r"^-[\w]+",            # -command
]

# TRPG System message patterns (VTT bot output to filter)
DEFAULT_TRPG_SYSTEM_PATTERNS = [
    # Damage messages
    r".+이\s+\d+.*피해를\s*입었습니다",
    r"^Persistent Damage",
    r"지속적\s*(화염|냉기|전기|독|산|음파|정신|신성|사악|힘|물리)",
    # Dice notation
    r"^\d+d\d+",
    r"^Result:\s*\d+",
    # Status effects
    r"^현재 상태\s*$",
    r"^(엎드린|오프-가드|기절|혼란|매혹|공포|파악됨|둔화|가속|은신|비행)",
    # Experience & combat
    r"^Experience:\s*\d+",
    r"^Combat Experience",
    r"^전투\s*경험치",
    # Daily preparations / feat learning
    r"^Has made the following changes",
    r"^Learned the feats?",
    r"^Daily Preparations",
    r"^일일 준비",
    # Separator lines
    r"^-{3,}\s*$",
    r"^={3,}\s*$",
    # Emoji-prefixed system messages
    r"^:[a-z_]+:",
    r":white_check_mark:",
    r":baggage_claim:",
    r":crossed_swords:",
    # VTT system markers
    r"^\w+\s*\(\d+\)\s*:white_check_mark:",
    r"^Initiative\s*:",
    r"^Turn\s+\d+",
    r"^Round\s+\d+",
]

# TRPG RP protection patterns (lines matching these are ALWAYS kept)
TRPG_RP_PROTECTION_PATTERNS = [
    r'"[^"]*"',        # "대사" (speech)
    r"'[^']*'",        # '생각' (thought)
    r"^@.+",           # @행동 (action)
    r"^\*.+\*$",       # *행동* (action, asterisk style)
]

# Conversation gap threshold (seconds) for smart chunking
CONVERSATION_GAP_SECONDS = 1800  # 30 minutes

# App
APP_NAME = "Discord 로그 추출기"
APP_VERSION = "1.0.0"
