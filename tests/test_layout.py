import unittest
import dockless as m

class LayoutTests(unittest.TestCase):
    def test_collapse_only_when_expected_tile_is_large(self):
        row={"state":{"type":"tiling"},"displayState":"shown","width":1420,"height":1267,"activeDrag":None}
        self.assertTrue(m.collapsed_tile([0,0,289,271],row))
        self.assertFalse(m.collapsed_tile([0,0,1420,1267],row))
        self.assertFalse(m.collapsed_tile([0,0,289,271],dict(row,state={"type":"floating"})))
        self.assertFalse(m.collapsed_tile([0,0,289,271],dict(row,width=300,height=300)))
        self.assertFalse(m.collapsed_tile([0,0,289,271],dict(row,displayState="hidden")))
        self.assertFalse(m.collapsed_tile([0,0,289,271],dict(row,activeDrag=True)))
    def test_safe_titles(self):
        self.assertTrue(m.allowed_title("Mix: Dockless Test","Mix",True))
        self.assertFalse(m.allowed_title("Mix: Other project","Mix",True))
        self.assertTrue(m.allowed_title("Mix: Other project","Mix",False))
        self.assertFalse(m.allowed_title("Edit: Other project","Mix",False))
