"""Prepare local OCR and time-aligned recording evidence from admitted media."""
import io
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from bisect import bisect_right
from functools import cached_property
from pathlib import Path
from threading import Lock

from PIL import Image, ImageOps

from core.models import JTError, digest


FRAME_INTERVAL = 3
PROBE_RATE = 4
PROBE_WIDTH, PROBE_HEIGHT = 320, 180
EXTRA_SCENE_FRAMES = 12
VISION_FRAMES = 3
MAX_CHARS = 11000
CJK_SPACE = re.compile(r'(?<=[\u3000-\u30ff\u3400-\u9fff]) +(?=[\u3000-\u30ff\u3400-\u9fff])')


def unavailable():
    return JTError('EDGE_MEDIA_UNAVAILABLE', 'SE100 media processing is unavailable. Check the local OCR and speech tools.', 503, True)


def unreadable():
    return JTError('EDGE_MEDIA_UNREADABLE', 'No usable text or timed speech could be read from this media.', 422)


def run(command, *, data=None, timeout=12):
    return subprocess.run(command, input=data, capture_output=True, check=True, timeout=timeout).stdout


def video_locator(start, end, duration):
    # Round outwards while keeping the stored locator inside the admitted duration.
    start = max(0, math.floor(start * 1000))
    end = min(math.ceil(end * 1000), math.floor(duration * 1000))
    if start < end:
        return f'seconds:{start / 1000:g}-{end / 1000:g}'
    return None


