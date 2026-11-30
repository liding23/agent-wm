import json
from pathlib import Path
import queue
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from predict import predict

root=Path(__file__).resolve().parent
devices=queue.Queue()
for gpu_set in ("0,1,2,3","4,5,6,7"):
    devices.put(gpu_set)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            if self.path!="/predict":
                self.send_error(404)
                return
            case=Path(json.loads(self.rfile.read(int(self.headers["Content-Length"])))["case"]).resolve()
            if root not in case.parents or not (case/"wm_input.json").is_file():
                raise ValueError("Unknown input directory")
            gpu_set=devices.get(timeout=1000)
            try:
                result=predict(case,gpu_set)
            finally:
                devices.put(gpu_set)
            code=200
        except Exception as err:
            traceback.print_exc()
            result=dict(status="error",error=str(err))
            code=500
        body=json.dumps(result).encode()
        self.send_response(code)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__=="__main__":
    ThreadingHTTPServer(("127.0.0.1",19966),Handler).serve_forever()
