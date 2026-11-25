import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('check',ROOT/'scripts/check.py');check=importlib.util.module_from_spec(spec);spec.loader.exec_module(check)
spec=importlib.util.spec_from_file_location('sync',ROOT/'scripts/sync_docs.py');sync=importlib.util.module_from_spec(spec);spec.loader.exec_module(sync)

class SiteTests(unittest.TestCase):
    def test_checker_rejects_missing_routes_and_fragments(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            root.joinpath('index.html').write_text('<html lang="zh-CN"><head><link rel="canonical" href="https://orchpact.github.io/"></head><body><h1>Test</h1><a href="/missing/">missing</a><a href="#absent">anchor</a></body></html>')
            errors,_=check.validate(root)
            self.assertTrue(any('missing /missing/' in e for e in errors))
            self.assertTrue(any('missing anchor #absent' in e for e in errors))

    def test_sync_paths_cannot_escape_or_follow_symlinks(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for path in ('../outside.md','/outside.md'):
                with self.assertRaises(ValueError):sync.safe_path(root,path)
            root.joinpath('linked.md').symlink_to('/tmp')
            with self.assertRaises(ValueError):sync.safe_path(root,'linked.md')

    def test_complete_built_site_passes(self):
        errors,counts=check.validate(ROOT/'dist')
        self.assertEqual(errors,[])
        self.assertGreaterEqual(counts['html_pages'],19)

    def test_moved_manuals_are_edited_here_and_linked_from_upstream_snapshots(self):
        manual=(ROOT/'dist/docs/workflows/index.html').read_text()
        self.assertIn('orchpact.github.io/edit/main/content/reference/workflows.md',manual)
        self.assertNotIn('orchpact/edit/main/docs/WORKFLOWS.md',manual)
        contracts=(ROOT/'dist/docs/contracts/index.html').read_text()
        self.assertIn('<a href="/docs/workflows/">工作流协议</a>',contracts)

    def test_mermaid_pages_load_local_renderer_and_preserve_source(self):
        for slug in ('architecture', 'execution'):
            html=(ROOT/'dist/docs'/slug/'index.html').read_text()
            self.assertIn('class="language-mermaid"',html)
            scripts=('/assets/docs.js','/assets/vendor/mermaid/mermaid.min.js','/assets/diagrams.js')
            self.assertEqual([html.index('src="'+url+'"') for url in scripts],sorted(html.index('src="'+url+'"') for url in scripts))
            for url in scripts:self.assertIn('src="'+url+'" defer',html)
        for path in ('index.html','docs/index.html'):
            self.assertNotIn('/assets/vendor/mermaid/',(ROOT/'dist'/path).read_text())

if __name__=='__main__':unittest.main()
