import json
import unittest

from modules.paths import PROJECT_ROOT
from modules.vocabulary import DISPLAY_LABELS, LABEL_MAP, NUM_CLASSES, WORDS


class AssistantVocabularyTest(unittest.TestCase):
    def test_training_and_mobile_use_the_same_13_signs(self):
        assets = PROJECT_ROOT / "apps/mobile/assets"
        config = json.loads((assets / "models/sign_model.json").read_text(encoding="utf-8"))
        self.assertEqual(NUM_CLASSES, 13)
        self.assertEqual(LABEL_MAP, json.loads((assets / config["labels"]).read_text(encoding="utf-8")))
        self.assertEqual(WORDS, json.loads((assets / config["dictionary"]).read_text(encoding="utf-8")))
        self.assertEqual(DISPLAY_LABELS, config["labelOverrides"])
        self.assertEqual(DISPLAY_LABELS["WORD2100"], "위(내장)")
        self.assertEqual(DISPLAY_LABELS["WORD2576"], "위(방향)")
        self.assertEqual(DISPLAY_LABELS["WORD2639"], "8")
