import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient


class PlantDiseaseSystemTests(unittest.TestCase):
    def test_focused_replies(self):
        from webapp.gateway import agent_request, concise_answer
        from webapp.knowledge import entries

        for question, expected in [('为什么会这样？', '叶绿素'), ('下一步怎么观察？', '叶背')]:
            prompt, context = agent_request(question, entries[3], 'study')
            self.assertIn(expected, context['参考'])
            self.assertNotIn('农药', prompt)
            answer = self.client.post('/api/v1/study/3', json={'question': question}).json()['answer']
            self.assertIn(expected, answer)
            self.assertLess(len(answer), 80)
        self.assertEqual(concise_answer('仅凭当前信息无法判断。检查叶背。具体农药或剂量不在本图鉴学习范围内。', '下一步怎么观察？'), '检查叶背。')

    def test_suggested_questions(self):
        for entry in self.client.get('/api/v1/knowledge').json():
            self.assertEqual(len(set(entry['questions'])), 3)
            for question in entry['questions']:
                result = self.client.post(f"/api/v1/study/{entry['class_id']}", json={"question": question}).json()
                self.assertEqual(result['status'], 'answered')
                self.assertNotIn(result['answer'], [entry['symptoms'], entry['cause'], entry['next_step']])

    def test_study(self):
        for item in self.client.get('/api/v1/knowledge').json():
            for index in range(3):
                image = self.client.get(f"/api/v1/gallery/{item['class_id']}/{index}")
                self.assertTrue(image.content.startswith(b'\xff\xd8'))
        self.assertEqual(self.client.get('/api/v1/gallery/0/-1').status_code, 404)
        result = self.client.post('/api/v1/study/31', json={'question':'典型症状？'}).json()
        self.assertIn('叶霉', result['answer'])
        self.assertNotIn('模型初步预测', result['answer'])

    @classmethod
    def setUpClass(cls):
        from webapp.app import app

        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.config_path = Path(directory.name) / 'ai.local.json'
        config = patch('webapp.gateway.CONFIG_PATH', cls.config_path)
        config.start()
        cls.addClassCleanup(config.stop)
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)

    def test_home_and_knowledge_catalog(self):
        home = self.client.get('/')
        self.assertEqual(home.status_code, 200)
        self.assertIn('上传叶片', home.text)
        entries = self.client.get('/api/v1/knowledge').json()
        self.assertEqual({entry['class_id'] for entry in entries}, set(range(38)))
        self.assertEqual(len({entry['crop'] for entry in entries}), 14)
        self.assertTrue(all(entry['sources'] for entry in entries))
        self.assertEqual(self.client.get('/api/v1/knowledge/38').status_code, 404)

    def test_predict_real_sample_and_ask_about_it(self):
        sample = self.client.get('/sample.jpg')
        self.assertEqual(sample.status_code, 200)
        response = self.client.post('/api/v1/predict', files={
            'image': ('sample.jpg', sample.content, 'image/jpeg'),
        })
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result['model'], 'MobileNetV3-Large')
        self.assertEqual(result['prediction']['label'], 'Apple___Apple_scab')
        self.assertEqual(len(result['top_predictions']), 3)
        self.assertEqual(result['status'], 'candidate')
        answer = self.client.post('/api/v1/ask', json={
            'diagnosis_id': result['diagnosis_id'], 'question': '为什么会有这些斑？',
        })
        self.assertEqual(answer.status_code, 200, answer.text)
        self.assertIn('真菌', answer.json()['answer'])
        self.assertEqual(answer.json()['mode'], 'local_knowledge')
        self.assertTrue(answer.json()['sources'])
        out_of_scope = self.client.post('/api/v1/ask', json={
            'diagnosis_id': result['diagnosis_id'], 'question': '今天天气怎么样？',
        })
        self.assertEqual(out_of_scope.json()['status'], 'out_of_scope')

    def test_ask_routes_to_configured_gateway_and_falls_back_on_auth_failure(self):
        from webapp.app import app

        sample = self.client.get('/sample.jpg')
        prediction = self.client.post('/api/v1/predict', files={
            'image': ('sample.jpg', sample.content, 'image/jpeg'),
        }).json()
        self.config_path.write_text('{"env":{"ANTHROPIC_BASE_URL":"https://example.invalid","ANTHROPIC_AUTH_TOKEN":"test-token"}}', encoding='utf-8')
        self.addCleanup(self.config_path.unlink, missing_ok=True)

        replies = iter([
            httpx.Response(200, json={'content': [{'type': 'text', 'text': '病斑可能与黑星病有关。'}]}),
            httpx.Response(401),
        ])

        async def simulate_gateway(request):
            self.assertEqual(json.loads(request.content)['model'], 'deepseek-chat')
            return next(replies)

        gateway = httpx.AsyncClient(transport=httpx.MockTransport(simulate_gateway))
        self.addCleanup(self.client.portal.call, gateway.aclose)
        with patch.object(app.state, 'ai_client', gateway):
            request = {'diagnosis_id': prediction['diagnosis_id'], 'question': '为什么会出现这些斑？'}
            ai = self.client.post('/api/v1/ask', json=request).json()
            self.assertEqual(ai['mode'], 'ai')
            self.assertEqual(ai['model'], 'deepseek-chat')
            self.assertTrue(ai['sources'])
            fallback = self.client.post('/api/v1/ask', json=request).json()
            self.assertEqual(fallback['mode'], 'local_knowledge')
            self.assertEqual(fallback['ai_status'], 'auth_failed')

    def test_reject_invalid_upload_and_missing_result(self):
        response = self.client.post('/api/v1/predict', files={
            'image': ('broken.jpg', b'not an image', 'image/jpeg'),
        })
        self.assertEqual(response.status_code, 415)
        response = self.client.post('/api/v1/ask', json={
            'diagnosis_id': '00000000-0000-0000-0000-000000000000', 'question': '病因是什么？',
        })
        self.assertEqual(response.status_code, 404)

    def test_local_answers_preserve_uncertainty_and_health(self):
        from webapp.knowledge import answer_question, entries

        uncertain = answer_question('为什么会发病？', entries[0], 'uncertain')
        self.assertIn('补拍', uncertain['answer'])
        healthy = answer_question('为什么会发病？', entries[3], 'healthy')
        self.assertIn('健康', healthy['answer'])
        self.assertNotIn('真菌', healthy['answer'])
        transmission = answer_question('这种病怎么传播？', entries[35], 'candidate')
        self.assertEqual(transmission['status'], 'out_of_scope')
        impact = answer_question('这对叶子会有什么影响吗？', entries[0], 'candidate')
        self.assertEqual(impact['status'], 'answered')
        self.assertIn('斑点', impact['answer'])
        self.assertTrue(impact['sources'])


if __name__ == '__main__':
    unittest.main()

