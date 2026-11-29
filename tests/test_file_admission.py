import io
import tempfile
import unittest
import uuid

from PIL import Image
from pypdf import PdfWriter
from main import create_app
from storage.repository import Blobs, LocalRepository


class FileAdmission(unittest.TestCase):
    def test_invalid_materials_leave_workspace_recoverable(self):
        png = io.BytesIO()
        jpg = io.BytesIO()
        with Image.new('RGB', (80, 80), 'white') as image:
            image.save(png, 'PNG')
            image.save(jpg, 'JPEG')
        damaged = bytearray(png.getvalue())
        damaged[len(damaged)//2] ^= 1
        writer = PdfWriter()
        writer.add_blank_page(140, 160)
        pdf = io.BytesIO()
        writer.write(pdf)
        cases = [
            ('copy.png', bytes(damaged), 'image/png', 'unreadable'),
            ('copy.jpeg', jpg.getvalue()[:-30], 'image/jpeg', 'unreadable'),
            ('procedure.txt', b' \n \t', 'text/plain', 'blank_text'),
            ('scan.pdf', pdf.getvalue(), 'application/pdf', 'pdf_text'),
            ('procedure.txt', b'\xff\xfe\x00\x61', 'text/plain', 'text_encoding'),
        ]
        with tempfile.TemporaryDirectory() as root:
            client = create_app(repo=LocalRepository(root), blobs=Blobs(root), testing=True).test_client()
            csrf = client.get('/api/v1/session').json['csrf']
            def headers():
                return {'X-CSRF-Token': csrf, 'Idempotency-Key': uuid.uuid4().hex}
            wid = client.post('/api/v1/workspaces', json={'goal':'Verify materials'}, headers=headers()).json['workspace_id']
            def upload(name, data, mime):
                return client.post('/api/v1/sources', headers=headers(), data={
                    'workspace_id':wid, 'file':(io.BytesIO(data), name, mime)})
            for name, data, mime, issue in cases:
                with self.subTest(issue=issue, name=name):
                    response = upload(name, data, mime)
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.json['error']['file_issue'], issue)
            self.assertEqual(client.get('/api/v1/workspaces/'+wid).json['sources'], [])
            self.assertEqual(upload('correct.txt', b'Written procedure', 'text/plain').status_code, 200)
            self.assertEqual(len(client.get('/api/v1/workspaces/'+wid).json['sources']), 1)
