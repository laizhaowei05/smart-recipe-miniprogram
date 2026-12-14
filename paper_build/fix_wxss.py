import io, re
p = r"miniprogram/pages/detect/detect.wxss"
s = io.open(p, encoding="utf-8").read()
before = s
s = re.sub(r"\n\.result-confidence::before \{[^}]*\}\n", "\n", s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("removed:", before != s)
