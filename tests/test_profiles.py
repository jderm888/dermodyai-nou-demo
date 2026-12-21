import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'shared'))
sys.path.insert(0, str(ROOT / 'bd-research-agent'))
import company_profiles as cp

from fastapi import FastAPI
from fastapi.testclient import TestClient
import setup_routes


def acme(**overrides):
    profile = {
        'name': 'Acme Defense Systems',
        'location': 'Huntsville, AL',
        'bd_context': 'Small business. Radar engineering for MDA.',
        'why_us_guidance': 'radar depth',
        'capabilities': [
            {'name': 'Radar Engineering', 'summary': 'Radar models for MDA.', 'highlights': 'Clutter models\nTracking filters', 'keywords': 'radar, MDA'},
            {'name': '', 'summary': '', 'highlights': '', 'keywords': ''},  # empty block left on the form
        ],
        'naics_profiles': [{'label': 'Engineering', 'codes': '541330, 541715', 'description': 'Engineering R&D'}],
        'sam_naics': '541330',
    }
    profile.update(overrides)
    return profile


class ProfileStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patches = [patch.object(cp, 'PROFILES_DIR', Path(self.tmp.name)), patch.dict(os.environ, {}, clear=False)]
        for p in self.patches:
            p.start()
        os.environ.pop('COMPANY_PROFILE', None)

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def test_default_active_is_lockheed(self):
        self.assertEqual(cp.active_profile_id(), 'lockheed_martin')
        self.assertEqual(cp.get_active()['name'], 'Lockheed Martin')

    def test_save_normalizes_form_input(self):
        pid = cp.save_profile(acme())
        self.assertEqual(pid, 'acme_defense_systems')
        saved = cp.get_profile(pid)
        self.assertEqual(list(saved['capabilities']), ['radar_engineering'])  # empty block dropped
        self.assertEqual(saved['capabilities']['radar_engineering']['highlights'], ['Clutter models', 'Tracking filters'])
        self.assertEqual(saved['capabilities']['radar_engineering']['keywords'], ['radar', 'MDA'])
        self.assertEqual(saved['naics_profiles']['engineering']['codes'], ['541330', '541715'])
        self.assertEqual(saved['sam_naics'], ['541330'])

    def test_activate_switches_the_active_company(self):
        pid = cp.save_profile(acme())
        cp.set_active(pid)
        self.assertEqual(cp.get_active()['name'], 'Acme Defense Systems')
        self.assertIn({'id': pid, 'name': 'Acme Defense Systems', 'built_in': False, 'custom': True}, cp.list_profiles())

    def test_validation_errors(self):
        cases = {
            'Company name is required': acme(name=' '),
            'at least one capability': acme(capabilities=[]),
            'NAICS codes must be 6 digits': acme(naics_profiles=[{'label': 'X', 'codes': '5413'}]),
            'at most 3': acme(sam_naics='541330, 541715, 541512, 541511'),
            'needs both a name and a summary': acme(capabilities=[{'name': 'Radar', 'summary': ''}]),
        }
        for message, profile in cases.items():
            with self.subTest(message):
                with self.assertRaisesRegex(ValueError, message):
                    cp.save_profile(profile)

    def test_editing_builtin_saves_a_copy_and_delete_restores_it(self):
        cp.save_profile(acme(name='Lockheed Martin'), 'lockheed_martin')
        self.assertEqual(cp.get_profile('lockheed_martin')['location'], 'Huntsville, AL')
        cp.delete_profile('lockheed_martin')
        self.assertEqual(cp.get_profile('lockheed_martin')['location'], 'Bethesda, MD')
        with self.assertRaises(KeyError):
            cp.delete_profile('nou_systems')  # built-ins without a saved copy can't be deleted

    def test_deleted_active_profile_falls_back_to_default(self):
        pid = cp.save_profile(acme())
        cp.set_active(pid)
        cp.delete_profile(pid)
        self.assertEqual(cp.active_profile_id(), 'lockheed_martin')

    def test_unsafe_ids_are_rejected(self):
        for bad in ('../etc', 'A B', ''):
            with self.subTest(bad), self.assertRaises((ValueError, KeyError)):
                cp.get_profile(bad)

    def test_agents_follow_the_active_company(self):
        import naics_config
        cp.set_active(cp.save_profile(acme()))
        self.assertEqual(list(naics_config.naics_profiles()), ['engineering'])
        self.assertEqual(naics_config.sam_naics_codes(), ['541330'])
        sys.path.insert(0, str(ROOT / 'proposal-agent'))
        import capabilities
        self.assertIn('Radar Engineering', capabilities.get_capabilities_for_matching())


class SetupApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir_patch = patch.object(cp, 'PROFILES_DIR', Path(self.tmp.name))
        self.dir_patch.start()
        app = FastAPI()
        app.include_router(setup_routes.router)
        self.client = TestClient(app)

    def tearDown(self):
        self.dir_patch.stop()
        self.tmp.cleanup()

    def test_setup_page_renders(self):
        res = self.client.get('/setup')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Company Setup', res.text)

    def test_save_activate_list_delete(self):
        res = self.client.post('/api/profiles', json={'profile': acme(), 'activate': True})
        self.assertEqual(res.json(), {'id': 'acme_defense_systems', 'active': 'acme_defense_systems'})
        listing = self.client.get('/api/profiles').json()
        self.assertEqual(listing['active'], 'acme_defense_systems')
        self.assertEqual(self.client.get('/api/profiles/acme_defense_systems').json()['name'], 'Acme Defense Systems')
        self.assertEqual(self.client.post('/api/profiles/lockheed_martin/activate').json(), {'active': 'lockheed_martin'})
        self.assertEqual(self.client.delete('/api/profiles/acme_defense_systems').status_code, 200)
        self.assertEqual(self.client.get('/api/profiles/acme_defense_systems').status_code, 404)

    def test_invalid_profile_returns_422_with_reason(self):
        res = self.client.post('/api/profiles', json={'profile': acme(name='')})
        self.assertEqual(res.status_code, 422)
        self.assertIn('Company name is required', res.json()['detail'])

    def test_draft_uses_claude_and_passes_notes_through(self):
        draft = dict(acme(), notes=['NAICS 541715 suggested'])
        with patch.object(setup_routes, 'draft_profile', return_value=draft) as fake:
            res = self.client.post('/api/profiles/draft', json={'text': 'Acme does radar.'})
        fake.assert_called_once_with('Acme does radar.')
        self.assertEqual(res.json()['notes'], ['NAICS 541715 suggested'])

    def test_draft_rejects_empty_and_oversized_text_without_calling_claude(self):
        import profile_drafter
        with patch.object(profile_drafter.anthropic, 'Anthropic', side_effect=AssertionError('API called')):
            self.assertEqual(self.client.post('/api/profiles/draft', json={'text': '  '}).status_code, 422)
            res = self.client.post('/api/profiles/draft', json={'text': 'x' * 60_001})
        self.assertEqual(res.status_code, 422)
        self.assertIn('limit', res.json()['detail'])


if __name__ == '__main__':
    unittest.main()
