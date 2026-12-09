"""Short browser dictation on the SE100. The audio is consumed in memory."""
from pathlib import Path
import io
import sys
from threading import Lock
import wave

from flask import jsonify, request
from core.models import JTError

SAMPLE_RATE = 16000
MAX_SECONDS = 45
MAX_BYTES = 44 + 2 * SAMPLE_RATE * MAX_SECONDS
MODEL_NAME = 'ggml-base.bin'


def read_pcm(raw):
    if len(raw) > MAX_BYTES:
        raise JTError('VOICE_TOO_LONG', 'Record up to 45 seconds at a time.', 413)
    try:
        with wave.open(io.BytesIO(raw), 'rb') as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, SAMPLE_RATE):
                raise ValueError('Invalid PCM layout')
            audio_bytes = audio.readframes(audio.getnframes())
            if len(audio_bytes) != 2 * audio.getnframes():
                raise ValueError('Incomplete recording')
    except (EOFError, ValueError, OverflowError, wave.Error):
        raise JTError('VOICE_FORMAT', 'The recording could not be read.', 422) from None
    import numpy as np
    samples = np.frombuffer(audio_bytes, dtype='<i2').astype(np.float32) / 32768.0
    if len(samples) < SAMPLE_RATE // 4 or np.max(np.abs(samples)) < 0.001:
        raise JTError('VOICE_EMPTY', 'No speech was heard.', 422)
    return samples


class LocalVoice:
    def __init__(self):
        self.root = Path(__file__).resolve().parents[1] / 'voice'
        self.model = self.root / MODEL_NAME
        self.library = self.root / 'python'
        self.engine = None
        self.lock = Lock()

    @property
    def ready(self):
        try:
            return self.model.stat().st_size == 147951465 and (self.library / 'pywhispercpp/model.py').is_file()
        except OSError:
            return False

    def transcribe(self, samples, language):
        if not self.lock.acquire(blocking=False):
            raise JTError('VOICE_BUSY', 'Another recording is being transcribed. Try again in a moment.', 503, True)
        try:
            if self.engine is None:
                # The bundle contains the verified native runtime and a concrete model path.
                # No package installation or model fetch occurs when the service loads.
                directory = str(self.library)
                if directory not in sys.path:
                    sys.path.insert(0, directory)
                from pywhispercpp.model import Model

                self.engine = Model(str(self.model), n_threads=3, print_progress=False, print_realtime=False,
                                    print_timestamps=False, context_params={'use_gpu': False})
            parts = self.engine.transcribe(samples, language=language, translate=False, no_context=True)
        except (ImportError, OSError, ValueError, RuntimeError):
            self.engine = None
            raise JTError('VOICE_UNAVAILABLE', 'Local transcription is unavailable.', 503, True) from None
        finally:
            self.lock.release()
        text = ('' if language == 'ja' else ' ').join(part.text.strip() for part in parts).strip()
        if not text:
            raise JTError('VOICE_EMPTY', 'No speech was heard.', 422)
        return text


def register(app):
    voice = LocalVoice()

    @app.post('/api/v1/voice/transcribe')
    def transcribe_local():
        # The main app checks the session and CSRF before this handler.
        if request.headers.get('Origin', '') != request.host_url.rstrip('/'):
            raise JTError('ORIGIN_MISMATCH', 'Voice input must originate on this site.', 403)
        languages = request.args.getlist('lang')
        if len(languages) != 1 or languages[0] not in ('ja', 'en'):
            raise JTError('VOICE_LANGUAGE', 'Select English or Japanese.', 400)
        if request.mimetype != 'audio/wav':
            raise JTError('VOICE_FORMAT', 'Send mono PCM WAV at 16 kHz.', 415)
        if request.content_length is not None and request.content_length > MAX_BYTES:
            raise JTError('VOICE_TOO_LONG', 'Record up to 45 seconds at a time.', 413)
        if not voice.ready:
            raise JTError('VOICE_UNAVAILABLE', 'The local speech model is unavailable.', 503)
        samples = read_pcm(request.stream.read(MAX_BYTES + 1))
        return jsonify(text=voice.transcribe(samples, languages[0]))

    return voice
