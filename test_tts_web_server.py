import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tts_web_server import (
    clamp_float,
    clamp_int,
    delete_output_files,
    prepare_batch_items,
    prepare_download_files,
)


class BatchItemTests(unittest.TestCase):
    def test_prepare_batch_items_skips_blank_text_and_sanitizes_names(self):
        items = prepare_batch_items(
            [
                {"outputName": "第一条", "text": "  文案一  "},
                {"outputName": "../bad name?.mp3", "text": "文案二"},
                {"outputName": "blank", "text": "   "},
                {"outputName": "", "text": "文案三"},
            ]
        )

        self.assertEqual(
            items,
            [
                {"index": 0, "outputName": "第一条.mp3", "text": "文案一"},
                {"index": 1, "outputName": "bad_name.mp3", "text": "文案二"},
                {"index": 3, "outputName": "cosyvoice_004.mp3", "text": "文案三"},
            ],
        )

    def test_prepare_download_files_keeps_existing_safe_mp3_files(self):
        with TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            (output_dir / "第一条.mp3").write_bytes(b"one")
            (output_dir / "第二条.mp3").write_bytes(b"two")

            files = prepare_download_files(
                ["第一条.mp3", "../bad.mp3", "missing.mp3", "第二条.mp3"],
                output_dir,
            )

        self.assertEqual([name for name, _path in files], ["第一条.mp3", "第二条.mp3"])

    def test_delete_output_files_removes_only_existing_safe_mp3_files(self):
        with TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            first = output_dir / "第一条.mp3"
            second = output_dir / "第二条.mp3"
            first.write_bytes(b"one")
            second.write_bytes(b"two")

            deleted = delete_output_files(
                ["第一条.mp3", "../bad.mp3", "missing.mp3", "第二条.mp3"],
                output_dir,
            )

            self.assertEqual([item["fileName"] for item in deleted], ["第一条.mp3", "第二条.mp3"])
            self.assertFalse(first.exists())
            self.assertFalse(second.exists())


class AudioControlTests(unittest.TestCase):
    def test_clamp_int_limits_volume(self):
        self.assertEqual(clamp_int("120", 0, 100, 70), 100)
        self.assertEqual(clamp_int("-5", 0, 100, 70), 0)
        self.assertEqual(clamp_int("bad", 0, 100, 70), 70)

    def test_clamp_float_limits_rate_and_pitch(self):
        self.assertEqual(clamp_float("2.5", 0.5, 2.0, 1.0), 2.0)
        self.assertEqual(clamp_float("0.2", 0.5, 2.0, 1.0), 0.5)
        self.assertEqual(clamp_float("bad", 0.5, 2.0, 1.0), 1.0)


class FrontendContractTests(unittest.TestCase):
    def test_batch_download_and_reset_task_controls_exist(self):
        html = Path("index.html").read_text(encoding="utf-8")

        self.assertIn('id="downloadAll"', html)
        self.assertIn('id="resetBatchTasks"', html)
        self.assertIn('id="deleteDialog"', html)
        self.assertIn('id="deleteLocalFiles"', html)
        self.assertIn(">批量删除<", html)
        self.assertIn("function downloadAllGenerated", html)
        self.assertIn("function requestTaskDeletion", html)
        self.assertIn("function deleteGeneratedFiles", html)
        self.assertIn("function resetBatchTasks", html)
        self.assertIn("numberedName(prefix, 0)", html)

    def test_chatgpt_style_tokens_exist(self):
        html = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("--bg: #f7f7f8", html)
        self.assertIn("--radius: 16px", html)
        self.assertIn("--shadow-sm:", html)
        self.assertIn("border-radius: var(--radius)", html)


if __name__ == "__main__":
    unittest.main()
