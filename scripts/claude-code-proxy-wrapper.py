#!/usr/bin/env python3
"""
Claude Code Proxy Wrapper
Перенаправляет запросы Claude Code на AI/RUN CODEMIE прокси
"""

import subprocess
import json
import sys
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests
from urllib.parse import urlparse, parse_qs

# Найти порт AI/RUN CODEMIE
def find_codemie_port():
    try:
        result = subprocess.run(
            ["lsof", "-ti", ":45000-46000"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            pids = result.stdout.strip().split('\n')
            for pid in pids:
                # Проверяем, что это node процесс
                cmd_result = subprocess.run(
                    ["ps", "-p", pid, "-o", "comm="],
                    capture_output=True,
                    text=True
                )
                
                if 'node' in cmd_result.stdout.lower():
                    # Получаем порт
                    port_result = subprocess.run(
                        ["lsof", "-Pan", "-p", pid, "-i"],
                        capture_output=True,
                        text=True
                    )
                    
                    for line in port_result.stdout.split('\n'):
                        if 'LISTEN' in line and ':' in line:
                            port = line.split(':')[-1].split()[0].split('->')[0]
                            if port.isdigit() and 45000 <= int(port) <= 46000:
                                return int(port)
    except Exception as e:
        print(f"Error finding port: {e}", file=sys.stderr)
    
    return None

# Proxy handler
class ProxyHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            request_json = json.loads(post_data)
            
            # Найти порт CODEMIE
            codemie_port = find_codemie_port()
            if not codemie_port:
                self.send_error(500, "AI/RUN CODEMIE not found")
                return
            
            # Перенаправить на CODEMIE
            codemie_url = f"http://localhost:{codemie_port}/v1/chat/completions"
            
            headers = {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer dummy-key'
            }
            
            response = requests.post(codemie_url, json=request_json, headers=headers)
            
            # Вернуть ответ
            self.send_response(response.status_code)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(response.content)
            
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            self.send_error(500, str(e))
    
    def do_GET(self):
        if self.path == '/v1/models':
            codemie_port = find_codemie_port()
            if not codemie_port:
                self.send_error(500, "AI/RUN CODEMIE not found")
                return
            
            try:
                response = requests.get(f"http://localhost:{codemie_port}/v1/models")
                
                self.send_response(response.status_code)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(response.content)
            except Exception as e:
                self.send_error(500, str(e))
        else:
            self.send_error(404)

def main():
    port = 8765  # Фиксированный порт для wrapper
    server = HTTPServer(('localhost', port), ProxyHandler)
    print(f"Claude Code Proxy Wrapper running on port {port}")
    print(f"Configure Claude Code to use: http://localhost:{port}")
    server.serve_forever()

if __name__ == '__main__':
    main()
