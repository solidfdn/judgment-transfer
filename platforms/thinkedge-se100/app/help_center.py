"""Public guides and downloads built from sample files shipped with JT."""
import io
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from flask import abort, jsonify, render_template, request, send_file, url_for


CONTENT = json.loads((Path(__file__).parent / 'help_content.json').read_text(encoding='utf-8'))
LANGUAGES = {'ja': 'ja', 'en': 'en'}
WORKSPACE = 'https://judgment-transfer-unql76xapq-an.a.run.app/'


def register(app, *, on_device=False, version=None, voice=None):
    if on_device:
        import help_se100
    template = 'jt_se100_help.html' if on_device else 'jt_help.html'
    def language():
        return LANGUAGES.get(request.args.get('lang'), 'en')

    def archive_name(kit, lang):
        if version:
            return f'JT_SE100_Starter_{kit}_{lang}_v{version}.zip'
        return CONTENT[lang]['kits'][kit]['download']

    def context(lang):
        return {'lang': lang, **CONTENT[lang], 'workspace': url_for('home', lang=lang) + '#workbench',
                'kit_archive_name': archive_name, 'on_device': on_device,
                'local_voice': bool(voice and voice.ready)}

    def starter(kit):
        data = context(language())
        if kit not in data['kits']:
            abort(404)
        return data, data['kits'][kit]

    @app.get('/help/')
    @app.get('/help/<topic>')
    def help_center(topic='home'):
        lang = language()
        data = context(lang)
        if on_device and topic == 'questions':
            selected = request.args.get('group')
            if selected is not None and selected not in help_se100.GROUPS:
                abort(404)
            groups = {key: {'title': entry[lang], 'ids': entry['ids']}
                      for key, entry in help_se100.GROUPS.items()}
            questions = [(key, help_se100.ENTRIES[key][lang][0]) for key in groups[selected]['ids']] if selected else []
            return render_template(template, **data, topic=topic, groups=groups,
                                   selected_group=selected, questions=questions)
        if topic not in ('home', 'starter-kits') and topic not in data['topics']:
            abort(404)
        if on_device and topic == 'home' and 'case' not in request.args:
            identifier = request.args.get('answer')
            if identifier in help_se100.ENTRIES:
                data['initial_answer'] = help_se100.answer(identifier, data)
        return render_template(template, **data, topic=topic)

    if on_device:
        @app.get('/api/v1/help/answer')
        def help_answer():
            ids = request.args.getlist('id')
            queries = request.args.getlist('q')
            if len(ids) + len(queries) != 1 or (ids and ids[0] not in help_se100.ENTRIES):
                return jsonify(error='Provide one question or valid topic ID.'), 400
            query = (ids or queries)[0].strip()
            if not 1 <= len(query) <= 500:
                return jsonify(error='A help question must contain 1 to 500 characters.'), 400
            return jsonify(help_se100.answer(query, context(language())))

        @app.get('/api/v1/help/scenarios')
        def help_scenarios():
            lang = language()
            if len(request.args) > 4 or any(len(values) != 1 for _, values in request.args.lists()):
                return jsonify(error='Invalid scenario parameters.'), 400
            params = {key: value for key, value in request.args.items() if key != 'lang'}
            if not params:
                return jsonify(help_se100.scenario_catalog(lang))
            try:
                return jsonify(help_se100.scenario(params, lang))
            except ValueError:
                return jsonify(error='Choose an available scenario and one option for each field.'), 400

        @app.get('/help/sources/<identifier>')
        def help_source(identifier):
            lang = language()
            source = help_se100.source_views(context(lang)).get(identifier)
            if source is None:
                abort(404)
            query = {'lang': lang}
            case = request.args.get('case', '')
            answer = request.args.get('answer', '')
            if answer in help_se100.ENTRIES:
                query.update(answer=answer, _anchor='ask-jt')
            elif case.startswith('EXP-') and case[4:].isdigit() and len(case) == 7:
                query.update(case=case, _anchor='what-if')
            else:
                query.update(topic=source['page'], _anchor=source['section'])
            return render_template('jt_help_source.html', lang=lang, data=source,
                back=url_for('help_center', **query), is_case='case' in query,
                has_origin='case' in query or 'answer' in query)

    @app.get('/help/starter-kits/<kit>')
    def help_kit(kit):
        data, item = starter(kit)
        return render_template(template, **data, topic='starter-kits', kit=kit, item=item)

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
