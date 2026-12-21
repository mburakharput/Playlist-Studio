"""Protect business actions when editing page layouts.

These checks deliberately do not create a Tk window. A missing callback must be
reported as one focused failure, not as dozens of cascading UI setup errors.
"""
import unittest
from app import App


class LayoutCallbackIntegrity(unittest.TestCase):
    def test_import_and_comparison_callbacks_remain_available(self):
        names = (
            "new_workspace", "import_file", "accept_import", "paste_text",
            "save_workspace", "choose_record", "open_workspace",
            "scan_workspace", "reload_current_workspace", "render_results",
            "persist_results", "select_results", "toggle_result",
            "alternatives", "add_results", "export_tracks", "export_results",
            "build_compare", "update_compare_selection_text", "compare_lists",
            "new_result_playlist",
        )
        for name in names:
            with self.subTest(method=name):
                self.assertTrue(callable(getattr(App, name, None)), name)

    def test_labels_backup_and_recovery_callbacks_remain_available(self):
        names = (
            "render_categories", "selected_category_tracks", "label_selected",
            "automatic_scan", "open_automatic_report",
            "show_automatic_report", "track_note", "export_labels",
            "import_labels", "confirm_transfer", "transfer",
            "show_duplicates", "show_operation_details",
            "select_operation_backup", "backup_database", "backup_selected",
            "restore_backup", "undo_operation", "invalidate_loaded",
            "selected_record_key", "restore_record_selection", "refresh_local",
        )
        for name in names:
            with self.subTest(method=name):
                self.assertTrue(callable(getattr(App, name, None)), name)

    def test_rule_callbacks_remain_available(self):
        for name in ("get_rule", "save_rule", "load_rule", "run_rule"):
            with self.subTest(method=name):
                self.assertTrue(callable(getattr(App, name, None)), name)


if __name__ == "__main__":
    unittest.main()
