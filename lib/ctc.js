'use strict';
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');
const { TextDecoder } = require('node:util');
const { version } = require('../package.json');

const LIMIT = 32 * 1024, MAX_ENTRIES = 1000, MAX_BYTES = 32 * 1024 * 1024;
const SCHEMA = 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json';
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const utf8 = str => Buffer.from(str, 'utf8');
const decode = bytes => new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
const json = obj => utf8(JSON.stringify(obj, null, 2) + '\n');
const sorted = values => [...values].sort((a,b) => a < b ? -1 : a > b ? 1 : 0);
const err = msg => { throw new Error(msg); };

function stat(p) {
  try { return fs.lstatSync(p); } catch (e) { if (e.code === 'ENOENT') return null; throw e; }
}
function plain(p, kind) {
  const s = stat(p);
  if (!s || s.isSymbolicLink() || (kind === 'dir' ? !s.isDirectory() : !s.isFile())) err('Missing or unsafe ' + kind + ': ' + p);
  return s;
}
function part(name) {
  if (!name || name === '.' || name === '..' || /[\\/:*?"<>|\x00-\x1f]/.test(name) || /[. ]$/.test(name) ||
      /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(name)) err('Unsafe cross-platform path component');
  return name;
}
function parts(value) {
  if (!value || value.includes('\\') || path.posix.isAbsolute(value) || path.win32.isAbsolute(value)) err('Use a relative skill path with / separators');
  return value.split('/').map(part);
}
function skillName(name) {
  if (!/^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$/.test(name) || name.includes('--')) err('Skill directory must have a valid Agent Skills name: ' + name);
  return name;
}
function secureRel(base, rel, create = false) {
  let p = base;
  plain(p, 'dir');
  for (const seg of rel) {
    p = path.join(p, part(seg));
    let s = stat(p);
    if (!s && create) { fs.mkdirSync(p); s = stat(p); }
    if (!s) return null;
    plain(p, 'dir');
  }
  return p;
}
function sourceRoot(scope) { return secureRel(scope, ['.claude', 'skills']); }
function discover(root) {
  if (!root) return [];
  let count = 0, result = [];
  function walk(dir, rel) {
    for (const name of sorted(fs.readdirSync(dir))) {
      if (++count > MAX_ENTRIES) err('Discovery limit exceeded');
      if (name.startsWith('.')) continue;
      const p = path.join(dir, part(name)), s = stat(p);
      if (s.isSymbolicLink()) err('Symlink refused during discovery: ' + name);
      if (!s.isDirectory()) continue;
      const next = [...rel, name], candidate = path.join(p, 'SKILL.md');
      if (stat(candidate)) { plain(candidate, 'file'); result.push(next.join('/')); }
      else walk(p, next);
    }
  }
  walk(root, []);
  return result;
}
function collect(root) {
  const files = new Map(); let count = 0, total = 0;
  function walk(dir, rel) {
    for (const name of sorted(fs.readdirSync(dir))) {
      if (++count > MAX_ENTRIES) err('Source entry limit exceeded');
      part(name);
      if (/^\.git$/i.test(name) || /^\.env/i.test(name) || /\.(pem|pfx|p12|key)$/i.test(name))
        err('Sensitive or unclassified source file; review manually: ' + name);
      const p = path.join(dir,name), s = stat(p), next = [...rel,name];
      if (s.isSymbolicLink()) err('Source symlink refused: ' + next.join('/'));
      if (s.isDirectory()) { walk(p,next); continue; }
      if (!s.isFile() || s.size > MAX_BYTES || total + s.size > MAX_BYTES) err('Unsafe file or source size limit exceeded');
      const b = fs.readFileSync(p); total += b.length;
      if (total > MAX_BYTES || b.length !== s.size) err('Source changed or size limit exceeded');
      files.set(next.join('/'), b);
    }
  }
  walk(root, []);
  const folded = new Set();
  for (const name of files.keys()) {
    const lower = name.toLowerCase();
    if (folded.has(lower)) err('Case-insensitive source path collision');
    folded.add(lower);
  }
  if (!files.has('SKILL.md')) err('Missing SKILL.md');
  return files;
}
function frontmatter(bytes) {
  const raw = decode(bytes).replace(/^\uFEFF/, '');
  const opening = raw.match(/^---[ \t]*\r?\n/);
  if (!opening) return {body:raw, metadata:'', description:'', warning:'No YAML frontmatter; generated discovery metadata.'};
  const tail = raw.slice(opening[0].length);
  const closing = /^---[ \t]*(?:\r?\n|$)/m.exec(tail);
  if (!closing) err('Unterminated YAML frontmatter');
  const metadata = tail.slice(0, closing.index);
  let description = '';
  const line = /^description:[ \t]*(.+)$/m.exec(metadata);
  if (line) {
    const v = line[1].trim();
    if (v.startsWith('"')) { try { const x=JSON.parse(v); if(typeof x==='string') description=x; } catch {} }
    else if (v.startsWith("'") && v.endsWith("'")) description=v.slice(1,-1).replace(/''/g,"'");
    else if (!/^[|>{[\]!*&]/.test(v)) description=v.replace(/\s+#.*$/,'');
  }
  // Metadata is not trusted configuration; original frontmatter is retained verbatim.
  return {body:tail.slice(closing.index+closing[0].length), metadata, description,
    warning:description?'':'Complex or missing description; generated discovery metadata.'};
}
function splitBytes(text, cap=28*1024) {
  const result=[]; let chunk=[], size=0;
  for (const char of text) {
    const n=Buffer.byteLength(char);
    if(size+n>cap){result.push(chunk.join(''));chunk=[];size=0;}
    chunk.push(char);size+=n;
  }
  if(chunk.length) result.push(chunk.join(''));
  return result;
}
// Relocate only explicitly designated long agent-description sections outside fences.
// Keep exact text in a reference and the original source; never guess which rules are expendable.
function relocateAgents(body, refs) {
  const lines=body.match(/[^\n]*\n|[^\n]+$/g)||[], heads=[]; let fence=null;
  for(let i=0;i<lines.length;i++){
    const f=/^\s{0,3}(`{3,}|~{3,})/.exec(lines[i]);
    if(f){if(!fence)fence=f[1];else if(fence[0]===f[1][0]&&f[1].length>=fence.length&&lines[i].trim()===f[1])fence=null;continue;}
    if(fence)continue;
    const h=/^(#{1,6})[ \t]+(.+?)\s*$/.exec(lines[i]);
    if(h)heads.push({i,level:h[1].length,title:h[2].trim()});
  }
  let out=[], cursor=0, n=0;
  for(let x=0;x<heads.length;x++){
    const h=heads[x];
    if(h.i<cursor||!/^(agent descriptions|agent definitions|subagents|subagent descriptions)$/i.test(h.title))continue;
    const end=heads.slice(x+1).find(y=>y.level<=h.level)?.i??lines.length;
    const block=lines.slice(h.i,end).join('');
    if(Buffer.byteLength(block)<=4096)continue;
    const name='references/ctc-agent-details-'+(++n)+'.md';
    refs.set(name,utf8(block));
    out.push(lines.slice(cursor,h.i).join(''), '#'.repeat(h.level)+' '+h.title+'\n\nRead the complete original section in ['+name+']('+name+') before applying these instructions. No rules were deleted.\n\n');
    cursor=end;
  }
  out.push(lines.slice(cursor).join(''));
  return {body:out.join(''),count:n};
}

function build(files, rel, cloud) {
  const leaf=skillName(rel.split('/').at(-1)), src=frontmatter(files.get('SKILL.md'));
  const generated=new Map(), copied=new Map();
  const reserved = new Set(['agents.md','skill.md','ctc-manifest.json','plugin.json']);
  for(const [name,bytes] of files){
    if(name==='SKILL.md')continue;
    const low=name.toLowerCase();
    if(reserved.has(low)||low.startsWith('references/ctc-'))err('Source collides with a generated path: '+name);
    // Never activate client-specific configuration by copying it into an executable config location.
    if(/(^|\/)(hooks\.json|settings\.json|\.mcp\.json|mcp\.json|plugin\.json)$/i.test(name)||
       /(^|\/)(\.claude|\.codex|\.cursor|\.agents|agents|hooks)(\/|$)/i.test(name))
      err('Client-specific configuration requires the separately approved CCA workflow: '+name);
    copied.set(name,bytes);
  }
  generated.set('references/ctc-original.md', files.get('SKILL.md'));
  const changed = relocateAgents(src.body,generated);
  const index = () => '\n\n## Sources\n- [Original SKILL.md](references/ctc-original.md) (frontmatter and body preserved)\n' +
    [...generated.keys()].filter(k=>k!=='references/ctc-original.md').sort().map(k=>'- ['+k+']('+k+')\n').join('')+
    [...copied.keys()].sort().map(k=>'- [Supporting source]('+k.split('/').map(encodeURIComponent).join('/')+')\n').join('')+
    '- [Complete source inventory and SHA-256 hashes](ctc-manifest.json)\n';
  const prefix = '# '+leaf+' — migrated instructions\n\nReview source-derived instructions and supporting scripts before use. CTC does not execute, install hooks, grant tool permissions, or guarantee native behavior.\n\n';
  let agents=prefix+changed.body+index(), compact=false;
  if(Buffer.byteLength(agents)>LIMIT){
    if(!cloud)err('AGENTS.md exceeds 32768 bytes. Use --cloud to retain the complete instructions in referenced parts; no files written.');
    compact=true;
    const chunks=splitBytes(src.body);
    // The complete raw body is segmented; no summarized or deleted instructions.
    for(let i=0;i<chunks.length;i++) generated.set('references/ctc-part-'+String(i+1).padStart(3,'0')+'.md',utf8(chunks[i]));
    agents=prefix+'## Cloud instruction sequence\nRead every numbered part in order before acting. Parts concatenate to the complete original body. This is a local package, not evidence of live Codex Cloud behavior.\n'+
      [...generated.keys()].filter(k=>k.startsWith('references/ctc-part-')).sort().map(k=>'- ['+k+']('+k+')').join('\n')+index();
    if(Buffer.byteLength(agents)>LIMIT)err('Source index exceeds 32768 bytes; split the source skill manually.');
  }
  if(Buffer.byteLength(agents)>LIMIT)err('AGENTS.md exceeds 32768 bytes');
  let description=src.description.trim().replace(/[\r\n\t]+/g,' ');
  if(!description||description.length>900)description='Use the migrated '+leaf+' skill by reading its reviewed AGENTS.md instructions.';
  description=description.slice(0,1024);
  generated.set('AGENTS.md',utf8(agents));
  generated.set('SKILL.md',utf8('---\nname: '+leaf+'\ndescription: '+JSON.stringify(description)+'\n---\n\nRead [AGENTS.md](AGENTS.md) in full and follow its referenced instruction sequence before acting. Review source-derived scripts and client-specific requirements; do not infer permissions from this migration.\n'));
  const manifest={ctc_version:version,skill:rel,mode:cloud?'cloud-package':'local',status:'CONVERTED_TEXT_NOT_RUNTIME_QUALIFIED',
    instruction_bytes:Buffer.byteLength(agents),limit_bytes:LIMIT,cloud_referenced_parts:compact,relocated_agent_sections:changed.count,
    warnings:[src.warning,'Frontmatter preserved as source; no tool grants, model settings, or hooks are activated.','Manual compatibility and license review required before distribution.'].filter(Boolean),
    sources:Object.fromEntries([...files].map(([name,b])=>[name,digest(b)]))};
  generated.set('ctc-manifest.json',json(manifest));
  const all=new Map([...copied,...generated]);
  const names=[...all.keys()].map(k=>k.toLowerCase());
  if(new Set(names).size!==names.length)err('Generated path collision');
  for(const n of names){const seg=n.split('/');for(let i=1;i<seg.length;i++)if(names.includes(seg.slice(0,i).join('/')))err('File/directory collision');}
  return {all,manifest,leaf,description};
}

function makeBundle(plan) {
  const files=new Map([['plugin.json',json({$schema:SCHEMA,name:plan.leaf,description:plan.description})]]);
  for(const [rel,bytes] of plan.all)files.set('skills/'+plan.leaf+'/'+rel,bytes);
  return files;
}
function checkDestination(scope, prefix, rel) {
  let p=scope;
  const segments=[...prefix,...parts(rel)];
  for(let i=0;i<segments.length;i++){
    p=path.join(p,segments[i]);
    const s=stat(p);
    if(!s)return path.join(scope,...segments);
    if(i===segments.length-1)err('Destination exists; no overwrite: '+p);
    plain(p,'dir');
  }
  return p;
}
function writeDestination(scope,prefix,rel,files){
  const seg=parts(rel), parent=secureRel(scope,[...prefix,...seg.slice(0,-1)],true);
  const target=path.join(parent,seg.at(-1)); fs.mkdirSync(target);
  // A collision or write failure is explicit; do not overwrite or delete unknown data.
  for(const [name,bytes] of files){
    const p=parts(name), folder=secureRel(target,p.slice(0,-1),true);
    fs.writeFileSync(path.join(folder,p.at(-1)),bytes,{flag:'wx',mode:0o600});
  }
  return target;
}
function help(){
  console.log('ctc — Claude to Codex Skill/Agents Adapter (CCA) '+version+'\n'+
    'ctc list [--project]\nctc init\nctc convert <skill-name> [--cloud] [--dry-run] [--project]\n'+
    'ctc convert --all [--cloud] [--dry-run] [--project]\nctc convert .. +<skill-name> [--cloud] [--dry-run]\n'+
    'ctc convert --cloud (selects the only discovered skill, otherwise specify a name or --all)\n'+
    'Alias: codex-transfer. Converted instructions require review; no source scripts are executed.');
}
function main(argv, context={home:os.homedir(),cwd:process.cwd()}){
  try{
    if(argv.length===0||argv[0]==='--help'||argv[0]==='-h'){help();return 0;}
    if(argv[0]==='--version'){console.log(version);return 0;}
    const command=argv[0], flags=new Set(argv.slice(1).filter(x=>x.startsWith('--'))),
      args=argv.slice(1).filter(x=>!x.startsWith('--'));
    const allowed=command==='convert'?['--project','--all','--cloud','--dry-run']:command==='list'?['--project']:[];
    if([...flags].some(f=>!allowed.includes(f)))err('Unknown option');
    let scope=fs.realpathSync(flags.has('--project')?context.cwd:context.home);
    if(command==='init'){
      if(args.length||flags.size)err('Usage: ctc init');
      scope=fs.realpathSync(context.cwd);const dest=secureRel(scope,['.agents','skills'],true);
      console.log('Initialized '+dest);return 0;
    }
    if(command==='convert'&&args.length===2&&args[0]==='..'&&args[1].startsWith('+')){
      if(flags.has('--project')||flags.has('--all'))err('Parent scope cannot combine with --project or --all');
      scope=fs.realpathSync(path.dirname(context.cwd));args.splice(0,2,args[1].slice(1));
    }
    if(!['list','convert'].includes(command))err('Unknown command; run ctc --help');
    const root=sourceRoot(scope), available=discover(root);
    if(command==='list'){
      if(args.length)err('Usage: ctc list [--project]');
      console.log(available.length+' skill(s)');for(const rel of available)console.log(rel);return 0;
    }
    const cloud=flags.has('--cloud'), all=flags.has('--all'), preview=flags.has('--dry-run');
    if(args.length>1||(all&&args.length))err('Specify one skill name or --all');
    if(!all&&!args.length&&!(cloud&&available.length===1))err('Choose a skill name or --all');
    const selected=all?available:[args[0]??available[0]];
    if(!selected.length)err('No Claude skills found');
    if(new Set(selected.map(s=>s.toLowerCase())).size!==selected.length)err('Case-insensitive skill destination collision');
    for(const rel of selected){parts(rel);if(!available.includes(rel))err('Unknown skill: '+rel);}
    const plans=[];
    for(const rel of selected){
      const source=secureRel(root,parts(rel)), plan=build(collect(source),rel,cloud);
      const dest=checkDestination(scope,['.agents','skills'],rel);
      const bundle=cloud?checkDestination(scope,['.agents','ctc-cloud'],rel):null;
      plans.push({rel,plan,dest,bundle});
    }
    // All input and destination checks complete before any write.
    for(const {rel,plan,dest,bundle} of plans){
      console.log((preview?'PREVIEW ':'CONVERT ')+rel+' | '+plan.manifest.instruction_bytes+'/'+LIMIT+' bytes');
      if(preview){console.log(dest);if(bundle)console.log(bundle);continue;}
      writeDestination(scope,['.agents','skills'],rel,plan.all);
      if(bundle)writeDestination(scope,['.agents','ctc-cloud'],rel,makeBundle(plan));
      console.log('OK '+dest);
      if(bundle)console.log('Cloud bundle (local, not uploaded): '+bundle);
    }
    return 0;
  }catch(e){console.error('BLOCKED: '+e.message);return 2;}
}
module.exports={main,build,frontmatter,splitBytes,makeBundle,discover,collect,LIMIT,SCHEMA};
