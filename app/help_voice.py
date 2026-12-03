"""Translate a short browser recording into an editable Ask JT draft."""
import array
import base64
import datetime as dt
import math
import os
import re
import subprocess

from flask import g, jsonify, request

import config
from core.models import JTError, digest

LOCALES = {'en': 'en-US', 'ja': 'ja-JP'}
DEMUXERS = {
    'audio/webm': 'matroska', 'video/webm': 'matroska',
    'audio/mp4': 'mov', 'video/mp4': 'mov', 'audio/ogg': 'ogg', 'audio/wav': 'wav',
}
MAX_BODY = 3 * 1024 * 1024
SAMPLE_RATE = 16000
BYTES_PER_SECOND = SAMPLE_RATE * 2
# The browser stops at 45 seconds. Allow one second for the encoder's final packet.
MAX_SECONDS = 46
DAILY_SECONDS = 3600
SESSION_DAILY_CALLS = 60
USD_PER_MINUTE = 0.016  # Speech-to-Text V2 Standard, mono, billed per second.


def decode_audio(data, mime):
    """Decode locally to bounded mono PCM. The output length determines billable time."""
    demuxer = DEMUXERS.get(mime)
    if not demuxer:
        raise JTError('VOICE_FORMAT', 'Choose a supported microphone format.', 415)
    if len(data) > MAX_BODY:
        raise JTError('VOICE_TOO_LARGE', 'Record a shorter question.', 413)
    if not data:
        raise JTError('VOICE_EMPTY', 'No audio was recorded.', 422)
    command = [
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-xerror',
        '-max_alloc', '16777216', '-protocol_whitelist', 'pipe',
        '-threads', '1', '-codec_whitelist', 'opus,aac,vorbis,pcm_s16le,pcm_f32le',
        '-f', demuxer, '-i', 'pipe:0', '-map', '0:a:0', '-vn', '-sn', '-dn',
        '-t', str(MAX_SECONDS + 1), '-ac', '1', '-ar', str(SAMPLE_RATE),
        '-c:a', 'pcm_s16le', '-f', 's16le', 'pipe:1',
    ]
    try:
        decoded = subprocess.run(command, input=data, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, timeout=6, check=False)
    except subprocess.TimeoutExpired:
        raise JTError('VOICE_INVALID', 'The recording could not be read.', 422) from None
    if decoded.returncode or not decoded.stdout:
        raise JTError('VOICE_INVALID', 'The recording could not be read.', 422)
    pcm = decoded.stdout
    if len(pcm) > MAX_SECONDS * BYTES_PER_SECOND:
        raise JTError('VOICE_TOO_LONG', 'Record a question of up to 45 seconds.', 413)
    # Avoid billing for digital silence, including tiny encoder noise on a muted microphone.
    samples = array.array('h', pcm)
    if max(samples) < 16 and min(samples) > -16:
        raise JTError('VOICE_EMPTY', 'No speech was heard.', 422)
    return pcm


def reserve(repo, owner, operation, seconds):
    """Reserve before contacting Speech, including on simultaneous Cloud Run instances."""
    now = dt.datetime.now(dt.timezone.utc)
    day = now.date().isoformat()
    minute = int(now.timestamp()) // 60
    global_key = ('voice', 'global')
    owner_key = ('voice', digest(owner)[:40])
    budget_key = ('budget', 'global')
    amount = seconds * USD_PER_MINUTE / 60
    operation_hash = digest(operation)

    def update(values):
        total = values[global_key] or {}
        account = values[owner_key] or {}
        if total.get('day') != day:
            total = {'day': day, 'seconds': 0}
        if account.get('day') != day:
            account = {'day': day, 'operations': [], 'minute': minute, 'count': 0}
        if account['minute'] != minute:
            account.update(minute=minute, count=0)
        if operation_hash in account['operations']:
            raise JTError('VOICE_DUPLICATE', 'This recording has already been submitted.', 409)
        budget = values[budget_key] or {'spent_usd': 0, 'day': day, 'decisions': 0, 'calls': 0}
        if (len(account['operations']) >= SESSION_DAILY_CALLS or account['count'] >= 6
                or total['seconds'] + seconds > DAILY_SECONDS
                or budget['spent_usd'] + amount > config.MAX_COST):
            raise JTError('VOICE_LIMIT', 'The voice input allowance has been reached.', 429)
        total['seconds'] += seconds
        account['operations'].append(operation_hash)
        account['count'] += 1
        budget['spent_usd'] += amount
        values[global_key], values[owner_key], values[budget_key] = total, account, budget

    repo.atomic([global_key, owner_key, budget_key], update)