def recording_samples(path, duration):
    """Keep regular samples and add bounded OCR samples where the screen changes."""
    import numpy as np

    count = math.ceil(duration * PROBE_RATE)
    raw = run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:v:0',
               '-vf', f'fps={PROBE_RATE}:start_time=0:round=up,scale={PROBE_WIDTH}:{PROBE_HEIGHT}',
               '-frames:v', str(count), '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'], timeout=25)
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, PROBE_HEIGHT, PROBE_WIDTH, 3)
    cuts = {}
    for index in range(1, len(frames)):
        # A small dialog occupies only part of the screen. Measure local change
        # in 10-by-10 tiles so the rest of the frame cannot hide it.
        delta = np.abs(frames[index].astype(np.int16) - frames[index - 1])
        changed = (delta >= 20).any(axis=2)
        tiles = changed.reshape(PROBE_HEIGHT // 10, 10, PROBE_WIDTH // 10, 10)
        if tiles.sum(axis=(1, 3)).max() >= 16:
            cuts[index] = int(changed.sum())

    boundaries = sorted(cuts)
    stride = FRAME_INTERVAL * PROBE_RATE
    regular = list(range(0, count, stride))
    regular_set = set(regular)

    def end_of_view(index):
        next_cut = bisect_right(boundaries, index)
        return min(index + stride, boundaries[next_cut] if next_cut < len(boundaries) else count)

    # Prefer capturing a new screen that lasts less than a normal sample period.
    # A bounded number of additions keeps noisy or rapidly changing video usable.
    extra = sorted((index for index in boundaries if index not in regular_set),
                   key=lambda index: (end_of_view(index) - index < stride, cuts[index]), reverse=True)
    extra = extra[:EXTRA_SCENE_FRAMES]
    if extra:
        vision = {regular[0], extra[0], regular[-1]}
    else:
        vision = set(regular[::math.ceil(len(regular) / VISION_FRAMES)])
    return [(index / PROBE_RATE, min(duration, end_of_view(index) / PROBE_RATE), index in vision)
            for index in sorted(regular_set.union(extra))]


class LocalMedia:
    def __init__(self, model_directory=None):
        self.model_directory = Path(model_directory or os.environ.get(
            'JT_OV_WHISPER_DIR', Path.home() / 'jt-se100-models/whisper-small-int8-ov'))
        self.vision_directory = Path(os.environ.get(
            'JT_OV_VISION_DIR', Path.home() / 'jt-se100-models/qwen25-vl-media'))
        self.lock = Lock()
        self.pipeline = None
        self.vision = None

    @cached_property
    def image_ready(self):
        if not shutil.which('tesseract'):
            return False
        try:
            langs = set(run(['tesseract', '--list-langs'], timeout=4).decode().splitlines())
            return {'jpn', 'eng'} <= langs
        except (OSError, subprocess.SubprocessError, ValueError):
            return False

    @property
    def video_ready(self):
        return bool(self.image_ready and shutil.which('ffmpeg') and shutil.which('ffprobe') and
                    (self.model_directory / 'openvino_encoder_model.bin').is_file() and
                    (self.model_directory / 'openvino_decoder_model.bin').is_file())

    @property
    def vision_ready(self):
        return (self.vision_directory / 'openvino_language_model.bin').is_file()

    def ocr(self, data, *, page_layout=6):
        with Image.open(io.BytesIO(data)) as image, io.BytesIO() as normalized:
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.save(normalized, 'PNG')
            output = run(['tesseract', 'stdin', 'stdout', '-l', 'jpn+eng', '--psm', str(page_layout)],
                         data=normalized.getvalue(), timeout=12)
        lines = [CJK_SPACE.sub('', line.strip()) for line in output.decode('utf-8').splitlines()]
        return '\n'.join(line for line in lines if line)

    def describe(self, data):
        from openvino import Tensor
        from openvino_genai import VLMPipeline
        import numpy as np

        if self.vision is None:
            self.vision = VLMPipeline(str(self.vision_directory), 'CPU')
        with Image.open(io.BytesIO(data)) as image:
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((640, 480))
            pixels = Tensor(np.array(image, dtype=np.uint8))
        result = self.vision.generate(
            'Describe only visible facts in this image in up to two short sentences. '
            'Describe visible symbols, arrows, highlighted items and their positions. '
            'Do not infer an action, a workflow or anything outside the image.',
            images=[pixels], do_sample=False, max_new_tokens=72)
        return result.texts[0].strip()

    def speech_segments(self, path, duration):
        import numpy as np
        from openvino_genai import WhisperPipeline

        details = json.loads(run(['ffprobe', '-v', 'error', '-select_streams', 'a',
                                  '-show_entries', 'stream=index', '-of', 'json', str(path)]))
        if not details['streams']:
            return []
        pcm = run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:a:0',
                   '-ac', '1', '-ar', '16000', '-f', 'f32le', 'pipe:1'])
        if not pcm:
            return []
        if self.pipeline is None:
            self.pipeline = WhisperPipeline(str(self.model_directory), 'CPU')
        samples = np.frombuffer(pcm, dtype='<f4')
        if not len(samples) or float(np.max(np.abs(samples))) < 0.001:
            return []
        result = self.pipeline.generate(samples.tolist(), task='transcribe', return_timestamps=True)
        passages = []
        for chunk in result.chunks:
            text = chunk.text.strip()
            if (not text or not math.isfinite(chunk.start_ts) or not math.isfinite(chunk.end_ts)
                    or chunk.start_ts < 0 or chunk.end_ts <= chunk.start_ts):
                continue
            locator = video_locator(chunk.start_ts, chunk.end_ts, duration)
            if locator:
                passages.append((locator, text))
        return passages

    def recording(self, data, duration):
        passages = {}
        visual = {}
        with tempfile.TemporaryDirectory(prefix='jt-media-') as directory:
            path = Path(directory) / 'source.mp4'
            path.write_bytes(data)
            for locator, text in self.speech_segments(path, duration):
                passages.setdefault(locator, []).append(text)
            frame_text = {}
            seen_text = set()
            previous_visual = None
            for start, end, describe in recording_samples(path, duration):
                # Read inside the detected interval so a frame on the transition
                # itself does not hide text that has just appeared.
                moment = start + min(0.125, (end - start) / 2) if start else 0
                frame = run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{moment:.6f}', '-i', str(path),
                             '-map', '0:v:0', '-frames:v', '1', '-vf', 'scale=min(1920\\,iw):-2',
                             '-f', 'image2pipe', '-vcodec', 'png', 'pipe:1'])
                frame_hash = digest(frame)
                if frame_hash not in frame_text:
                    # Recordings often contain several text regions, such as a
                    # dialog over a main screen. Preserve block boundaries.
                    frame_text[frame_hash] = (self.ocr(frame, page_layout=3) or self.ocr(frame)) if frame else ''
                text = frame_text[frame_hash]
                locator = video_locator(start, end, duration)
                if locator and text and text not in seen_text:
                    passages.setdefault(locator, []).append(text)
                    seen_text.add(text)
                if locator and frame and describe and self.vision_ready and frame != previous_visual:
                    description = self.describe(frame)
                    if description:
                        visual[locator] = description
                    previous_visual = frame
        return {locator: '\n'.join(dict.fromkeys(parts)) for locator, parts in passages.items()}, visual

    def extract(self, data, metadata):
        video = metadata['mime'] == 'video/mp4'
        if not (self.video_ready if video else self.image_ready):
            raise unavailable()
        if not self.lock.acquire(blocking=False):
            raise JTError('EDGE_MEDIA_BUSY', 'SE100 is reading another image or recording. Retry this file.', 503, True)
        try:
            if video:
                passages, visual = self.recording(data, metadata['duration'])
            else:
                passages = {'image:1': self.ocr(data)}
                visual = {'image:1': self.describe(data)} if self.vision_ready else {}
        except (OSError, ValueError, KeyError, subprocess.SubprocessError, RuntimeError) as error:
            raise JTError('EDGE_MEDIA_UNREADABLE', 'SE100 could not read this media. Check the original and retry.', 422) from error
        finally:
            self.vision = None
            self.lock.release()
        passages = {locator: text for locator, text in passages.items() if text.strip()}
        visual = {locator: text for locator, text in visual.items() if text.strip()}
        if not passages and not visual:
            raise unreadable()
        if sum(map(len, passages.values())) + sum(map(len, visual.values())) > MAX_CHARS:
            raise JTError('INPUT_TOO_LARGE', 'The media contains too much text for one SE100 review. Select the relevant section.', 413)
        return {'passages': passages, 'visual': visual}


def read_media(source, blobs):
    packed = source.get('local_media')
    if not packed:
        return {'passages': {}, 'visual': {}}
    try:
        payload = blobs.get(packed['blob_id'])
        if digest(payload) != packed['digest']:
            raise ValueError('Stored media text changed')
        result = json.loads(payload)
        if result['source_version'] != source['version_hash']:
            raise ValueError('Stored media text is for a different source version')
        return result['media']
    except (OSError, ValueError, KeyError) as error:
        raise JTError('INVALID_EVIDENCE', 'The media evidence could not be verified.') from error
