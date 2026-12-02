"""Public guides and downloads built from sample files shipped with JT."""
import io
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from flask import abort, jsonify, render_template, request, send_file, url_for
from help_sources import ROOT, STORE, attach_case_sources, passages, render_passage
from help_topic_groups import SECTIONS, section_ids


CONTENT = json.loads((Path(__file__).parent / 'help_content.json').read_text(encoding='utf-8'))
LANGUAGES = {'ja': 'ja', 'en': 'en'}
ANSWER_ID = re.compile(r'[QGEK][0-9]{2,3}')
WORKSPACE = 'https://judgment-transfer-unql76xapq-an.a.run.app/'


def register(app):
    def language():
        return LANGUAGES.get(request.args.get('lang'), 'en')

    def context(lang):
        return {'lang': lang, **CONTENT[lang], 'workspace': url_for('home', lang=lang) + '#workbench'}

    def starter(kit):
        data = context(language())
        if kit not in data['kits']:
            abort(404)
        return data, data['kits'][kit]

    @app.get('/help/')
    @app.get('/help/<topic>')
    def help_center(topic='home'):
        data = context(language())
        if topic == 'questions':
            groups = {key: {'title': ja if data['lang'] == 'ja' else en,
                            'ids': tuple(section_ids(ranges))}
                      for key, en, ja, ranges in SECTIONS}
            selected = request.args.get('group')
            if selected == 'jury':
                selected = 'basics'
            if selected is not None and selected not in groups:
                abort(404)
            questions = []
            if selected:
                from help_answers import answer

                for key in groups[selected]['ids']:
                    match, = answer(key, data['lang'])['matches']
                    questions.append((key, match['question']))
            return render_template('jt_help.html', **data, topic=topic, groups=groups,
                                   selected_group=selected, questions=questions)
        if topic not in ('home', 'starter-kits') and topic not in data['topics']:
            abort(404)
        # A shared, published answer is readable on the first page load.
        identifiers = request.args.getlist('answer')
        if topic == 'home' and 'case' not in request.args and len(identifiers) == 1 and ANSWER_ID.fullmatch(identifiers[0]):
            from help_answers import answer

            initial = answer(identifiers[0], data['lang'])
            if initial['status'] == 'answered' and initial['matches'][0]['id'] == identifiers[0]:
                data['initial_answer'] = {**initial, 'lang': data['lang']}
        return render_template('jt_help.html', **data, topic=topic)

    @app.get('/help/sources/<identifier>')
    def help_source(identifier):
        source = passages().get(identifier)
        if source is None:
            abort(404)
        if 'asset' in source or 'receipt' in source:
            path = (STORE / source['asset'] if 'asset' in source else
                    ROOT / 'web' / 'samples' / 'receipts' / source['receipt'])
            return send_file(path, as_attachment=False)
        lang = language()
        args = {'lang': lang}
        for name, pattern, anchor in (('answer', ANSWER_ID, 'ask-jt'),
                                      ('case', re.compile(r'(?:INV|SUP|EXP|FIL)-[0-9]{3,4}'), 'what-if')):
            value = request.args.get(name, '')
            if pattern.fullmatch(value):
                args.update({name: value, '_anchor': anchor})
                break
        return render_template('jt_help_source.html', lang=lang, data=render_passage(source, lang),
                               back=url_for('help_center', **args), is_case='case' in args,
                               has_origin='answer' in args or 'case' in args)

    @app.get('/api/v1/help/answer')
    def help_answer():
        from help_answers import answer

        questions = request.args.getlist('q')
        identifiers = request.args.getlist('id')
        if len(questions) + len(identifiers) != 1:
            return jsonify(error='Provide one question or one topic ID.'), 400
        if identifiers and not ANSWER_ID.fullmatch(identifiers[0]):
            return jsonify(error='Invalid help topic ID.'), 400
        question = (questions or identifiers)[0].strip()
        if not question or len(question) > 500:
            return jsonify(error='A help question must contain 1 to 500 characters.'), 400
        return jsonify(answer(question, language()))

    @app.get('/api/v1/help/scenarios')
    def help_scenarios():
        from help_cases import catalog, scenario, scenario_by_id
        from help_file_scenarios import FAMILY, file_by_id, file_catalog, file_scenario

        lang = language()
        params = request.args
        if len(params) > 12 or any(len(params.getlist(key)) != 1 for key in params):
            return jsonify(error='Invalid scenario parameters.'), 400
        selected = {k: v for k, v in params.items() if k != 'lang'}
        if not selected:
            data = catalog(lang)
            extra = file_catalog(lang)
            return jsonify({**data, 'families': [*data['families'], extra],
                            'count': data['count'] + extra['count']})
        try:
            if set(selected) == {'id'}:
                identifier = selected['id']
                lookup = file_by_id if identifier.startswith('FIL-') else scenario_by_id
                return jsonify(attach_case_sources(lookup(identifier, lang), lang))
            family = selected.pop('family', None)
            if not family or 'id' in selected:
                raise ValueError('Choose one family or one scenario ID.')
            if family == FAMILY:
                return jsonify(attach_case_sources(file_scenario(selected, lang), lang))
            return jsonify(attach_case_sources(scenario(family, selected, lang), lang))
        except ValueError:
            return jsonify(error='Choose an available scenario and one option for each field.'), 400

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
        return attachment(buffer.getvalue(), item['download'], 'application/zip')
