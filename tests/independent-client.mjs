import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';

const root = new URL('../fixtures/', import.meta.url);
const input = JSON.parse(readFileSync(new URL('candidates.json',root),'utf8'));
const python = process.argv[2] ?? 'python';
const processServer = spawn(python,['-m','orbit_mcp.server',fileURLToPath(new URL('planning-site.json',root)),'--allow-proposals'], {stdio:['pipe','pipe','inherit']});
const stream = createInterface({input:processServer.stdout});
const pending = new Map();
let index = 0;
processServer.on('exit',(code,signal) => {
  for (const request of pending.values()) {
    clearTimeout(request.timer);
    request.reject(new Error(`MCP server exited: ${code ?? signal}`));
  }
  pending.clear();
});
stream.on('line',(line) => {
  const message = JSON.parse(line);
  const request = pending.get(message.id);
  if (request) {
    pending.delete(message.id);
    clearTimeout(request.timer);
    if (message.error) request.reject(new Error(JSON.stringify(message.error)));
    else request.resolve(message.result);
  }
});
function send(method, params = {}) {
  const id = ++index;
  return new Promise((resolve,reject) => {
    const timer = setTimeout(() => reject(new Error(`Timeout calling ${method}`)),8000);
    pending.set(id,{resolve,reject,timer});
    processServer.stdin.write(`${JSON.stringify({jsonrpc:'2.0',id,method,params})}\n`);
  });
}
function notify(method) {
  processServer.stdin.write(`${JSON.stringify({jsonrpc:'2.0',method})}\n`);
}

try {
  const advertised = await send('initialize',{protocolVersion:'2025-11-25',capabilities:{},clientInfo:{name:'orbit-node-reference',version:'1'}});
  assert.equal(advertised.protocolVersion,'2025-11-25');
  notify('notifications/initialized');
  const tools = (await send('tools/list')).tools;
  assert.equal(tools.length,4);
  assert.equal(tools.some((tool) => tool.name === 'apply_proposal'),false);
  const found = await send('tools/call',{name:'search_entities',arguments:{query:'hoist'}});
  assert.equal(found.structuredContent.matches[0].id,'urn:example:record:crane');
  const reviewed = await send('tools/call',{name:'inspect_entity',arguments:{id:input.package}});
  assert.equal(reviewed.structuredContent.entity.kind,'work-package');
  const evidence = await send('tools/call',{name:'analyze_work_package',arguments:{package:input.package}});
  assert.equal(evidence.structuredContent.status,'blocked');
  const prepared = await send('tools/call',{name:'propose_work_window',arguments:input});
  assert.equal(prepared.structuredContent.window.start,'2026-01-19T11:00:00Z');
  assert.equal(prepared.structuredContent.requiresHumanApproval,true);
  const blocked = await send('tools/call',{name:'apply_proposal',arguments:{}});
  assert.equal(blocked.isError,true);
  console.log(JSON.stringify({protocol:advertised.protocolVersion,tools:tools.map(x=>x.name),
    decision:'proposal-only',window:prepared.structuredContent.window,approvalRequired:true},null,2));
} finally {
  for (const request of pending.values()) clearTimeout(request.timer);
  processServer.stdin.end();
  stream.close();
  processServer.kill();
}
