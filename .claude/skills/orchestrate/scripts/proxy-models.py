import json, urllib.request, subprocess
key = subprocess.check_output(["/usr/bin/ruby", "-ryaml", "-e",
    'puts YAML.load_file("/opt/homebrew/etc/cliproxyapi.conf").dig("access","api-keys",0)']).decode().strip()
req = urllib.request.Request("http://127.0.0.1:8317/v1/models", headers={"Authorization": "Bearer " + key})
print(sorted(m["id"] for m in json.load(urllib.request.urlopen(req, timeout=5))["data"]))
