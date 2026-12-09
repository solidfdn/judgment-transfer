"""Open the Japanese travel procedure in JT's ordinary, owner-scoped workflow."""
import fcntl
import io
import json
from zipfile import ZIP_DEFLATED, ZipFile

from flask import g, request, send_file, url_for

from core.models import JTError
from domestic_expense import FIXTURE, original_bytes
from domestic_statement import SOURCE as ADDITIONAL_STATEMENT
from service import ident


def register_workspace_routes(app, service, mutation):
    @app.get('/demo/domestic-expense/materials.zip')
    def domestic_expense_materials():
        kit = json.loads(FIXTURE.read_text(encoding='utf-8'))
        buf = io.BytesIO()
        with ZipFile(buf, 'w', compression=ZIP_DEFLATED) as archive:
            for folder, doc in [('01_元の手順', kit['policy']), ('02_担当者の補足', kit['supplement'])]:
                archive.writestr(f"{folder}/{doc['title']}.txt", original_bytes(doc))
            for case in kit['cases']:
                for doc in case['documents']:
                    archive.writestr(f"03_案件原本/{case['id']}/{doc['title']}.txt", original_bytes(doc))
            archive.writestr("04_追加提出/JP-003/追加提出のカード決済明細.txt", ADDITIONAL_STATEMENT.read_bytes())
        buf.seek(0)
        return send_file(buf, mimetype='application/zip', as_attachment=True,
                         download_name='JT_国内出張精算_演習原本.zip', max_age=0)

    @app.post('/api/v1/demo/domestic-expense/workspace')
    @mutation
    def domestic_expense_workspace():
        if request.get_json(silent=True) != {}:
            raise JTError('INVALID_INPUT', '原本を開くには、空のオブジェクトを送信してください。')
        ctx = {**g.ctx, 'operation': 'domestic-expense-native-workspace-v1'}
        wid = ident('ws', ctx)
        key = ('domestic_demo_workspaces', wid)
        # Serialize just the first import across WSGI workers. Ordinary source edits
        # and the slower review/model job run outside this lock.
        with (service.repo.directory / 'domestic-demo-import.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not service.repo.get(*key):
                kit = json.loads(FIXTURE.read_text(encoding='utf-8'))
                doc = kit['policy']
                service.create_workspace({'goal': kit['title'] + 'の書類を確認し、次の担当へ引き継ぐ',
                                          'approval_process': 'review_then_approve'}, ctx)
                sid = 'src_domestic_expense_policy'
                if not service.repo.get('sources', wid + '-' + sid):
                    service.add_source(wid, doc['title'] + '.txt', original_bytes(doc),
                                       'text/plain', ctx, source_id=sid)
                service.repo.put(*key, {'workspace_id': wid})
        service.workspace(wid, ctx)
        return {'workspace_id': wid, 'url': url_for('home', lang='ja', review_workspace=wid,
                                                    _anchor='workbench')}
