import io, json, unittest, zipfile
from xml.etree import ElementTree as ET
import fidel

class FidelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = fidel.board(['ሀ', 'ለ', 'መ', 'በ'])
        cls.meshes = fidel.meshes(cls.board)

    def test_bodies_are_closed_and_match_outlines(self):
        rep = fidel.check(self.board, self.meshes)
        self.assertEqual(set(rep), set(fidel.BODIES))
        for name, r in rep.items():
            self.assertTrue(r['closed_edges'] and r['consistent_orientation'], name)
            self.assertLess(r['area_under_nozzle_pct'], 1.0, name)

    def test_bodies_do_not_overlap(self):
        b = self.board
        for a, c in [('letter', 'vowel'), ('letter', 'label'), ('vowel', 'label')]:
            self.assertLess(b[a].intersection(b[c]).area, 1e-6, (a, c))

    def test_fits_u1_plate(self):
        w, h = self.board['size_mm']
        self.assertLessEqual(max(w, h), 250)

    def test_3mf_assigns_four_toolheads(self):
        data = fidel.u1_3mf(self.meshes)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIsNone(z.testzip())
            cfg = ET.fromstring(z.read('Metadata/model_settings.config'))
            ext = [p.find("metadata[@key='extruder']").get('value') for p in cfg.iter('part')]
            self.assertEqual(ext, ['1', '2', '3', '4'])
            ids = sorted(p.get('id') for p in cfg.iter('part'))
            model = ET.fromstring(z.read('3D/3dmodel.model'))
            ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
            comps = sorted(c.get('objectid') for c in model.findall('.//m:component', ns))
            self.assertEqual(ids, comps)

    def test_every_cell_has_a_mark_or_an_order_key(self):
        cells = self.board['cells']
        self.assertEqual(len(cells), 28)
        self.assertTrue(any(c['clean'] for c in cells))
        self.assertTrue(all(c['clean'] or c['reason'] for c in cells))

    def test_known_clean_and_reshaped_forms(self):
        font = fidel.Font(fidel._first(fidel.ETHIOPIC_CANDIDATES, 'Noto Sans Ethiopic'))
        scale = 22.0 / font.upm * 1.4
        self.assertTrue(fidel.split_vowel(font, 'ለ', 'ሉ', 2, scale).clean)   # lu adds a stroke
        self.assertFalse(fidel.split_vowel(font, 'ለ', 'ላ', 4, scale).clean)  # la reshapes the leg

    def test_invalid_rows(self):
        for rows in ([], ['A'], ['ሀ'] * 6):
            with self.assertRaises(ValueError):
                fidel.board(rows)

if __name__ == '__main__':
    unittest.main()
