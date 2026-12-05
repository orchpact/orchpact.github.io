const test=require('node:test');const assert=require('node:assert/strict');const {rankDocuments}=require('../src/assets/docs.js');
const rows=[{title:'工作流与绑定',text:'定义引用、模型资源和空间安装。',url:'/docs/architecture/'},{title:'恢复与运维',text:'工作流数据库备份恢复。',url:'/docs/operations/'}];
test('Chinese title matches are preferred over body matches',()=>assert.equal(rankDocuments(rows,'工作流')[0].url,'/docs/architecture/'));
test('all terms must match across title and body',()=>assert.deepEqual(rankDocuments(rows,'工作流 备份').map(x=>x.url),['/docs/operations/']));
test('empty and absent queries return no results',()=>{assert.deepEqual(rankDocuments(rows,' '),[]);assert.deepEqual(rankDocuments(rows,'不存在的词'),[])});
test('search is literal data and cannot become markup or code',()=>assert.deepEqual(rankDocuments(rows,'<script>'),[]));
test('the index uses unversioned routes and answers common task queries', () => {
  const fs = require('node:fs');
  const data = JSON.parse(fs.readFileSync(require('node:path').join(__dirname, '../dist/search-index.json'), 'utf8'));
  assert.deepEqual(data.map(row => row.url), [
    '/docs/', '/docs/getting-started/', '/docs/tutorials/first-workflow/', '/docs/tutorials/resources/',
    '/docs/tutorials/releases/', '/docs/tutorials/review/', '/docs/architecture/', '/docs/orchflow/',
    '/docs/plugins/', '/docs/operations/', '/docs/api/', '/docs/roadmap/', '/docs/development/',
  ]);
  assert.ok(data.every(row => !/\bv1\b/i.test(row.title)));
  for (const [query, expected] of [
    ['安装', '/docs/getting-started/'],
    ['API', '/docs/api/'],
    ['备份', '/docs/operations/'],
    ['插件契约', '/docs/plugins/'],
    ['独立审核', '/docs/tutorials/review/'],
    ['文件规范', '/docs/orchflow/'],
    ['项目规划', '/docs/roadmap/'],
  ]) {
    assert.ok(rankDocuments(data, query).some(result => result.url === expected), query);
  }
});
