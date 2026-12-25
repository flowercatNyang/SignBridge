"""Class order shared by training and the deployed 13-sign classifier."""

WORDS = {
    "WORD1152": "아프다",
    "WORD2100": "위",
    "WORD2577": "아래",
    "WORD1592": "회사",
    "WORD1528": "엄마",
    "WORD1157": "나",
    "WORD0948": "가깝다",
    "WORD0932": "매일매일",
    "WORD1273": "일어나다",
    "WORD2639": "팔",
    "WORD2268": "그렇다",
    "WORD1359": "틀리다",
    "WORD2576": "상부"
}

LABEL_MAP = {key: index for index, key in enumerate(WORDS)}
NUM_CLASSES = len(WORDS)
EXPECTED_PER_CLASS = {"expert": 50, "team": 25}

DISPLAY_LABELS = {
    "WORD2100": "위(내장)",
    "WORD2576": "위(방향)",
    "WORD2639": "8",
}
