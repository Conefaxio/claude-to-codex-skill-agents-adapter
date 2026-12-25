from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, re, time, hashlib, sys
from uuid import uuid4
HERE=Path(__file__).resolve().parent
log=HERE/"mock-observations.jsonl"
expected=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["hookSpecificOutput"]["additionalContext"]
expected_sha=hashlib.sha256(expected.encode()).hexdigest()
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"object":"list","data":[]}')
    def do_POST(self):
        data=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
        items=data.get('input', [])
        # Collect only clock context and explicitly synthetic probes.
        observations=[]
        for item in items if isinstance(items,list) else []:
            if not isinstance(item,dict): continue
            for content in item.get('content',[]) if isinstance(item.get('content'),list) else []:
                if not isinstance(content,dict): continue
                value=content.get('text','')
                if expected in value:
                    observations.append({'role':item.get('role'),'context_sha256':expected_sha,'occurrences':value.count(expected)})
                for token in ('STYLE_PROBE_START','STYLE_PROBE_RESUME','STYLE_PROBE_CLEAR','STYLE_PROBE_COMPACT'):
                    if token in value: observations.append({'role':item.get('role'),'prompt':token})
        with log.open('a') as f: f.write(json.dumps({'path':self.path,'observations':observations,'received_epoch':time.time()})+'\n')
        rid='resp_'+uuid4().hex; mid='msg_'+uuid4().hex
        output={"id":mid,"type":"message","role":"assistant","status":"completed","content":[{"type":"output_text","text":"FIXTURE_OK","annotations":[]}]}
        response={"id":rid,"object":"response","created_at":int(time.time()),"model":"gpt-5.1-codex-mini","status":"completed","output":[output],"usage":{"input_tokens":10,"output_tokens":2,"total_tokens":12,"input_tokens_details":{"cached_tokens":0},"output_tokens_details":{"reasoning_tokens":0}}}
        events=[('response.created',{'response':dict(response,status='in_progress',output=[])}),
                ('response.output_item.added',{'output_index':0,'item':dict(output,status='in_progress',content=[])}),
                ('response.content_part.added',{'item_id':mid,'output_index':0,'content_index':0,'part':{'type':'output_text','text':'','annotations':[]}}),
                ('response.output_text.delta',{'item_id':mid,'output_index':0,'content_index':0,'delta':'FIXTURE_OK'}),
                ('response.output_text.done',{'item_id':mid,'output_index':0,'content_index':0,'text':'FIXTURE_OK'}),
                ('response.content_part.done',{'item_id':mid,'output_index':0,'content_index':0,'part':output['content'][0]}),
                ('response.output_item.done',{'output_index':0,'item':output}),
                ('response.completed',{'response':response})]
        self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Connection','close'); self.end_headers()
        for seq,(name,body) in enumerate(events):
            event={'type':name,'sequence_number':seq,**body}
            self.wfile.write(('event: '+name+'\ndata: '+json.dumps(event)+'\n\n').encode())
        self.wfile.flush()
        self.close_connection=True
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
(HERE/"mock-port.txt").write_text(str(server.server_port))
print("MOCK_LOCAL_READY",server.server_port,flush=True)
server.serve_forever()
