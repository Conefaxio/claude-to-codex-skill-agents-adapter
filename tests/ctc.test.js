'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const cp = require('node:child_process');
const ctc = require('../lib/ctc.js');
const CLI = path.resolve(__dirname,'../bin/ctc.js');
function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(),'cca-ctc-'));
  const home=path.join(root,'home'), cwd=path.join(root,'project');
  fs.mkdirSync(home);fs.mkdirSync(cwd);
  t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
  function skill(rel, body='Do the reviewed task.', scope=home, front='---\nname: example\ndescription: "Example skill for QA"\n---\n'){
    const dir=path.join(scope,'.claude','skills',...rel.split('/'));
    fs.mkdirSync(dir,{recursive:true});fs.writeFileSync(path.join(dir,'SKILL.md'),front+body);
    return dir;
  }
  function cli(...args){
    const env={...process.env,HOME:home,USERPROFILE:home};
    return cp.spawnSync(process.execPath,[CLI,...args],{cwd,env,encoding:'utf8'});
  }
  function dest(rel,scope=home){return path.join(scope,'.agents','skills',...rel.split('/'));}
  return {root,home,cwd,skill,cli,dest};
}
test('list and convert one, preserve source metadata, resources, and sources index',t=>{
  const f=fixture(t), src=f.skill('qa-example');
  fs.mkdirSync(path.join(src,'references'));fs.writeFileSync(path.join(src,'references','readme.md'),'original supporting resource');
  const raw=fs.readFileSync(path.join(src,'SKILL.md'));
  assert.match(f.cli('list').stdout,/qa-example/);
  const r=f.cli('convert','qa-example');assert.equal(r.status,0,r.stderr);
  const out=f.dest('qa-example'), doc=fs.readFileSync(path.join(out,'AGENTS.md'),'utf8');
  assert.ok(!doc.includes('description: "Example'));assert.match(doc,/Do the reviewed task/);assert.match(doc,/## Sources/);
  assert.deepEqual(fs.readFileSync(path.join(out,'references','ctc-original.md')),raw);
  assert.equal(fs.readFileSync(path.join(out,'references','readme.md'),'utf8'),'original supporting resource');
  assert.match(fs.readFileSync(path.join(out,'SKILL.md'),'utf8'),/^---\nname: qa-example\ndescription:/);
  assert.deepEqual(fs.readFileSync(path.join(src,'SKILL.md')),raw);
});
test('dry run writes nothing; init is project-local and idempotent',t=>{
  const f=fixture(t);f.skill('example');assert.equal(f.cli('convert','example','--dry-run').status,0);
  assert.equal(fs.existsSync(f.dest('example')),false);
  assert.equal(f.cli('init').status,0);assert.equal(f.cli('init').status,0);
  assert.ok(fs.existsSync(path.join(f.cwd,'.agents','skills')));assert.ok(!fs.existsSync(path.join(f.home,'.agents')));
});
test('convert all respects nested paths and never overwrites',t=>{
  const f=fixture(t);f.skill('category/one');f.skill('two');
  assert.equal(f.cli('convert','--all').status,0);
  const a=path.join(f.dest('category/one'),'AGENTS.md');const raw=fs.readFileSync(a);
  assert.ok(fs.existsSync(f.dest('two')));assert.equal(f.cli('convert','--all').status,2);
  assert.deepEqual(fs.readFileSync(a),raw);
});
test('batch conflicts block before any write',t=>{
  const f=fixture(t);f.skill('aaa');f.skill('zzz');
  fs.mkdirSync(f.dest('zzz'),{recursive:true});
  assert.equal(f.cli('convert','--all').status,2);
  assert.ok(!fs.existsSync(f.dest('aaa')));
});
test('explicit project and parent selectors keep hierarchy',t=>{
  const f=fixture(t);f.skill('nested/example','project content',f.cwd);
  assert.equal(f.cli('convert','nested/example','--project').status,0);
  assert.ok(fs.existsSync(f.dest('nested/example',f.cwd)));
  f.skill('team/parent-skill','parent content',f.root);
  assert.equal(f.cli('convert','..','+team/parent-skill').status,0);
  assert.ok(fs.existsSync(f.dest('team/parent-skill',f.root)));
});
test('oversize is blocked without writing; cloud retains complete UTF8 body and manifest',t=>{
  const f=fixture(t), body='漢字😀'.repeat(7500);f.skill('large',body);
  const blocked=f.cli('convert','large');assert.equal(blocked.status,2);assert.match(blocked.stderr,/--cloud/);
  assert.ok(!fs.existsSync(f.dest('large')));
  const result=f.cli('convert','--cloud');assert.equal(result.status,0,result.stderr);
  const out=f.dest('large'), agents=fs.readFileSync(path.join(out,'AGENTS.md'));
  assert.ok(agents.length<=ctc.LIMIT);
  const dir=path.join(out,'references'), chunks=fs.readdirSync(dir).filter(x=>x.startsWith('ctc-part-')).sort();
  assert.ok(chunks.length>1);
  assert.equal(chunks.map(n=>fs.readFileSync(path.join(dir,n),'utf8')).join(''),body);
  for(const n of chunks)assert.ok(fs.statSync(path.join(dir,n)).size<=ctc.LIMIT);
  const bundle=path.join(f.home,'.agents','ctc-cloud','large');
  const manifest=JSON.parse(fs.readFileSync(path.join(bundle,'plugin.json'),'utf8'));
  assert.equal(manifest.$schema,ctc.SCHEMA);assert.equal(manifest.name,'large');
  assert.ok(fs.existsSync(path.join(bundle,'skills','large','SKILL.md')));
  assert.deepEqual(fs.readFileSync(path.join(bundle,'skills','large','AGENTS.md')),agents);
});
test('exact 32768 byte output accepted; excess rejected',()=>{
  const file=body=>new Map([['SKILL.md',Buffer.from('---\nname: exact\ndescription: Example\n---\n'+body)]]);
  const initial=ctc.build(file(''),'exact',false).manifest.instruction_bytes;
  assert.equal(ctc.build(file('x'.repeat(ctc.LIMIT-initial)),'exact',false).manifest.instruction_bytes,ctc.LIMIT);
  assert.throws(()=>ctc.build(file('x'.repeat(ctc.LIMIT-initial+1)),'exact',false),/--cloud/);
});
test('verbose agent blocks relocated verbatim, not erased',t=>{
  const f=fixture(t), block='## Agent descriptions\n'+'Detailed rule.\n'.repeat(400);
  f.skill('verbose','Intro\n'+block+'## Final\nKeep this.');
  const result=f.cli('convert','verbose');assert.equal(result.status,0,result.stderr);
  const out=f.dest('verbose'), doc=fs.readFileSync(path.join(out,'AGENTS.md'),'utf8');
  assert.match(doc,/ctc-agent-details-1.md/);assert.match(doc,/Keep this/);
  assert.equal(fs.readFileSync(path.join(out,'references','ctc-agent-details-1.md'),'utf8'),block);
});
test('unsupported config, source symlink, invalid names and path traversal rejected',t=>{
  const f=fixture(t), src=f.skill('example');fs.writeFileSync(path.join(src,'hooks.json'),'{}');
  assert.equal(f.cli('convert','example').status,2);
  assert.equal(f.cli('convert','../example').status,2);
  assert.equal(f.cli('convert','C:example').status,2);
  fs.unlinkSync(path.join(src,'hooks.json'));
  try{fs.symlinkSync(path.join(src,'SKILL.md'),path.join(src,'link.md'),'file');}
  catch(e){if(e.code==='EPERM'||e.code==='EACCES'){t.skip('local filesystem disallows symlink');return;}throw e;}
  assert.equal(f.cli('convert','example').status,2);
});
test('does not execute upstream scripts, copied only as resources',t=>{
  const f=fixture(t), src=f.skill('example','Use script only after review.');
  fs.mkdirSync(path.join(src,'scripts'));fs.writeFileSync(path.join(src,'scripts','bad.js'),"require('fs').writeFileSync('EXECUTED','bad')");
  assert.equal(f.cli('convert','example').status,0);
  assert.ok(!fs.existsSync(path.join(f.cwd,'EXECUTED')));
  assert.ok(fs.existsSync(path.join(f.dest('example'),'scripts','bad.js')));
});
test('malformed frontmatter and invalid UTF8 blocked',t=>{
  const f=fixture(t), src=f.skill('example','body',f.home,'---\ndescription: invalid\n');
  assert.equal(f.cli('convert','example').status,2);
  fs.writeFileSync(path.join(src,'SKILL.md'),Buffer.from([255]));
  assert.equal(f.cli('convert','example').status,2);
});
test('source secret filename and generated collision blocked',t=>{
  const f=fixture(t), src=f.skill('example');
  fs.writeFileSync(path.join(src,'.env.fixture'),'synthetic');
  assert.equal(f.cli('convert','example').status,2);fs.unlinkSync(path.join(src,'.env.fixture'));
  fs.writeFileSync(path.join(src,'AGENTS.md'),'existing');
  assert.equal(f.cli('convert','example').status,2);
});
test('package declares both global aliases with no runtime dependencies',()=>{
  const pkg=require('../package.json');assert.equal(pkg.bin.ctc,pkg.bin['codex-transfer']);
  assert.equal(pkg.dependencies,undefined);
});