def recognize(pcm, lang):
    # The existing container already includes google-auth and requests. ADC uses
    # the Cloud Run service identity without API keys or browser credentials.
    import google.auth
    from google.auth.exceptions import GoogleAuthError
    from google.auth.transport.requests import AuthorizedSession
    from requests import RequestException

    location = os.getenv('JT_SPEECH_LOCATION', 'us')
    if not re.fullmatch(r'[a-z][a-z0-9-]{0,40}', location) or location == 'global':
        raise JTError('VOICE_UNAVAILABLE', 'Voice input is temporarily unavailable.', 503)
    endpoint = (f'https://{location}-speech.googleapis.com/v2/projects/{config.PROJECT}'
                f'/locations/{location}/recognizers/_:recognize')
    phrases = ['Judgment Transfer', 'Ask JT', 'Gemini', 'SOLIFAN']
    if lang == 'en':
        phrases.extend(['Sam', 'Sam Rivera', "Sam's receipt"])
    payload = {
        'config': {
            'model': 'chirp_3', 'languageCodes': [LOCALES[lang]],
            'explicitDecodingConfig': {'encoding': 'LINEAR16', 'sampleRateHertz': SAMPLE_RATE,
                                       'audioChannelCount': 1},
            'features': {'enableAutomaticPunctuation': True},
            'adaptation': {'phraseSets': [{'inlinePhraseSet': {
                'phrases': [{'value': phrase} for phrase in phrases]}}]},
        },
        'content': base64.b64encode(pcm).decode('ascii'),
    }
    try:
        credentials, _ = google.auth.default(scopes=['https://www.googleapis.com/auth/cloud-platform'])
        with AuthorizedSession(credentials, max_refresh_attempts=0) as client:
            response = client.post(endpoint, json=payload, timeout=(5, 35), allow_redirects=False)
    except (GoogleAuthError, RequestException):
        raise JTError('VOICE_UNAVAILABLE', 'Voice input is temporarily unavailable.', 503) from None
    if response.status_code == 429:
        raise JTError('VOICE_LIMIT', 'The speech service is busy. Try again later.', 429)
    if response.status_code != 200:
        raise JTError('VOICE_UNAVAILABLE', 'Voice input is temporarily unavailable.', 503)
    parts = []
    for result in response.json().get('results', []):
        alternatives = result.get('alternatives', [])
        if alternatives and alternatives[0].get('transcript', '').strip():
            parts.append(alternatives[0]['transcript'].strip())
    text = ('' if lang == 'ja' else ' ').join(parts)
    if not text:
        raise JTError('VOICE_EMPTY', 'No speech was heard.', 422)
    return text


def register(app, repo):
    enabled = (os.getenv('JT_ASK_VOICE_ENABLED') == '1' and config.MODE == 'LIVE'
               and bool(config.PROJECT))
    app.jinja_env.globals['ask_voice_enabled'] = enabled

    @app.post('/api/v1/help/transcribe')
    def help_transcribe():
        if not enabled:
            raise JTError('VOICE_DISABLED', 'Voice input is unavailable.', 503)
        if request.headers.get('Origin', '').rstrip('/') != request.host_url.rstrip('/'):
            raise JTError('ORIGIN_MISMATCH', 'Voice input must originate on this site.', 403)
        languages = request.args.getlist('lang')
        if len(languages) != 1 or languages[0] not in LOCALES:
            raise JTError('VOICE_LANGUAGE', 'Select English or Japanese.', 400)
        if request.mimetype not in DEMUXERS:
            raise JTError('VOICE_FORMAT', 'Choose a supported microphone format.', 415)
        if request.content_length is not None and request.content_length > MAX_BODY:
            raise JTError('VOICE_TOO_LARGE', 'Record a shorter question.', 413)
        data = request.stream.read(MAX_BODY + 1)
        pcm = decode_audio(data, request.mimetype)
        seconds = math.ceil(len(pcm) / BYTES_PER_SECOND)
        reserve(repo, g.ctx['owner'], g.ctx['operation'], seconds)
        return jsonify(text=recognize(pcm, languages[0]))
