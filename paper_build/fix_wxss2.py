import io, re
p = r"miniprogram/pages/detect/detect.wxss"
raw = io.open(p, "rb").read().decode("utf-8")
before = raw
raw = re.sub(r"\r?\n\.result-confidence::before \{[^}]*\}", "", raw)
io.open(p, "wb").write(raw.encode("utf-8"))
print("removed:", before != raw, "crlf:", "\r\n" in raw)
