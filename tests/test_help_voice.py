import array
import datetime as dt
import io
import os
import subprocess
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from unittest.mock import patch

import config
from adapters.mock import MockAdapter
from core.models import JTError
from help_voice import DAILY_SECONDS, MAX_BODY, decode_audio, recognize, reserve
from main import create_app
from storage.repository import Blobs, LocalRepository


def wave_audio(frames):
    audio = io.BytesIO()
    with wave.open(audio, 'wb') as writer:
        writer.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        writer.writeframes(array.array('h', frames).tobytes())
    return audio.getvalue()


class HelpVoice(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = LocalRepository(directory.name)
        blobs = Blobs(directory.name)
        enabled = patch.dict(os.environ, JT_ASK_VOICE_ENABLED='1', JT_SESSION_SECRET='test-secret')
        self.addCleanup(enabled.stop)
        enabled.start()
        with patch.object(config, 'MODE', 'LIVE'), patch.object(config, 'PROJECT', 'test-project'):
            self.app = create_app(self.repo, MockAdapter(self.repo, blobs), blobs, testing=True)
        self.client = self.app.test_client()
        self.csrf = self.client.get('/api/v1/session').json['csrf']
        self.wav = wave_audio([1024, -1024] * 1600)

    def post(self, lang='en', data=None, mime='audio/wav', key='operation-01', **headers):
        return self.client.post('/api/v1/help/transcribe?lang=' + lang, data=self.wav if data is None else data,
                                content_type=mime, headers={'Origin': 'http://localhost',
                                'X-CSRF-Token': self.csrf, 'Idempotency-Key': key, **headers})

    def test_languages_and_no_persistence_of_audio_or_question(self):
        with patch('help_voice.recognize', side_effect=['That was never stated.', '記載されていません。']) as call:
            for lang in ('en', 'ja'):
                result = self.post(lang, key='recording-' + lang)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(list(result.json), ['text'])
                self.assertEqual(call.call_args.args[1], lang)
            self.assertEqual(self.post('ja', key='recording-ja').status_code, 409)
            self.assertEqual(call.call_count, 2)
        state = self.repo.path.read_text()
        self.assertNotIn('That was never', state)
        self.assertNotIn('記載', state)
        self.assertNotIn('recording-', state)
        self.assertEqual(self.repo.get('voice', 'global')['seconds'], 2)

    def test_invalid_input_or_unauthorized_request_never_contacts_speech(self):
        with patch('help_voice.recognize') as call:
            for response, status in [
                    (self.post(**{'X-CSRF-Token': 'invalid'}), 403),
                    (self.post(Origin='https://example.org'), 403),
                    (self.post(Origin=''), 403), (self.post('fr'), 400),
                    (self.post(mime='text/plain'), 415), (self.post(data=b'invalid'), 422),
                    (self.post(data=wave_audio([0] * 1600)), 422),
                    (self.post(data=b'a' * (MAX_BODY + 1)), 413),
                    (self.post(data=wave_audio([300] * (16000 * 47))), 413)]:
                self.assertEqual(response.status_code, status)
            call.assert_not_called()
            self.assertIsNone(self.repo.get('voice', 'global'))

    def test_real_browser_recording_formats(self):
        for mime, options in [('audio/webm', ['-c:a', 'libopus', '-f', 'webm']),
                              ('audio/mp4', ['-c:a', 'aac', '-movflags', 'frag_keyframe+empty_moov', '-f', 'mp4'])]:
            with self.subTest(mime=mime):
                raw = subprocess.check_output(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                                               'sine=frequency=440:duration=0.5', *options, 'pipe:1'])
                self.assertLess(abs(len(decode_audio(raw, mime)) - 16000), 1800)

    def test_concurrent_reservations_honor_shared_daily_and_money_limits(self):
        day = dt.datetime.now(dt.timezone.utc).date().isoformat()
        self.repo.put('voice', 'global', {'day': day, 'seconds': DAILY_SECONDS - 1})
        def last_second(owner):
            try:
                reserve(self.repo, owner, 'operation', 1)
                return 200
            except JTError as exc:
                return exc.status
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(last_second, ['alice', 'bob'])), [200, 429])
        self.repo.put('voice', 'global', {'day': day, 'seconds': 0})
        self.repo.put('budget', 'global', {'spent_usd': config.MAX_COST, 'day': day, 'decisions': 0, 'calls': 0})
        self.assertEqual(last_second('carol'), 429)
        self.assertEqual(self.repo.get('voice', 'global')['seconds'], 0)

    def test_regional_recognition_request_and_empty_result(self):
        with patch('google.auth.default', return_value=(object(), None)), \
                patch('google.auth.transport.requests.AuthorizedSession') as session, \
                patch.object(config, 'PROJECT', 'test-project'), patch.dict(os.environ, JT_SPEECH_LOCATION='us'):
            client = session.return_value.__enter__.return_value
            response = client.post.return_value
            response.status_code = 200
            response.json.return_value = {'results': [{'alternatives': [{'transcript': 'あ'}]},
                                                       {'alternatives': [{'transcript': 'い'}]}]}
            self.assertEqual(recognize(b'pcm', 'ja'), 'あい')
            args, kwargs = client.post.call_args
            self.assertEqual(args[0], 'https://us-speech.googleapis.com/v2/projects/test-project/locations/us/recognizers/_:recognize')
            options = kwargs['json']['config']
            self.assertEqual((options['languageCodes'], options['model']), (['ja-JP'], 'chirp_3'))
            phrases = options['adaptation']['phraseSets'][0]['inlinePhraseSet']['phrases']
            self.assertIn({'value': 'Judgment Transfer'}, phrases)
            self.assertNotIn({'value': "Sam's receipt"}, phrases)
            response.json.return_value = {}
            with self.assertRaises(JTError) as error:
                recognize(b'pcm', 'en')
            self.assertEqual(error.exception.status, 422)
            english = client.post.call_args.kwargs['json']['config']
            self.assertEqual(english['languageCodes'], ['en-US'])
            self.assertIn({'value': "Sam's receipt"}, english['adaptation']['phraseSets'][0]['inlinePhraseSet']['phrases'])
