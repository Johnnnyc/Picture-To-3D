import urllib.request, os, re

dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
url = "https://unpkg.com/three@0.160.0/examples/jsm/controls/OrbitControls.js"
es_path = os.path.join(dest, "_orbit_es.js")
out_path = os.path.join(dest, "OrbitControls.js")

print(f"Downloading {url}")
urllib.request.urlretrieve(url, es_path)

with open(es_path, "r", encoding="utf-8") as f:
    code = f.read()

# Replace ES import { ... } from 'three' -> const { ... } = THREE;
code = re.sub(
    r"import\s*\{([^}]+)\}\s*from\s*['\"]three['\"]\s*;",
    lambda m: "const {" + ",".join(x.strip() for x in m.group(1).split(",")) + "} = THREE;",
    code,
)

# Replace export { OrbitControls } -> attach to THREE global
code = code.replace("export { OrbitControls };", "THREE.OrbitControls = OrbitControls;")

with open(out_path, "w", encoding="utf-8") as f:
    f.write(code)

os.remove(es_path)
print(f"Created {out_path} ({len(code)} bytes)")