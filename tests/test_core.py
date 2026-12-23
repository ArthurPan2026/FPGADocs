import unittest, tempfile, json
from pathlib import Path
from unittest.mock import patch
from fpgadocs import build, expand, render
from fpgadocs.vivado import extract

class Contract(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.config=self.root/"manual.toml"
        self.config.write_text('''project="Demo"
version="1"
languages=["en","zh-CN"]
[[books]]
source="page.md"
lang="en"
code="REF"
title="Guide"
revision="A"
''')
        (self.root/"page.md").write_text("# First\n\n## Second\n\nUser text #panic()")
    def test_build_and_cache(self):
        out=self.root/"out"
        first=build(self.config,out)
        with patch("typst.compile",side_effect=AssertionError):
            self.assertEqual(first,build(self.config,out))
        next(out.glob("*.pdf")).write_bytes(b"bad")
        self.assertEqual(first,build(self.config,out))
    def test_gate(self):
        with self.assertRaisesRegex(ValueError,"pending"):
            build(self.config,self.root,True)
        self.config.write_text("approved=true\npending=[]\n"+self.config.read_text())
        with self.assertRaisesRegex(ValueError,"Edition"):
            build(self.config,self.root,True)
    def test_figure_refresh(self):
        svg=self.root/"asset.svg"
        (self.root/"page.md").write_text("# First\n\n::figure asset.svg | Signal flow")
        def render_color(color):
            svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="3"><rect width="10" height="3" fill="{color}"/></svg>')
            return next(iter(build(self.config,self.root/"out").values()))["sha256"]
        self.assertNotEqual(render_color("red"),render_color("blue"))
    def test_source(self):
        (self.root/"v2.md").write_text("## A\n{{x.n}}\n## B\nskip")
        self.assertEqual(expand("::include v2.md | A",self.root,{},{"x":{"n":2}}),"2")
        with self.assertRaises(ValueError):
            expand("::include v2.md | C",self.root,{}, {})
        with self.assertRaises(ValueError):
            expand("@@v2:2",self.root,{}, {})
        with self.assertRaises(KeyError):
            expand("{{data}}",self.root,{}, {})
    def test_outside(self):
        with self.assertRaises(ValueError):
            expand("::include ../page.md | A",self.root,{}, {})
    def test_table(self):
        (self.root/"m.csv").write_text("a,b\n1,2")
        self.assertIn("#matrix(2",render(expand("::csv m.csv",self.root,{},{}),self.root,{}))
    def test_timing(self):
        rpt=self.root/"timing.rpt"
        rpt.write_text(" WNS(ns)  WHS(ns) WPWS(ns) \n ----- ----\n 0.50 0 0 1 0.2 0 0 1 -0.320 -2.880 9 40661\n")
        self.assertEqual(extract(rpt)["fail"],9)
        self.assertEqual(extract(rpt)["wpws"],-0.32)
