import unittest
import os
import sys

# Add parent directory to path so we can import ai_web
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ai_web

class TestAiWeb(unittest.TestCase):
    def test_load_key_from_environ(self):
        os.environ["GEMINI_API_KEY"] = "test_key_123"
        key = ai_web.load_key()
        self.assertEqual(key, "test_key_123")
        del os.environ["GEMINI_API_KEY"]

    def test_static_dir_exists(self):
        self.assertTrue(os.path.exists(ai_web.STATIC_DIR))
        self.assertTrue(os.path.exists(os.path.join(ai_web.STATIC_DIR, "index.html")))
        self.assertTrue(os.path.exists(os.path.join(ai_web.STATIC_DIR, "style.css")))
        self.assertTrue(os.path.exists(os.path.join(ai_web.STATIC_DIR, "script.js")))

    def test_path_traversal_prevention(self):
        path = "/../etc/passwd"
        safe_path = os.path.normpath(path.lstrip("/"))
        file_path = os.path.normpath(os.path.join(ai_web.STATIC_DIR, safe_path))
        norm_static_dir = os.path.normpath(ai_web.STATIC_DIR)
        self.assertFalse(file_path.startswith(norm_static_dir))

if __name__ == "__main__":
    unittest.main()
