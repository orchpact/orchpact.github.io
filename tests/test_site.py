import importlib.util
import json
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
        navigation = json.loads((ROOT / 'content/navigation.json').read_text())
        self.assertEqual(counts['html_pages'], len(navigation) + 2)
        self.assertEqual(
            {page['file'] for page in navigation},
            {path.relative_to(ROOT).as_posix() for path in (ROOT / 'content').rglob('*.md')},
        )

    def test_public_docs_use_unversioned_routes(self):
        dist = ROOT / 'dist'
        docs = dist / 'docs'
        self.assertEqual({path.relative_to(docs).as_posix() for path in docs.rglob('*.html')}, {
            'index.html', 'getting-started/index.html', 'architecture/index.html',
            'operations/index.html', 'api/index.html', 'orchflow/index.html', 'plugins/index.html',
            'roadmap/index.html', 'development/index.html',
            'tutorials/first-workflow/index.html', 'tutorials/resources/index.html',
            'tutorials/releases/index.html', 'tutorials/review/index.html',
        })
        self.assertFalse((dist / 'source-docs.json').exists())
        api = (docs / 'api/index.html').read_text()
        self.assertIn('orchpact.github.io/edit/main/content/reference/http-api.md', api)
        architecture = (docs / 'architecture/index.html').read_text()
        self.assertIn('orchpact.ir.v1', architecture)
        self.assertNotIn('CrewAI', architecture)
        for path in docs.rglob('*.html'):
            self.assertNotIn('Orchpact V1', path.read_text(), path)

    def test_homepage_uses_report_flow(self):
        dist = ROOT / 'dist'
        home = (dist / 'index.html').read_text()
        self.assertIn('动手改造报告助手', home)
        self.assertIn('/docs/operations/', home)
        self.assertIn('/docs/roadmap/', home)
        self.assertNotIn('/docs/v1/', home)
        for retired in ('equipment-handover', 'home.js', 'fulfillment-release.json', 'release-review.json'):
            self.assertFalse((dist / 'assets' / retired).exists(), retired)

    def test_only_docs_with_mermaid_diagrams_load_the_renderer(self):
        for path in (ROOT / 'dist/docs').rglob('*.html'):
            html = path.read_text()
            renderer = 'src="/assets/vendor/mermaid/mermaid.min.js" defer'
            script = 'src="/assets/diagrams.js" defer'
            contains_diagram = 'class="language-mermaid"' in html
            self.assertEqual(renderer in html, contains_diagram, path)
            self.assertEqual(script in html, contains_diagram, path)
            if contains_diagram:
                self.assertLess(html.index(renderer), html.index(script), path)

if __name__=='__main__':unittest.main()
