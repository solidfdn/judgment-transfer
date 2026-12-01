"""Public guides and downloads built from sample files shipped with JT."""
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from flask import abort, render_template, request, send_file, url_for


CONTENT = json.loads((Path(__file__).parent / 'help_content.json').read_text(encoding='utf-8'))
LANGUAGES = {'ja': 'ja', 'en': 'en'}
WORKSPACE = 'https://judgment-transfer-unql76xapq-an.a.run.app/'


def register(app, *, on_device=False, version=None):
    def language():
        return LANGUAGES.get(request.args.get('lang'), 'en')

    def archive_name(kit, lang):
        if version:
            return f'JT_SE100_Starter_{kit}_{lang}_v{version}.zip'
        return CONTENT[lang]['kits'][kit]['download']

    def context(lang):
        return {'lang': lang, **CONTENT[lang], 'workspace': url_for('home', lang=lang) + '#workbench',
                'kit_archive_name': archive_name, 'on_device': on_device}

    def starter(kit):
        data = context(language())
        if kit not in data['kits']:
            abort(404)
        return data, data['kits'][kit]

    @app.get('/help/')
    @app.get('/help/<topic>')
    def help_center(topic='home'):
        data = context(language())
        if topic not in ('home', 'starter-kits') and topic not in data['topics']:
            abort(404)
        return render_template('jt_help.html', **data, topic=topic)

    @app.get('/help/starter-kits/<kit>')
    def help_kit(kit):
        data, item = starter(kit)
        return render_template('jt_help.html', **data, topic='starter-kits', kit=kit, item=item)

    def attachment(raw, name, mimetype):
        return send_file(io.BytesIO(raw), mimetype=mimetype, as_attachment=True, download_name=name)

    @app.get('/help/starter-kits/<kit>/files/<key>')
    def help_kit_file(kit, key):
        _, item = starter(kit)
        document = item['documents'].get(key)
        if document is None:
            abort(404)
        return attachment(document['text'].encode('utf-8'), document['filename'], 'text/plain')

    @app.get('/help/starter-kits/<kit>/download')
    def help_kit_download(kit):
        data, item = starter(kit)
        ja = data['lang'] == 'ja'
        guide = '00_はじめに.html' if ja else '00_Start_Here.html'
        cases = '04_初めて試す案件.html' if ja else '04_New_Cases.html'
        answers = '05_想定判断.html' if ja else '05_Expected_Decisions.html'
        entries = {}
        for document in item['documents'].values():
            entries[document['folder'] + '/' + document['filename']] = document['text']
        if on_device:
            data['workspace'] = url_for('home', lang=data['lang'], _external=True) + '#workbench'
        else:
            data['workspace'] = WORKSPACE + '?lang=' + data['lang'] + '#workbench'
        entries[guide] = render_template('jt_kit_offline.html', **data, item=item,
                                         view='guide', guide=guide, cases=cases, answers=answers)
        entries[cases] = render_template('jt_kit_offline.html', **data, item=item,
                                         view='cases', guide=guide, cases=cases, answers=answers)
        entries[answers] = render_template('jt_kit_offline.html', **data, item=item,
                                           view='answers', guide=guide, cases=cases, answers=answers)
        buffer = io.BytesIO()
        with ZipFile(buffer, 'w', compression=ZIP_DEFLATED) as archive:
            for name, body in sorted(entries.items()):
                entry = ZipInfo(name)
                entry.compress_type = ZIP_DEFLATED
                archive.writestr(entry, body.encode('utf-8'))
        return attachment(buffer.getvalue(), archive_name(kit, data['lang']), 'application/zip')
