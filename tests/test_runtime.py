"""Cache invalidation and safe legacy/refusal presentation regressions."""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from src import runtime


class RuntimeTests(unittest.TestCase):
    def test_stale_backend_module_is_reloaded_before_factory_is_used(self):
        module = SimpleNamespace(BACKEND_REVISION=('old',), from_env=Mock(return_value='fresh'))
        with patch.object(runtime, 'backend_revision', return_value=('new',)), \
             patch.object(runtime.importlib, 'import_module', return_value=module), \
             patch.object(runtime.importlib, 'reload') as reload_module, \
             patch.object(runtime, 'MODULES', ('agent_loop',)), \
             patch.dict(runtime.sys.modules, {'src.agent_loop': module}):
            self.assertEqual(runtime.fresh_agent('workspace'), 'fresh')
            reload_module.assert_called_once_with(module)
            module.from_env.assert_called_once_with('workspace')

    def test_unchanged_backend_does_not_reload_patched_or_active_factory(self):
        module = SimpleNamespace(BACKEND_REVISION=('current',), from_env=Mock(return_value='same'))
        with patch.object(runtime, 'backend_revision', return_value=('current',)), \
             patch.object(runtime.importlib, 'import_module', return_value=module), \
             patch.object(runtime.importlib, 'reload') as reload_module:
            self.assertEqual(runtime.fresh_agent('workspace'), 'same')
            reload_module.assert_not_called()

    def test_streamlit_backend_cache_changes_with_source_revision(self):
        import app.streamlit_app as ui
        ui.st.cache_resource.clear()
        with patch.object(ui, 'backend_revision', return_value=('one',)):
            first = ui.backend_service()
            self.assertIs(first, ui.backend_service())
        with patch.object(ui, 'backend_revision', return_value=('two',)):
            self.assertIsNot(first, ui.backend_service())
        ui.st.cache_resource.clear()

    def test_withheld_null_answer_and_trace_are_normalized_without_released_claims(self):
        from app.streamlit_app import presentable_result
        from app.experience import flow_html
        for q in ('what is vector DB?', 'What is RRF?'):
            result = presentable_result({'question': q, 'status': 'refused', 'answer': None, 'trace': None})
            self.assertEqual(result['status'], 'refused')
            self.assertEqual(result['answer']['citations'], [])
            self.assertIn('do not have sufficient evidence', result['answer']['aishwarya_concept'])
            self.assertIn('const d=', flow_html(q, result))


if __name__ == '__main__':
    unittest.main()
